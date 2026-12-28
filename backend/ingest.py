"""Device ingest: native devices (hub.drivers.native) over MQTT, HTTP and TCP.

Every transport ends here: the device is authenticated with its credential (platform phase 3;
over MQTT the broker does that through the hooks in backend.api.ingest), its messages go to
its driver, and commands go back over the transport the device is reachable on:

* the home hub first, when the module was last seen behind one (or it is on that hub's RS-485
  bus); if that hop fails, the device's own link is used;
* else an open TCP session (immediate),
* else the platform MQTT broker (``d/<device_id>/cmd``) when the device uses MQTT,
* else a queue the device fetches over HTTP (``GET /ingest/v1/devices/<id>/commands``).

Acks advance the command's status (hub.storage.commands). A device acks only its own
commands. Credentials are checked against the database, a valid one is cached for a minute;
failures are audited (``device_auth_failed``) and rate limited per address.
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import logging
import time
from collections import deque
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from hub.drivers.base import DriverError, utcnow
from hub.drivers.native import NativeDriver
from hub.models import NativeDevice

log = logging.getLogger(__name__)
AUTH_CACHE_S = 60
MAX_QUEUED = 100
FAILURES_PER_ADDR = 20          # per 10 minutes


class DeviceAuthError(Exception):
    pass


def paths_in_order(*, hub: str | None, tcp: bool, mqtt: bool, http: bool) -> list[str]:
    """Where a command or a setting is sent. A module behind a hub is reached through the hub
    first (the hub is its server on the LAN); the device's own link is the fallback."""
    order: list[str] = []
    if hub:
        order.append("hub")
    if tcp:
        order.append("tcp")
    if mqtt:
        order.append("mqtt")
    if http:
        order.append("http")
    return order


class DeviceRateLimited(ValueError):
    """The device sends more than HUB_DEVICE_MSG_RATE messages per second: dropped."""


class Ingest:
    def __init__(self, svc: Any, clock: Callable[[], datetime] = utcnow) -> None:
        self.svc = svc
        self.clock = clock
        self.tcp: dict[str, Callable[[dict[str, Any]], Awaitable[None]]] = {}
        self.queues: dict[str, deque[dict[str, Any]]] = {}
        self.mqtt: Any = None        # backend.mqtt_ingest.MqttIngest, when configured
        self._auth: dict[tuple[str, str], float] = {}
        self._failures: dict[str, deque[float]] = {}
        self.counters = {"telemetry": 0, "telemetry_deduped": 0, "acks": 0, "commands": 0,
                         "auth_failed": 0, "rejected": 0, "rate_limited": 0}
        self._buckets: dict[str, list[float]] = {}     # device_id -> [tokens, last refill]
        # how each device last reached the hub: a device allowed every transport but running
        # HTTP firmware must get its commands in the HTTP queue, not on a broker it never reads
        self.seen_via: dict[str, str] = {}
        from backend.hub_relay import HubRelay
        self.relay = HubRelay(self)                  # modules behind a central hub
        self._limit_logged: dict[str, float] = {}
        self._msg_ids: dict[str, deque[str]] = {}       # device_id -> recent msg_id (dedup)

    # --- authentication -----------------------------------------------------------------------

    async def authenticate(self, device_id: str, secret: str, client_addr: str | None,
                           transport: str) -> NativeDriver:
        """The running driver of a native device whose credential is ``secret``."""
        ok = await self._credential_ok(device_id, secret, client_addr)
        driver = self.driver(device_id) if ok else None
        if driver is None or transport not in driver.device.connection.transports:
            await self._refused(device_id, client_addr, transport,
                                "credential" if not ok else "not running or transport off")
        assert driver is not None                 # noqa: S101 - _refused raised otherwise
        self.seen_via[device_id] = transport
        await driver.touch()                      # any signed-in contact keeps it online
        return driver

    def _use_mqtt(self, device_id: str, transports: list[str]) -> bool:
        """The platform broker for this device: it is up, the device may use it, and the
        device was not last seen over HTTP (then it polls the HTTP queue instead)."""
        return (self.mqtt is not None and self.mqtt.connected and "mqtt" in transports
                and not (self.seen_via.get(device_id) == "http" and "http" in transports))

    async def pairing(self, device_id: str, secret: str, client_addr: str | None,
                      transport: str) -> None:
        """Pairing mode reported by a device that may not run yet (not claimed, not enabled):
        only its credential is checked."""
        if not await self._credential_ok(device_id, secret, client_addr):
            await self._refused(device_id, client_addr, transport, "credential")
        self.svc.claims.pairing_started(device_id)

    async def broker_connect(self, device_id: str, secret: str, client_addr: str | None) -> None:
        """The broker asks whether the device may connect: a valid credential. A device that does
        not run yet (not claimed or not enabled) may connect too, to report pairing mode; the
        ACL keeps it to its own topics and its other messages are dropped until it runs."""
        if not await self._credential_ok(device_id, secret, client_addr):
            await self._refused(device_id, client_addr, "mqtt", "credential")
        driver = self.driver(device_id)
        if driver is not None:
            if "mqtt" not in driver.device.connection.transports:
                await self._refused(device_id, client_addr, "mqtt", "transport off")
            self.seen_via[device_id] = "mqtt"
            await driver.touch()

    async def _credential_ok(self, device_id: str, secret: str, client_addr: str | None
                             ) -> bool:
        now = time.monotonic()
        failures = self._failures.setdefault(client_addr or "-", deque())
        while failures and now - failures[0] > 600:
            failures.popleft()
        if len(failures) >= FAILURES_PER_ADDR:
            raise DeviceAuthError("too many failed sign-ins from this address")
        digest = hashlib.sha256(secret.encode("utf-8")).hexdigest()
        key = (device_id, digest)
        ok = self._auth.get(key, 0) > now
        if not ok:
            ok = bool(secret) and await self.svc.claims.credential_valid(device_id, secret)
            if ok:
                self._auth[key] = now + AUTH_CACHE_S
                if len(self._auth) > 100_000:
                    self._auth.clear()
        return ok

    async def _refused(self, device_id: str, client_addr: str | None, transport: str,
                       reason: str) -> None:
        self._failures.setdefault(client_addr or "-", deque()).append(time.monotonic())
        self.counters["auth_failed"] += 1
        await self.svc.store.add_auth_audit(
            "device_auth_failed", device_id[:64], client_addr=client_addr,
            detail={"transport": transport, "reason": reason})
        raise DeviceAuthError("unknown device or wrong credential")

    def driver(self, device_id: str) -> NativeDriver | None:
        driver = self.svc.hub.drivers.get(device_id)
        return driver if isinstance(driver, NativeDriver) else None

    def forget(self, device_id: str) -> None:
        """A credential was rotated or the device removed: sign in again."""
        for key in [k for k in self._auth if k[0] == device_id]:
            del self._auth[key]
        self.relay.forget(device_id)

    # --- device -> hub ------------------------------------------------------------------------

    def admit(self, device_id: str) -> None:
        """Token bucket per device (HUB_DEVICE_MSG_RATE / _BURST); raises DeviceRateLimited."""
        rate = self.svc.settings.device_msg_rate
        if rate <= 0:
            return
        burst = float(self.svc.settings.device_msg_burst)
        now = time.monotonic()
        bucket = self._buckets.get(device_id)
        if bucket is None:
            if len(self._buckets) > 200_000:
                self._buckets.clear()
            bucket = self._buckets[device_id] = [burst, now]
        bucket[0] = min(burst, bucket[0] + (now - bucket[1]) * rate)
        bucket[1] = now
        if bucket[0] >= 1:
            bucket[0] -= 1
            return
        self.counters["rate_limited"] += 1
        if now - self._limit_logged.get(device_id, 0) > 60:     # once a minute per device
            self._limit_logged[device_id] = now
            log.warning("device %s sends more than %s messages/s: messages dropped",
                        device_id, rate)
        raise DeviceRateLimited(f"more than {rate:g} messages per second; slow down")

    def _duplicate_msg(self, device_id: str, msg_id: str) -> bool:
        ring = self._msg_ids.setdefault(device_id, deque(maxlen=500))
        if msg_id in ring:
            return True
        ring.append(msg_id)
        return False

    async def telemetry(self, driver: NativeDriver, payload: Any) -> int:
        self.admit(driver.device.device_id)
        device_id = driver.device.device_id
        if isinstance(payload, dict) and payload.get("msg_id") is not None:
            msg_id = str(payload["msg_id"])
            if await self._duplicate_telemetry(device_id, msg_id):
                self.counters["telemetry_deduped"] += 1
                hub = getattr(self.svc, "telemetry_hub", None)
                if hub is not None:
                    await hub.record_duplicate()
                return 0
        config_keys = {"__report_interval__", "__threshold_config__"}
        if isinstance(payload, dict) and isinstance(payload.get("values"), dict):
            vals = dict(payload["values"])
            cfg = {k: vals.pop(k) for k in list(vals) if k in config_keys}
            if cfg and getattr(self.svc, "telemetry_hub", None) is not None:
                with contextlib.suppress(Exception):
                    await self.svc.telemetry_hub.apply_device_config(device_id, cfg)
            payload = payload | {"values": vals}
            if not vals:
                self.counters["telemetry"] += 1
                return 0
        self.counters["telemetry"] += 1
        try:
            return await driver.receive(payload)
        except ValueError:
            self.counters["rejected"] += 1
            hub = getattr(self.svc, "telemetry_hub", None)
            if hub is not None:
                await hub.record_rejected()
            raise

    async def _duplicate_telemetry(self, device_id: str, msg_id: str) -> bool:
        ring = self._msg_ids.setdefault(device_id, deque(maxlen=500))
        if msg_id in ring:
            return True
        remember = getattr(self.svc.store, "telemetry_hub", None)
        if remember is not None:
            new = await remember.remember_msg_id(device_id, msg_id, self.clock())
            if not new:
                ring.append(msg_id)
                return True
        ring.append(msg_id)
        return False

    async def state(self, driver: NativeDriver, payload: Any) -> None:
        """``{"state": "online", "firmware": "1.4.2"}``: the firmware version is kept.
        ``{"state": "pairing"}``: the owner holds the device's button (claims are accepted for a
        short window, products with require_pairing)."""
        self.admit(driver.device.device_id)
        if isinstance(payload, dict) and payload.get("state") == "pairing":
            self.svc.claims.pairing_started(driver.device.device_id)
            await driver.touch()
            return
        await driver.state(payload)
        if isinstance(payload, dict) and payload.get("local_addr"):
            await self.svc.local.report_addr(driver.device.device_id, payload["local_addr"])
        firmware = payload.get("firmware") if isinstance(payload, dict) else None
        if isinstance(firmware, str) and firmware.strip():
            await self.svc.store.versions.report_firmware(driver.device.device_id,
                                                          firmware.strip())
        rev = payload.get("config_rev") if isinstance(payload, dict) else None
        if isinstance(rev, int):
            row = (await self.svc.store.home.local_keys(
                [driver.device.device_id])).get(driver.device.device_id)
            if row is not None and rev < int(row["version"]):
                await self.svc.local._push(driver.device.device_id, row)

    async def ota(self, driver: NativeDriver, payload: Any) -> str:
        """The device reports on a firmware job: downloading / installed / failed."""
        if not isinstance(payload, dict) or payload.get("status") not in (
                "downloading", "installed", "failed"):
            raise ValueError('ota is {"job_id": ..., "status": "downloading|installed|failed"}')
        try:
            job_id = UUID(str(payload.get("job_id")))
        except ValueError:
            raise ValueError("job_id is not a UUID") from None
        version = payload.get("version") if isinstance(payload.get("version"), str) else None
        record = await self.svc.store.versions.advance_job(
            job_id, driver.device.device_id, payload["status"], version=version,
            error=str(payload.get("error"))[:500] if payload["status"] == "failed" else None)
        if record is not None and payload["status"] == "installed" and version:
            await self.svc.store.versions.report_firmware(driver.device.device_id, version)
        return record.status if record else "ignored"

    async def send_ota(self, device_id: str, message: dict[str, Any]) -> str:
        """Offer a firmware job: TCP session, platform broker (d/<id>/ota), else HTTP queue."""
        driver = self.driver(device_id)
        transports = driver.device.connection.transports if driver else ["http"]
        sent = await self._deliver(device_id, transports, message, ota=True)
        if sent == "http":
            return "http"
        if sent is None:
            self.queues.setdefault(device_id, deque(maxlen=MAX_QUEUED)).append(message)
            return "http"
        await self.svc.store.versions.advance_job(UUID(message["job_id"]), device_id, "sent")
        return sent

    async def send_message(self, device_id: str, message: dict[str, Any]) -> str | None:
        """A non-command message for the device (``type``: ``rules`` = its local automations,
        ``config`` = settings such as the SMS password): an open TCP session, the platform
        broker (``d/<id>/<type>``), else the HTTP queue. None if the device is not running."""
        driver = self.driver(device_id)
        if driver is None:
            return None
        transports = driver.device.connection.transports
        sent = await self._deliver(device_id, transports, message, kind=message.get("type"))
        if sent == "http" or sent is None:
            queue = self.queues.setdefault(device_id, deque(maxlen=MAX_QUEUED))
            for old in [m for m in queue if m.get("type") == message["type"]]:
                queue.remove(old)              # only the newest rules / config matter
            queue.append(message)
            return "http"
        return sent

    async def hero_rpc_ack(self, driver: NativeDriver, payload: Any, transport: str) -> str:
        """Map an IOT HERO ``v1/device/.../rpc/response`` payload onto a command ack."""
        if not isinstance(payload, dict):
            raise ValueError("rpc response must be a JSON object")
        if payload.get("command_id"):
            status = "done" if payload.get("success", True) else "failed"
            return await self.ack(driver, {
                "command_id": payload["command_id"], "status": status,
                "error": payload.get("error"), "value": payload.get("value")}, transport)
        raise ValueError("rpc response needs command_id")

    async def ack(self, driver: NativeDriver, payload: Any, transport: str) -> str:
        """Advance a command from the device's ack; returns the new status (or 'ignored')."""
        if not isinstance(payload, dict):
            raise ValueError('ack is {"command_id": ..., "status": "received|done|failed"}')
        status = {"received": "delivered", "done": "executed", "failed": "failed"}.get(
            str(payload.get("status")))
        try:
            command_id = UUID(str(payload.get("command_id")))
        except ValueError:
            raise ValueError("command_id is not a UUID") from None
        if status is None:
            raise ValueError("status must be received, done or failed")
        self.counters["acks"] += 1
        error = str(payload.get("error"))[:500] if status == "failed" else None
        record = await self.svc.store.commands.advance(
            command_id, status, self.clock(), transport=transport, error=error,
            device_id=driver.device.device_id)
        driver.ack(payload | {"command_id": str(command_id)})
        return record.status if record else "ignored"

    # --- hub -> device (the NativeDriver's channel) -------------------------------------------

    async def send(self, device: NativeDevice, command: dict[str, Any]) -> str:
        expires = self.clock() + timedelta(seconds=device.connection.command_timeout_s)
        message = command | {"expires_at": expires.isoformat()}
        transports = device.connection.transports
        transport = await self._deliver(device.device_id, transports,
                                        {"type": "command", **message}, command=message)
        if transport == "http":
            self.counters["commands"] += 1
            return "http"                     # "sent" once the device fetches it
        if transport is None:
            raise DriverError("the device is not connected on any of its transports")
        self.counters["commands"] += 1
        await self.svc.store.commands.advance(UUID(command["command_id"]), "sent",
                                              self.clock(), transport=transport)
        return transport

    async def _deliver(self, device_id: str, transports: list[str], message: dict[str, Any],
                       *, command: dict[str, Any] | None = None, kind: str | None = None,
                       ota: bool = False) -> str | None:
        """Hub first, then the device's own link. A hub that cannot be reached is skipped,
        so a module is never stuck behind a hub the broker cannot see. ``http`` means the
        caller queues the message; None means nothing accepted it."""
        session = self.tcp.get(device_id)
        hub_id = self.relay.route(device_id)
        # commands use HTTP only when the device lists it; firmware offers and settings
        # (rules, config) keep the HTTP queue as a last resort, as they did before
        http = "http" in transports if command is not None else True
        order = paths_in_order(
            hub=hub_id,
            tcp=session is not None and "tcp" in transports,
            mqtt=self._use_mqtt(device_id, transports),
            http=http)
        for path in order:
            try:
                if path == "hub":
                    slot = "cmd" if command is not None else ("ota" if ota else kind or "config")
                    body = command if command is not None else message
                    await self.relay.to_module(hub_id, device_id, slot, body)
                elif path == "tcp":
                    await session(message)
                elif path == "mqtt":
                    if command is not None:
                        hero = False
                        v1_device = False
                        driver = self.driver(device_id)
                        if driver is not None:
                            hero = bool(getattr(driver.device.connection, "hero_mqtt_rpc", False))
                            v1_device = bool(getattr(driver.device.connection,
                                                     "mqtt_v1_device_rpc", False))
                        await self.mqtt.publish_command(
                            device_id, command, hero_rpc=hero, v1_device_rpc=v1_device)
                    elif ota:
                        await self.mqtt.publish(f"d/{device_id}/ota", message)
                    else:
                        await self.mqtt.publish(f"d/{device_id}/{kind}", message)
                else:
                    if command is not None or ota:
                        self.queues.setdefault(device_id, deque(maxlen=MAX_QUEUED)).append(
                            command if command is not None else message)
                    return "http"
                return path
            except ConnectionError:
                if path != "hub":
                    raise
                log.warning("hub %s did not take a message for %s; trying the device link",
                            hub_id, device_id)
        return None

    async def fetch(self, driver: NativeDriver, limit: int = 20) -> list[dict[str, Any]]:
        """Commands waiting for an HTTP device (they count as sent now); expired ones drop."""
        queue = self.queues.get(driver.device.device_id)
        out: list[dict[str, Any]] = []
        now = self.clock()
        while queue and len(out) < limit:
            message = queue.popleft()
            if message.get("type") == "ota":           # a firmware offer, not a command
                out.append(message)
                await self.svc.store.versions.advance_job(
                    UUID(message["job_id"]), driver.device.device_id, "sent")
                continue
            if message.get("type") in ("rules", "config"):
                out.append(message)
                continue
            if datetime.fromisoformat(message["expires_at"]) < now:
                continue
            out.append(message)
            await self.svc.store.commands.advance(UUID(message["command_id"]), "sent", now,
                                                  transport="http")
        return out

    async def close(self) -> None:
        with contextlib.suppress(Exception):
            if self.mqtt is not None:
                await self.mqtt.stop()
        await asyncio.sleep(0)
