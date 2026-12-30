"""Route live hub events to per-user FCM delivery (Phase 10.4).

Subscribes to the same bus the customer SSE stream uses and enqueues pushes through
:class:`backend.push_delivery.PushDelivery`. Credentials stay server-side only.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import Iterable
from typing import Any

from backend.home_alerts import TEXT as SECURITY_TEXT

log = logging.getLogger(__name__)

_PLATFORM_EVENT_TYPES = frozenset({
    "ALARM_CREATED",
    "THRESHOLD_TRIGGERED",
    "DEVICE_OFFLINE",
    "DEVICE_RECONNECTED",
    "SYSTEM_WARNING",
})

_PLATFORM_SEVERITIES = frozenset({"warning", "critical", "error"})


class PushRouter:
    def __init__(self, services: Any) -> None:
        self._svc = services
        self._bus_queue: asyncio.Queue[dict[str, Any] | None] | None = None
        self._task: asyncio.Task[None] | None = None

    async def start(self) -> None:
        if self._task is not None:
            return
        self._bus_queue = self._svc.hub.bus.subscribe()
        self._svc.hub.alarm_listeners.append(self.on_plant_alarm)
        self._task = asyncio.create_task(self._bus_loop(), name="push-router")

    async def stop(self) -> None:
        with contextlib.suppress(ValueError):
            self._svc.hub.alarm_listeners.remove(self.on_plant_alarm)
        if self._task is None:
            return
        if self._bus_queue is not None:
            with contextlib.suppress(asyncio.QueueFull):
                self._bus_queue.put_nowait(None)
            self._svc.hub.bus.unsubscribe(self._bus_queue)
            self._bus_queue = None
        self._task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await self._task
        self._task = None

    async def on_plant_alarm(self, event: dict[str, Any]) -> None:
        if event.get("action") != "raised":
            return
        scope = self._svc.scope_of(str(event.get("source") or ""))
        if scope is None:
            return
        site, area = scope
        users = await self._svc.store.accounts.user_ids_for_scope_permission(
            site, area, dict(self._svc.hub.report.building_model.site_orgs))
        if not users:
            return
        source = str(event.get("source") or "")
        title = "Plant alarm"
        body = str(event.get("message") or source)[:200]
        data = {"route": "/hero/alarms", "source": source[:120]}
        dedupe = f"plant:{source}:raised"
        await self._notify_users(users, category="plant_alarm", title=title, body=body,
                                 data=data, dedupe_key=dedupe)

    async def _bus_loop(self) -> None:
        queue = self._bus_queue
        if queue is None:
            return
        while True:
            event = await queue.get()
            if event is None:
                return
            try:
                await self._on_bus(event)
            except Exception:  # noqa: BLE001 - one event must not stop the router
                log.exception("push router dropped event type=%s", event.get("type"))

    async def _on_bus(self, event: dict[str, Any]) -> None:
        kind = event.get("type")
        if kind == "alert":
            await self._security_alert(event)
        elif kind == "telemetry_alarm" and event.get("action") == "created":
            await self._telemetry_alarm(event)
        elif kind == "platform_event":
            await self._platform_event(event)
        elif kind == "write" and event.get("action") == "applied":
            await self._command_write(event)

    async def _security_alert(self, event: dict[str, Any]) -> None:
        alert = event.get("alert")
        if not isinstance(alert, dict):
            return
        device_id = str(alert.get("device_id") or event.get("device_id") or "")
        if not device_id:
            return
        kind = str(alert.get("kind") or "")
        trips = int(alert.get("trips") or 1)
        users = await self._svc.store.accounts.user_ids_for_platform_device(device_id)
        if not users:
            return
        template = SECURITY_TEXT.get(kind, "Security alert: {name}")
        name = device_id
        body = template.format(name=name)[:200]
        alert_id = alert.get("alert_id")
        dedupe = f"security:{alert_id}:trip{trips}" if alert_id is not None else None
        data = {k: v for k, v in {
            "route": "/hero/alarms", "device_id": device_id,
            "alert_id": str(alert_id or "")}.items() if v}
        await self._notify_users(users, category="security", title="Security alert", body=body,
                                 data=data, dedupe_key=dedupe)

    async def _telemetry_alarm(self, event: dict[str, Any]) -> None:
        device_id = str(event.get("device_id") or "")
        if not device_id:
            return
        users = await self._svc.store.accounts.user_ids_for_platform_device(device_id)
        if not users:
            return
        alarm_id = event.get("alarm_id")
        key = str(event.get("parameter_key") or "")
        body = f"{key or 'threshold'} · {device_id}"[:200]
        dedupe = f"telemetry:{alarm_id}:created" if alarm_id is not None else None
        data = {"route": "/hero/alarms", "device_id": device_id,
                "alarm_id": str(alarm_id or "")}
        await self._notify_users(users, category="telemetry_alarm", title="Telemetry alarm",
                                 body=body, data=data, dedupe_key=dedupe)

    async def _platform_event(self, event: dict[str, Any]) -> None:
        event_type = str(event.get("event_type") or "")
        severity = str(event.get("severity") or "info")
        if event_type not in _PLATFORM_EVENT_TYPES and severity not in _PLATFORM_SEVERITIES:
            return
        device_id = str(event.get("device_id") or "")
        if not device_id:
            return
        users = await self._svc.store.accounts.user_ids_for_platform_device(device_id)
        if not users:
            return
        description = str(event.get("description") or event_type)[:200]
        meta = event.get("metadata") if isinstance(event.get("metadata"), dict) else {}
        alarm_id = meta.get("alarm_id")
        dedupe = f"platform:{device_id}:{event_type}:{alarm_id or description[:40]}"
        data = {"route": "/hero/alarms", "device_id": device_id}
        await self._notify_users(users, category="platform_event", title=event_type or "Event",
                                 body=description, data=data, dedupe_key=dedupe)

    async def _command_write(self, event: dict[str, Any]) -> None:
        tag = str(event.get("tag") or "")
        parts = tag.split(".")
        if len(parts) < 4 or parts[0] != "platform" or parts[1] != "devices":
            return
        device_id = parts[2]
        users = await self._svc.store.accounts.user_ids_for_platform_device(device_id)
        if not users:
            return
        req = str(event.get("request_id") or "")
        who = str(event.get("by") or "")
        body = f"{tag} by {who}"[:200] if who else tag[:200]
        dedupe = f"command:{req}" if req else None
        data = {"route": "/", "device_id": device_id, "tag": tag[:120]}
        await self._notify_users(users, category="command", title="Command applied", body=body,
                                 data=data, dedupe_key=dedupe)

    async def _notify_users(self, user_ids: Iterable[int], *, category: str, title: str,
                            body: str, data: dict[str, str] | None = None,
                            dedupe_key: str | None = None) -> None:
        delivery = self._svc.push
        if delivery is None:
            return
        for user_id in user_ids:
            await delivery.enqueue(user_id=user_id, category=category, title=title, body=body,
                                   data=data,
                                   dedupe_key=dedupe_key)
