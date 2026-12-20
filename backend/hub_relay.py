"""Modules behind an ESP32 central hub (firmware/esp32-hub; contract in docs/fa/platform/
esp32-hub-for-opc-server.md).

A module (DEVICE 8DO / Relay-8 or any native device) works in one of two ways, and may switch
between them at any time:

* **standalone**: it signs in to the platform broker itself and uses ``d/<device_id>/...``;
* **behind a hub**: it talks to the hub on the building's LAN / Wi-Fi, and the hub, signed in as
  ONE device, carries its messages in an envelope:

      hub -> server  h/<hub_id>/state      retained {"state": "online|offline", ...}
                     h/<hub_id>/up         {"d": "<module>", "k": "telemetry|state|ack|..", "p": {}}
                     h/<hub_id>/alarm      {"code", "text", "at", "active"}
                     h/<hub_id>/scene_log  {"entries": [{"at", "scene", "by"}]}
      server -> hub  h/<hub_id>/down       {"type": "cmd|rules|config|ota", "d": "<id>", "p": {}}
                                           {"type": "time", "server_time": "<ISO UTC>"}

A hub may relay a module only when both have the same owner (the same home): a hub cannot speak
for someone else's device. The module keeps its own identity, tags, history and commands; only
the path changes. A command for a module last seen behind its hub (or registered on that
hub's RS-485 bus) goes to the hub first, and to the module's own link only if the hub hop
fails. Without a hub, the server only carries command and status: scenes, multi-module
schedules and RS-485 belong to the hub.
"""

from __future__ import annotations

import logging
import re
import time
from collections import deque
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

log = logging.getLogger(__name__)
ALLOW_CACHE_S = 60
UP_KINDS = ("telemetry", "state", "ack", "pairing", "local_log", "ota_status")
MAX_LOG = 100
HUB_MAX_MODULES = 32        # = MAX_MODULES in firmware/esp32-hub/config.h (checked by a test)


def modules_on_one_hub(via: dict[str, str], bus: dict[str, str], device_ids: set[str]) -> bool:
    """More than one module may share a scene or a schedule only when every one of them is
    behind the same hub. One module, or none, needs no hub (command and status only)."""
    if len(device_ids) <= 1:
        return True
    hubs: set[str] = set()
    for device_id in device_ids:
        hub = bus.get(device_id) or via.get(device_id)
        if not hub:
            return False
        hubs.add(hub)
    return len(hubs) == 1


def firmware_via_hub(offer: dict[str, Any], hub_addr: str | None, *, hub_id: str,
                     module_id: str, public_url: str = "", hub_port: int = 8080) -> dict[str, Any]:
    """The down-message that asks the hub to fetch a module image and offer it on the LAN."""
    release = offer["release_id"]
    host = str(hub_addr).split(":", 1)[0] if hub_addr else ""
    lan = f"http://{host}:{hub_port}/fw/{release}" if host else offer["url"]
    path = f"/ingest/v1/devices/{hub_id}/firmware/{release}?module={module_id}"
    base = public_url.rstrip("/")
    payload: dict[str, Any] = {
        "job_id": offer["job_id"], "release_id": release, "version": offer["version"],
        "sha256": offer["sha256"], "size": offer["size"], "url": lan,
        "fetch": f"{base}{path}" if base else path}
    from hub.firmware_sign import sign_digest

    digest = bytes.fromhex(str(offer["sha256"]))
    sig = sign_digest(digest)
    if sig:
        payload["sig"] = sig
    return {"type": "firmware", "d": module_id, "p": payload}


def sensor_event_allowed(seen_via: str | None, on_bus: bool, *,
                         behind_hub: bool = False) -> bool:
    """An alarm edge counts on the module's one active path.

    The RS-485 bus and a report that arrived through the home hub always count. While
    that hub is online, a leftover direct connection must not raise a second alarm.
    Alone (no hub, or the hub is offline and the module fell back to the cloud), the
    module's own link does.
    """
    if on_bus or seen_via == "hub":
        return True
    if behind_hub:
        return False
    return seen_via in ("http", "mqtt", "tcp")


def hub_uplink(lan: bool, wifi: bool, gsm_data: bool, registered: bool) -> str:
    """Which path the hub uses for the server. 4G is only the backup, and only when asked."""
    if lan:
        return "lan"
    if wifi:
        return "wifi"
    if gsm_data and registered:
        return "gsm"
    return "down"


def alias_of(identifier: str, used: set[str]) -> str:
    """A short name for SMS / the hub portal (lowercase letters and digits, at most 8): the end
    of the identifier (R8-000123 -> r8000123), made unique with a digit if needed."""
    base = re.sub(r"[^a-z0-9]", "", identifier.lower())[-8:] or "m"
    alias, n = base, 1
    while alias in used:
        n += 1
        alias = (base[: 8 - len(str(n))] + str(n))
    return alias


class HubRelay:
    def __init__(self, ingest: Any) -> None:
        self.ingest = ingest
        self.via: dict[str, str] = {}               # module id -> the hub it was last seen behind
        self.bus: dict[str, str] = {}                # RS-485 module id -> its hub (no direct link)
        self._seen_eid: set[str] = set()             # hub messages already applied (no double run)
        self.status: dict[str, dict[str, Any]] = {}      # hub id -> state, alarms, scene log
        self._allowed: dict[tuple[str, str], tuple[bool, float]] = {}
        self.counters = {"up": 0, "down": 0, "refused": 0}

    # --- who may relay whom -------------------------------------------------------------------

    async def allowed(self, hub_id: str, module_id: str) -> bool:
        key = (hub_id, module_id)
        now = time.monotonic()
        hit = self._allowed.get(key)
        if hit and hit[1] > now:
            return hit[0]
        owners = await self.ingest.svc.store.accounts.owner_orgs([hub_id, module_id])
        ok = hub_id != module_id and owners.get(hub_id) is not None \
            and owners.get(hub_id) == owners.get(module_id)
        self._allowed[key] = (ok, now + ALLOW_CACHE_S)
        if len(self._allowed) > 50_000:
            self._allowed.clear()
        return ok

    def forget(self, device_id: str) -> None:
        """Ownership changed (a reset, a new owner): ask again."""
        for key in [k for k in self._allowed if device_id in k]:
            del self._allowed[key]
        self.via.pop(device_id, None)
        self.bus.pop(device_id, None)

    def hub_online(self, hub_id: str) -> bool:
        return self.status.get(hub_id, {}).get("state") == "online"

    def route(self, module_id: str) -> str | None:
        """The one path for this module: its hub, or None when the module is on its own link.

        A module that last reported through the hub is reached only through that hub.
        When the hub is offline, or the module's latest report came in on its own link
        (the hub left the LAN, or the module is set to ignore it), the command goes direct.
        """
        hub_id = self.bus.get(module_id) or self.via.get(module_id)
        if hub_id is None or not self.hub_online(hub_id):
            return None
        if self.bus.get(module_id) == hub_id:
            return hub_id                                 # the bus has no direct path
        if self.ingest.seen_via.get(module_id) != "hub":
            return None                                   # cloud link, or the hub was ignored
        return hub_id

    def _hub(self, hub_id: str) -> dict[str, Any]:
        return self.status.setdefault(hub_id, {"state": "offline", "alarms": {},
                                               "scene_log": deque(maxlen=MAX_LOG),
                                               "relayed": set()})

    # --- hub -> server ------------------------------------------------------------------------

    async def message(self, hub_id: str, kind: str, data: Any) -> None:
        hub_driver = self.ingest.driver(hub_id)
        if hub_driver is None:
            self.counters["refused"] += 1
            return
        if not isinstance(data, dict):
            raise ValueError("hub messages are JSON objects")
        eid = data.get("eid")
        if isinstance(eid, str) and eid:
            if eid in self._seen_eid:
                return
            self._seen_eid.add(eid)
            if len(self._seen_eid) > 5000:
                self._seen_eid.clear()
        status = self._hub(hub_id)
        if kind != "state" or data.get("state") == "online":
            await hub_driver.touch()                      # any message keeps the hub online
        if kind == "state":
            await self._state(hub_id, hub_driver, status, data)
        elif kind == "up":
            await self._up(hub_id, status, data)
        elif kind == "alarm":
            code = str(data.get("code") or "")[:64]
            if not code:
                raise ValueError("alarm needs a code")
            if data.get("active", True):
                status["alarms"][code] = {"text": str(data.get("text") or "")[:200],
                                          "at": data.get("at")}
                log.warning("hub %s alarm %s: %s", hub_id, code, data.get("text"))
            else:
                status["alarms"].pop(code, None)
            await self._hub_values(hub_driver, status)
        elif kind == "scene_log":
            entries = data.get("entries")
            if isinstance(entries, list):
                for e in entries[:MAX_LOG]:
                    if isinstance(e, dict):
                        row = {k: e.get(k) for k in ("at", "scene", "by")}
                        if row not in status["scene_log"]:
                            status["scene_log"].append(row)
        elif kind == "ack":
            pass                                          # reserved for hub-level commands
        else:
            raise ValueError(f"unknown hub message {kind}")

    async def _state(self, hub_id: str, driver: Any, status: dict[str, Any],
                     data: dict[str, Any]) -> None:
        was = status["state"]
        status["state"] = "online" if data.get("state") == "online" else "offline"
        for key, name in (("firmware", "firmware"), ("local_addr", "local_addr"),
                          ("modules", "module_count"), ("online", "online_count"),
                          ("time_ok", "time_ok")):
            if key in data:
                status[name] = data[key]
        status["seen_at"] = self.ingest.clock().isoformat()
        await self.ingest.state(driver, data)
        await self._hub_values(driver, status)
        if status["state"] == "online" and was != "online":
            await self.welcome(hub_id)
        if status["state"] == "offline":
            for module_id in [m for m, h in self.via.items() if h == hub_id]:
                module = self.ingest.driver(module_id)
                if module is not None and self.ingest.seen_via.get(module_id) == "hub":
                    await module.state({"state": "offline"})

    async def welcome(self, hub_id: str) -> None:
        """A hub that has just come (back): the time (its RTC may have drifted), the devices it
        may let in (the home's own, by the SHA-256 of their secret) and its phone key."""
        await self.down(hub_id, {"type": "time", "server_time": self.ingest.clock().isoformat()})
        try:
            bundle = await self.registry_bundle(hub_id)
            await self.down(hub_id, {"type": "registry", **bundle})
            await self.push_hubconfig(hub_id)
            options = await self.ingest.svc.store.home.options_of(hub_id)
            scenes = options.get("hub_scenes")
            if isinstance(scenes, list) and scenes:
                await self.down(hub_id, {"type": "scenes", "scenes": scenes})
                self._hub(hub_id)["scenes"] = scenes
        except Exception:                         # noqa: BLE001 - the hub keeps what it has
            log.exception("hub %s: registry / settings not sent", hub_id)

    async def registry_bundle(self, hub_id: str) -> dict[str, Any]:
        """Active modules for this home hub and how many fit on hub firmware."""
        owners = await self.ingest.svc.store.accounts.owner_orgs([hub_id])
        owner = owners.get(hub_id)
        modules: list[dict[str, Any]] = []
        registered = 0
        if owner is not None:
            rows = await self.ingest.svc.store.claims.hub_registry(owner, hub_id)
            registered = len(rows)
            self.bus = {m: h for m, h in self.bus.items() if h != hub_id}
            used: set[str] = set()
            for r in rows:
                if self.ingest.driver(r["device_id"]) is None:
                    continue
                alias = alias_of(r["identifier"], used)
                used.add(alias)
                item: dict[str, Any] = {"id": r["device_id"], "secret_sha256": r["secret_hash"],
                                        "name": r["identifier"][:31], "alias": alias}
                options = r.get("options") if isinstance(r.get("options"), dict) else {}
                bus = options.get("rs485") if isinstance(options, dict) else None
                if isinstance(bus, dict):
                    addr = bus.get("addr")
                    if isinstance(addr, int) and 1 <= addr <= 247:
                        item["rtu"] = addr
                        if bus.get("kind") in ("relay", "input"):
                            item["kind"] = bus["kind"]
                        self.bus[r["device_id"]] = hub_id
                modules.append(item)
        active = len(modules)
        omitted = max(0, active - HUB_MAX_MODULES)
        if omitted:
            log.warning("hub %s: %d active modules for its registry, firmware holds %d; %d omitted",
                        hub_id, active, HUB_MAX_MODULES, omitted)
        sent = modules[:HUB_MAX_MODULES]
        return {
            "modules": sent,
            "module_registered": registered,
            "module_active": active,
            "module_total": active,
            "module_limit": HUB_MAX_MODULES,
            "module_omitted": omitted,
            "module_ids_omitted": [m["id"] for m in modules[HUB_MAX_MODULES:]],
        }

    async def registry(self, hub_id: str) -> list[dict[str, Any]]:
        return (await self.registry_bundle(hub_id))["modules"]

    async def push_hubconfig(self, hub_id: str) -> None:
        """The hub's local key for the phones (backend.local) and the time zone."""
        keys = await self.ingest.svc.local.ensure([hub_id])
        await self.send_hubconfig(hub_id, self.ingest.svc.local.config(keys.get(hub_id)))

    async def send_hubconfig(self, hub_id: str, local: dict[str, Any]) -> None:
        offset = datetime.now(ZoneInfo(self.ingest.svc.settings.timezone)).utcoffset()
        message: dict[str, Any] = {
            "type": "hubconfig", "local": local,
            "utc_offset_min": int(offset.total_seconds() // 60) if offset is not None else 210}
        options = await self.ingest.svc.store.home.options_of(hub_id)
        gsm = options.get("gsm") if isinstance(options.get("gsm"), dict) else None
        if gsm and gsm.get("contacts"):
            message["sms"] = {"enabled": bool(gsm.get("enabled", True))}
            message["contacts"] = gsm["contacts"]
        await self.down(hub_id, message)

    async def scenes(self, hub_id: str, scenes: list[dict[str, Any]]) -> None:
        """The owner's scenes for the hub. The hub runs them (also with no internet); the
        server never runs the same scenes itself (no double run)."""
        await self.ingest.svc.store.home.merge_options(hub_id, {"hub_scenes": scenes})
        self._hub(hub_id)["scenes"] = scenes
        await self.down(hub_id, {"type": "scenes", "scenes": scenes})

    async def run_scene(self, hub_id: str, scene_id: str) -> None:
        await self.down(hub_id, {"type": "scene_run", "id": scene_id})

    async def _hub_values(self, driver: Any, status: dict[str, Any]) -> None:
        """The hub's own tags (firmware/esp32-hub/product-template.json), where its product has
        them: modules online / total and active alarms."""
        values = {"modules_online": status.get("online_count"),
                  "modules_total": status.get("module_count"),
                  "alarms_active": len(status["alarms"])}
        known = {t.name for t in driver.device.tags}
        values = {k: v for k, v in values.items() if k in known and isinstance(v, int)}
        if values:
            try:
                await self.ingest.telemetry(driver, {"values": values})
            except ValueError:
                pass

    async def _up(self, hub_id: str, status: dict[str, Any], data: dict[str, Any]) -> None:
        module_id, kind, payload = str(data.get("d") or ""), data.get("k"), data.get("p")
        if kind not in UP_KINDS or not module_id:
            raise ValueError("up is {d, k, p}")
        if not await self.allowed(hub_id, module_id):
            self.counters["refused"] += 1
            log.info("hub %s may not relay %s (another owner)", hub_id, module_id)
            return
        if kind == "pairing":
            self.ingest.svc.claims.pairing_started(module_id)
            return
        driver = self.ingest.driver(module_id)
        if driver is None:
            self.counters["refused"] += 1
            return
        self.counters["up"] += 1
        self.via[module_id] = hub_id
        self.ingest.seen_via[module_id] = "hub"
        status["relayed"].add(module_id)
        payload = payload if isinstance(payload, dict) else {}
        if kind == "telemetry":
            await self.ingest.telemetry(driver, payload)
        elif kind == "state":
            await self.ingest.state(driver, payload)
        elif kind == "ack":
            await self.ingest.ack(driver, payload, "hub")
        elif kind == "ota_status":
            await self.ingest.ota(driver, payload)
        elif kind == "local_log":
            await self.ingest.svc.local.report_log(module_id, payload.get("entries"))

    # --- server -> hub ------------------------------------------------------------------------

    async def down(self, hub_id: str, message: dict[str, Any]) -> None:
        mqtt = self.ingest.mqtt
        if mqtt is None or not mqtt.connected:
            raise ConnectionError("platform broker not connected")
        self.counters["down"] += 1
        await mqtt.publish(f"h/{hub_id}/down", message)

    async def to_module(self, hub_id: str, module_id: str, kind: str,
                        payload: dict[str, Any]) -> None:
        await self.down(hub_id, {"type": kind, "d": module_id, "p": payload})

    async def stage_firmware(self, hub_id: str, module_id: str, offer: dict[str, Any],
                             public_url: str = "") -> None:
        """Hand a module firmware offer to its hub, which serves the image on the LAN."""
        status = self.status.get(hub_id) or {}
        await self.down(hub_id, firmware_via_hub(
            offer, status.get("local_addr"), hub_id=hub_id, module_id=module_id,
            public_url=public_url))

    def summary(self, hub_id: str) -> dict[str, Any]:
        s = self.status.get(hub_id)
        if s is None:
            return {"state": "unknown", "modules": [], "alarms": [], "scene_log": [],
                    "scenes": []}
        return {"state": s["state"], "firmware": s.get("firmware"),
                "scenes": s.get("scenes", []),
                "local_addr": s.get("local_addr"), "seen_at": s.get("seen_at"),
                "module_count": s.get("module_count"), "online_count": s.get("online_count"),
                "modules": sorted(m for m in s["relayed"] if self.via.get(m) == hub_id),
                "alarms": [{"code": c} | a for c, a in s["alarms"].items()],
                "scene_log": list(s["scene_log"])[-20:]}
