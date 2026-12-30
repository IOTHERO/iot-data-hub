"""TiTi Relay-8 / Input-8 Raspberry Pi MQTT V1 contract adapter.

Firmware topics stay:

    v1/device/{deviceId}/attributes
    v1/device/{deviceId}/rpc

This module does not replace the existing ThingsBoard-style Hero path
(`rpc/request/{command_id}` and `rpc/response/{command_id}`). It encodes and
correlates the firmware contract used by TiTi Relay-8 and TiTi Input-8.

Attributes ACK does not echo commandId. Callers must keep one in-flight V1
command per device.
"""

from __future__ import annotations

from typing import Any

RELAY8_CHANNELS = tuple(range(21, 29))
INPUT8_CHANNELS = tuple(range(1, 9))


def attributes_topic(device_id: str) -> str:
    return f"v1/device/{device_id}/attributes"


def rpc_topic(device_id: str) -> str:
    return f"v1/device/{device_id}/rpc"


def firmware_key_for_tag(device_id: str, tag: str) -> str:
    """Map a native OPC tag onto the firmware V1 attribute key."""
    name = tag.rsplit(".", 1)[-1]
    if name.startswith("relay_"):
        n = int(name.split("_", 1)[1])
        if 1 <= n <= 8:
            n = 20 + n
        if n not in RELAY8_CHANNELS:
            raise ValueError(f"unsupported relay tag {tag}")
        return f"{device_id}_relays_{n}"
    if name.startswith("input_"):
        n = int(name.split("_", 1)[1])
        if n == 11 or n in INPUT8_CHANNELS:
            return f"{device_id}_sensors_digital_{n}"
        raise ValueError(f"unsupported input tag {tag}")
    if name in {"reportInterval", "minIntervalMs", "staggerMs", "debounceMs"}:
        return f"{device_id}_{name}"
    raise ValueError(f"unsupported V1 tag {tag}")


def encode_set_values(device_id: str, tag: str, value: Any, command_id: str,
                      expires_at: Any = None) -> dict[str, Any]:
    key = firmware_key_for_tag(device_id, tag)
    body: dict[str, Any] = {
        "method": "setValues",
        "params": {key: value},
        "commandId": command_id,
    }
    if expires_at is not None:
        body["expires_at"] = expires_at
    return body


def encode_get_values(device_id: str, tags: list[str], command_id: str) -> dict[str, Any]:
    return {
        "method": "getValues",
        "params": {"keys": [firmware_key_for_tag(device_id, tag) for tag in tags]},
        "commandId": command_id,
    }


def correlate_attributes_ack(device_id: str, payload: dict[str, Any],
                             expected_keys: list[str]) -> dict[str, Any] | None:
    """Return done/failed when the attributes payload can close the in-flight command.

    Returns None when the payload is unrelated telemetry.
    """
    if not isinstance(payload, dict):
        return None
    err = payload.get(f"{device_id}_rpc_error")
    if err:
        return {"status": "failed", "error": str(err)}
    for key in expected_keys:
        if f"{key}_error" in payload:
            return {"status": "failed", "error": str(payload[f"{key}_error"])}
    if expected_keys and all(key in payload for key in expected_keys):
        values = {key: payload[key] for key in expected_keys}
        return {"status": "done", "value": values}
    return None
