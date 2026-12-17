"""Phase 7 telemetry ledger, thresholds, alarms, and device events."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from hub.drivers.base import utcnow
from hub.legacy_threshold import ORIGIN_LEGACY, parse_legacy_rules
from hub.models import Sample
from hub.platform.devices import PLATFORM_SITE, is_platform_device_id
from hub.storage.telemetry_hub import TelemetryAccounting
from hub.telemetry_outcomes import TelemetryOutcome

from backend.platform_live import publish_platform_event, publish_telemetry_alarm

log = logging.getLogger(__name__)


@dataclass
class _ThresholdRuntime:
    candidate_since: datetime | None = None


class TelemetryHubService:
    """Hooks into sample processing for platform devices."""

    def __init__(self, svc: Any) -> None:
        self.svc = svc
        self.accounting = TelemetryAccounting()
        self._thr_state: dict[tuple[int, str], _ThresholdRuntime] = {}
        self._last_bool: dict[tuple[str, str], bool] = {}
        self._last_online: dict[str, bool] = {}

    def on_samples(self, samples: list[Sample]) -> None:
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return
        loop.create_task(self._on_samples(samples), name="telemetry-hub:samples")

    async def _on_samples(self, samples: list[Sample]) -> None:
        hub = self.svc.hub
        outcomes = hub._pending_outcomes
        idx = 0
        for sample in samples:
            found = hub.tags.get(sample.tag)
            if found is None:
                continue
            device, tag = found
            outcome = outcomes[idx] if idx < len(outcomes) else hub.history.classify(
                sample, tag, device.history_heartbeat_s)
            idx += 1
            self.accounting.bump(outcome)
            if not is_platform_device_id(device.device_id):
                continue
            key = tag.name
            if tag.data_type.name == "BOOL" and sample.value is not None:
                await self._maybe_state_change(device.device_id, key, bool(sample.value))
            await self._evaluate_thresholds(device.device_id, key, sample)

    async def record_duplicate(self) -> None:
        self.accounting.bump(TelemetryOutcome.DUPLICATE)

    async def record_invalid(self) -> None:
        self.accounting.bump(TelemetryOutcome.INVALID)

    async def record_rejected(self) -> None:
        self.accounting.bump(TelemetryOutcome.REJECTED)

    async def apply_device_config(self, device_id: str, values: dict[str, Any]) -> None:
        store = self.svc.store.telemetry_hub
        if "__report_interval__" in values:
            raw = values["__report_interval__"]
            seconds = int(raw) if raw is not None else None
            if seconds is not None and seconds < 1:
                raise ValueError("reportInterval must be >= 1")
            await store.set_report_interval(device_id, seconds)
            await self.emit_event("DEVICE_CONFIGURATION_CHANGED", device_id,
                                  f"reportInterval set to {seconds}", metadata={"seconds": seconds})
        if "__threshold_config__" in values:
            raw = values["__threshold_config__"]
            await store.set_threshold_legacy(device_id, raw)
            await self._sync_legacy_thresholds(device_id, raw)
            await self.emit_event("DEVICE_CONFIGURATION_CHANGED", device_id,
                                  "legacy threshold attribute updated")

    async def _sync_legacy_thresholds(self, device_id: str, raw: Any) -> None:
        rules = parse_legacy_rules(raw)
        store = self.svc.store.telemetry_hub
        if rules is None:
            await self.emit_event(
                "SYSTEM_WARNING", device_id, "invalid legacy threshold payload",
                severity="warning",
            )
            return
        existing = await store.list_thresholds(device_id)
        by_key = {t.parameter_key: t for t in existing}
        for key, body in rules.items():
            current = by_key.get(key)
            if current is not None and current.metadata.get("origin") != ORIGIN_LEGACY:
                log.info(
                    "legacy threshold skipped for %s.%s: API threshold present",
                    device_id, key,
                )
                continue
            payload = {
                "device_id": device_id,
                "parameter_key": key,
                "enabled": True,
                "priority": 200,
                "duration_s": 0,
                "hysteresis": 0,
                "description": "synced from MQTT threshold attribute",
                "metadata": {"origin": ORIGIN_LEGACY},
                **body,
            }
            if current is not None:
                await store.update_threshold(current.threshold_id, device_id, payload)
            else:
                await store.create_threshold(payload)

    async def emit_event(self, event_type: str, device_id: str | None, description: str, *,
                         severity: str = "info", metadata: dict | None = None,
                         correlation_id: str | None = None, hub_id: str | None = None) -> None:
        await self.svc.store.telemetry_hub.add_event({
            "event_type": event_type, "device_id": device_id, "hub_id": hub_id,
            "source": "hub", "severity": severity, "description": description,
            "metadata": metadata or {}, "correlation_id": correlation_id, "ts": utcnow()})
        if device_id and is_platform_device_id(device_id):
            publish_platform_event(
                self.svc.hub,
                device_id=device_id,
                event_type=event_type,
                description=description,
                severity=severity,
                metadata=metadata,
            )

    async def on_device_status(self, device_id: str, online: bool) -> None:
        if not is_platform_device_id(device_id):
            return
        prev = self._last_online.get(device_id)
        if prev is online:
            return
        self._last_online[device_id] = online
        kind = "online" if online else "offline"
        await self.svc.store.telemetry_hub.add_state({
            "device_id": device_id, "state_kind": kind, "parameter_key": None,
            "old_value": str(prev) if prev is not None else None, "new_value": str(online),
            "metadata": {}})
        et = "DEVICE_ONLINE" if online else "DEVICE_OFFLINE"
        if prev is False and online:
            et = "DEVICE_RECONNECTED"
        await self.emit_event(et, device_id, f"device {kind}")

    async def _maybe_state_change(self, device_id: str, key: str, value: bool) -> None:
        prev = self._last_bool.get((device_id, key))
        if prev is value:
            return
        self._last_bool[(device_id, key)] = value
        kind = "relay" if key.startswith("relay_") else "input"
        await self.svc.store.telemetry_hub.add_state({
            "device_id": device_id, "state_kind": kind, "parameter_key": key,
            "old_value": str(prev) if prev is not None else None, "new_value": str(value),
            "metadata": {}})
        ev = "RELAY_STATE_CHANGED" if kind == "relay" else "INPUT_STATE_CHANGED"
        await self.emit_event(ev, device_id, f"{key} -> {value}", metadata={"key": key,
                                                                            "value": value})

    async def _evaluate_thresholds(self, device_id: str, key: str, sample: Sample) -> None:
        if sample.quality.name != "GOOD" or sample.value is None:
            return
        thresholds = [t for t in await self.svc.store.telemetry_hub.thresholds_for_device(device_id)
                      if t.parameter_key == key]
        now = sample.timestamp
        for thr in thresholds:
            fired = self._condition(thr, sample.value)
            state = self._thr_state.setdefault((thr.threshold_id, key), _ThresholdRuntime())
            if fired:
                if state.candidate_since is None:
                    state.candidate_since = now
                if (now - state.candidate_since).total_seconds() < thr.duration_s:
                    continue
                row = await self.svc.store.telemetry_hub.open_alarm({
                    "device_id": device_id, "parameter_key": key, "threshold_id": thr.threshold_id,
                    "alarm_type": thr.condition_type, "severity": thr.severity,
                    "triggering_value": str(sample.value), "threshold_value": self._thr_text(thr),
                    "triggered_at": now, "description": thr.description or thr.condition_type,
                    "metadata": {}})
                if row is not None:
                    publish_telemetry_alarm(
                        self.svc.hub,
                        device_id=device_id,
                        alarm_id=row.alarm_id,
                        action="created",
                        state=row.state,
                        parameter_key=key,
                        severity=row.severity,
                    )
                    await self.emit_event(
                        "ALARM_CREATED", device_id, row.description or "",
                        severity=row.severity, metadata={"alarm_id": row.alarm_id},
                    )
                    await self.emit_event("THRESHOLD_TRIGGERED", device_id, row.description or "",
                                          severity=row.severity)
            else:
                state.candidate_since = None
                await self._resolve_open(device_id, key, thr.threshold_id, now, sample.value)

    async def _resolve_open(self, device_id: str, key: str, threshold_id: int, now: datetime,
                            value: object) -> None:
        open_alarms = await self.svc.store.telemetry_hub.list_alarms(
            [device_id], active_only=True, limit=20, since=None)
        for alarm in open_alarms:
            if alarm.parameter_key != key or alarm.threshold_id != threshold_id:
                continue
            updated = await self.svc.store.telemetry_hub.transition_alarm(
                alarm.alarm_id, device_id, "RESOLVED", now=now)
            if updated:
                publish_telemetry_alarm(
                    self.svc.hub,
                    device_id=device_id,
                    alarm_id=alarm.alarm_id,
                    action="resolved",
                    state=updated.state,
                    parameter_key=key,
                    severity=alarm.severity,
                )
                await self.emit_event("ALARM_RESOLVED", device_id, alarm.description or "",
                                      metadata={"alarm_id": alarm.alarm_id, "value": str(value)})

    @staticmethod
    def _thr_text(thr: Any) -> str:
        parts = [f"{thr.condition_type}"]
        if thr.upper_bound is not None:
            parts.append(f"upper={thr.upper_bound}")
        if thr.lower_bound is not None:
            parts.append(f"lower={thr.lower_bound}")
        if thr.digital_equals is not None:
            parts.append(f"equals={thr.digital_equals}")
        return " ".join(parts)

    @staticmethod
    def _condition(thr: Any, value: object) -> bool:
        v = value
        h = thr.hysteresis
        match thr.condition_type:
            case "upper":
                return (
                    isinstance(v, int | float) and thr.upper_bound is not None
                    and v > thr.upper_bound
                )
            case "lower":
                return (
                    isinstance(v, int | float) and thr.lower_bound is not None
                    and v < thr.lower_bound
                )
            case "greater":
                return (
                    isinstance(v, int | float) and thr.upper_bound is not None
                    and v > thr.upper_bound - h
                )
            case "less":
                return (
                    isinstance(v, int | float) and thr.lower_bound is not None
                    and v < thr.lower_bound + h
                )
            case "equals":
                return thr.digital_equals is not None and bool(v) == thr.digital_equals
            case "digital":
                return thr.digital_equals is not None and bool(v) == thr.digital_equals
            case "in_range":
                return (isinstance(v, int | float) and thr.lower_bound is not None
                        and thr.upper_bound is not None and thr.lower_bound <= v <= thr.upper_bound)
            case "out_range":
                if not isinstance(v, int | float):
                    return False
                if thr.lower_bound is None or thr.upper_bound is None:
                    return False
                return v < thr.lower_bound or v > thr.upper_bound
        return False

    def tag_paths_for_device(self, device_id: str) -> list[str]:
        prefix = f"{PLATFORM_SITE}.devices.{device_id}."
        return [p for p in self.svc.hub.tags if p.startswith(prefix)]
