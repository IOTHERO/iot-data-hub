"""Local control: the phone switches devices over the home Wi-Fi while the internet is down.

* **Keys.** Each device has a local key (hub.platform.local_sign). The hub gives it to the device
  over its own connection (``{"type": "config", "local": {...}}``, also on
  ``GET /ingest/v1/devices/{id}/config``) and, through ``GET /api/platform/my/local-keys``, to
  the phones of members who may fully control it: owner and operator access, a role with
  ``device.operate``, and no access level with room / output / hour limits (those limits are
  enforced by the hub, which a phone on the Wi-Fi does not reach). Fetching is audited.
* **Rotation.** The key changes (version + 1, pushed to the device) when the device changes
  hands (claimed by a transfer, removed) and when a member of a home is removed or gets another
  role: an old phone's copy stops working the next time the device is online.
* **Address.** The device reports where it is on the home network (``local_addr`` in its state
  message); phones get it with the keys and also look for ``_titiswitch._tcp`` (mDNS).
* **Log.** What the device carried out locally reaches the hub afterwards
  (``{"type": "local_log", "entries": [...]}``) and is audited; its values arrive as telemetry.
"""

from __future__ import annotations

import ipaddress
import logging
from typing import Any
from uuid import UUID

from backend.names import for_module
from hub.platform.local_sign import new_key
from hub.platform.template import relay_payload

log = logging.getLogger(__name__)
LOCAL_PORT = 8080
MAX_LOG_ENTRIES = 200


def valid_addr(value: Any) -> str | None:
    """A private (home network) IPv4/IPv6 address, else None: a device cannot point phones at
    an address on the internet."""
    try:
        addr = ipaddress.ip_address(str(value).strip())
    except ValueError:
        return None
    return str(addr) if addr.is_private and not addr.is_loopback else None


class LocalControl:
    def __init__(self, svc: Any) -> None:
        self.svc = svc

    @property
    def store(self) -> Any:
        return self.svc.store

    def config(self, row: dict[str, Any] | None) -> dict[str, Any]:
        if row is None:
            return {"enabled": False}
        return {"enabled": True, "key": row["key"], "version": row["version"],
                "port": LOCAL_PORT}

    def link_for(self, device_id: str) -> dict[str, Any]:
        """The one uplink for a module. When a hub owns the device, that hub is the only
        link while it is on the LAN (``exclusive``); the module keeps the cloud address and
        uses it only after the hub has been gone. Alone, the module uses the cloud server.
        The revision is the local-key version: when it grows, an online device fetches this again.
        """
        relay = self.svc.ingest.relay
        hub = relay.bus.get(device_id) or relay.via.get(device_id)
        host = None
        if hub:
            raw = str((relay.status.get(hub) or {}).get("local_addr") or "")
            host = raw.split(":")[0] or None
        owned = hub is not None
        return {"order": ["hub", "server"] if owned else ["server"], "exclusive": owned,
                "hub_id": hub, "hub_host": host, "hub_port": 1883 if owned else None,
                "timezone": self.svc.settings.timezone}

    async def ensure(self, device_ids: list[str]) -> dict[str, dict[str, Any]]:
        """Every device gets a key the first time a phone asks; the device is told at once."""
        rows = await self.store.home.local_keys(device_ids)
        for device_id in device_ids:
            if device_id not in rows:
                rows[device_id] = await self.store.home.save_local_key(device_id, new_key())
                await self._push(device_id, rows[device_id])
        return rows

    async def rotate(self, device_ids: list[str], reason: str, actor: str = "hub") -> int:
        """New keys for the devices that have one (version + 1), pushed to each device."""
        existing = await self.store.home.local_keys(device_ids)
        for device_id in existing:
            row = await self.store.home.save_local_key(device_id, new_key())
            await self._push(device_id, row)
        if existing:
            await self.store.add_auth_audit("local_key_rotated", actor, detail={
                "devices": len(existing), "reason": reason})
        return len(existing)

    async def rotate_org(self, org_id: str, reason: str, actor: str = "hub") -> int:
        return await self.rotate(await self.store.home.org_device_ids(org_id), reason, actor)

    async def names(self, device_id: str) -> dict[str, Any]:
        """The device name and one name per channel, ready for the module."""
        record = await self.store.platform.device(None, device_id)
        template = await self.store.platform.template(record.product_id, record.version)
        owner = await self.store.accounts.owner_org(None, device_id)
        labels = await self.store.home.labels([owner], [device_id]) if owner else {}
        return for_module(record.name or "", template.tags, labels, device_id)

    async def relays(self, device_id: str) -> dict[str, Any] | None:
        """Coil timing from the product's latest published version (the maker's, not the menu)."""
        record = await self.store.platform.device(None, device_id)
        product = await self.store.platform.product(None, record.product_id)
        version = product.latest_published or record.version
        template = await self.store.platform.template(record.product_id, version)
        return relay_payload(template)

    async def document(self, device_id: str) -> dict[str, Any]:
        """Everything the module fetches on start, including the names it displays."""
        local = (await self.store.home.local_keys([device_id])).get(device_id)
        sms = await self.store.home.sms(device_id)
        local_cfg = self.config(local)
        try:
            names = await self.names(device_id)
        except Exception:  # noqa: BLE001 - a hub or an offline row still needs its key
            log.warning("names of %s left out of config", device_id)
            names = {"device": "", "channels": []}
        try:
            relays = await self.relays(device_id)
        except Exception:  # noqa: BLE001 - names and the key still go out
            log.warning("relay settings of %s left out of config", device_id)
            relays = None
        body: dict[str, Any] = {
            "type": "config", "local": local_cfg,
            "link": self.link_for(device_id) | {"rev": local_cfg.get("version") or 0},
            "sms": {"enabled": True, "key": sms["key"], "device_id": device_id} if sms
            else {"enabled": False},
            "names": names}
        if relays is not None:
            body["relays"] = relays
        return body

    async def push_product(self, product_id: UUID) -> None:
        """Send the current config to every board of this product."""
        offset = 0
        while True:
            try:
                rows, total = await self.store.platform.devices(
                    None, product_id=product_id, limit=100, offset=offset)
            except Exception:  # noqa: BLE001 - publishing the version already succeeded
                log.warning("devices of %s not listed for config push", product_id)
                return
            for row in rows:
                await self.push_config(row.device_id)
            offset += len(rows)
            if not rows or offset >= total:
                return

    async def push_config(self, device_id: str) -> None:
        """Send the current config. A newer config replaces an older one still queued."""
        try:
            await self.svc.ingest.send_message(device_id, await self.document(device_id))
        except Exception:  # noqa: BLE001 - the device fetches this again on its next start
            log.warning("config of %s not pushed now (device offline?)", device_id)

    async def _push(self, device_id: str, row: dict[str, Any]) -> None:
        relay = self.svc.ingest.relay
        if relay.hub_online(device_id):          # a central hub takes its key in hubconfig
            try:
                await relay.send_hubconfig(device_id, self.config(row))
            except Exception:  # noqa: BLE001 - sent again when the hub comes back
                log.warning("local key of hub %s not pushed now", device_id)
            return
        try:
            # The queue keeps one config, so a key change must carry the names too.
            await self.svc.ingest.send_message(device_id, await self.document(device_id))
        except Exception:  # noqa: BLE001 - the device also fetches it on its next start
            log.warning("local key of %s not pushed now (device offline?)", device_id)

    async def report_addr(self, device_id: str, value: Any) -> None:
        addr = valid_addr(value)
        if addr is not None:
            await self.store.home.set_local_addr(device_id, addr)

    async def report_log(self, device_id: str, entries: Any) -> int:
        if not isinstance(entries, list):
            raise ValueError('local_log is {"entries": [{"at", "tag", "value", "by"}...]}')
        kept = [{k: e.get(k) for k in ("at", "tag", "value", "by") if k in e}
                for e in entries[:MAX_LOG_ENTRIES] if isinstance(e, dict)]
        if kept:
            await self.store.add_auth_audit("local_commands_reported", device_id[:64],
                                            detail={"device_id": device_id, "entries": kept})
        return len(kept)
