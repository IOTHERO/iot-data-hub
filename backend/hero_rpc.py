"""RPC helpers for IOT HERO-style ``setValues`` / ``getValues`` over HTTP and MQTT.

Writes still go through :mod:`backend.control` (WriteGrant). Reads use the live hub cache.
"""

from __future__ import annotations

from typing import Any

from backend.errors import NotFound
from backend.rbac import Principal
from hub.drivers.native import NativeDriver
from hub.platform.devices import PLATFORM_SITE
from hub.storage.commands import CommandRecord


def lifecycle_label(status: str) -> str:
    """API-facing command step names (CREATED … DONE) mapped from the internal store."""
    return {
        "created": "CREATED",
        "sent": "SENT",
        "delivered": "RECEIVED",
        "executed": "EXECUTING",
        "confirmed": "DONE",
        "failed": "FAILED",
        "expired": "TIMEOUT",
    }.get(status, status.upper())


def command_view(record: CommandRecord) -> dict[str, Any]:
    return {
        "command_id": str(record.command_id),
        "device_id": record.device_id,
        "method": "setValues",
        "parameters": {record.tag_path.rsplit(".", 1)[-1]: record.value},
        "tag": record.tag_path,
        "status": record.status,
        "lifecycle": lifecycle_label(record.status),
        "transport": record.transport,
        "created_at": record.created_at.isoformat(),
        "sent_at": record.sent_at.isoformat() if record.sent_at else None,
        "delivered_at": record.delivered_at.isoformat() if record.delivered_at else None,
        "executed_at": record.executed_at.isoformat() if record.executed_at else None,
        "finished_at": record.finished_at.isoformat() if record.finished_at else None,
        "expires_at": record.expires_at.isoformat(),
        "error": record.error,
        "reason": record.reason,
    }


async def set_values(svc: Any, principal: Principal, device_id: str, values: dict[str, Any], *,
                     client_addr: str | None,
                     reason: str = "rpc:setValues") -> list[dict[str, Any]]:
    driver = svc.hub.drivers.get(device_id)
    if not isinstance(driver, NativeDriver):
        raise NotFound("device is not running")
    from hub.hero_params import map_attribute_keys

    mapped = map_attribute_keys(device_id, values)
    results = []
    for key, value in mapped.items():
        tag_path = f"{PLATFORM_SITE}.devices.{device_id}.{key}"
        result = await svc.control.request_write(
            principal, tag_path, value, reason, client_addr)
        record = await svc.store.commands.get(result.request_id)
        results.append({
            "tag": tag_path, "key": key, "command_id": str(result.request_id),
            "lifecycle": lifecycle_label(record.status) if record else "CREATED",
            "status": record.status if record else "created",
            "write_status": result.status, "message": result.message})
    return results


async def get_values(svc: Any, device_id: str, keys: list[str] | None) -> dict[str, Any]:
    driver = svc.hub.drivers.get(device_id)
    if not isinstance(driver, NativeDriver):
        raise NotFound("device is not running")
    from hub.hero_params import map_attribute_keys

    wanted = None if not keys else set(map_attribute_keys(device_id, {k: None for k in keys}))
    out: dict[str, Any] = {}
    for tag in driver.device.tags:
        if wanted is not None and tag.name not in wanted:
            continue
        sample = svc.hub.latest.get(f"platform.devices.{device_id}.{tag.name}")
        if sample is None:
            continue
        out[tag.name] = sample.value
    return out
