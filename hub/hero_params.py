"""Map IOT HERO MQTT attribute keys to native device tag keys.

Devices may publish flat names such as ``{device_id}_sensors_digital_3``. Platform products
use keys like ``input_3`` and ``relay_2``. Unknown keys are left unchanged so mixed payloads
still work.
"""

from __future__ import annotations

import re
from typing import Any

_DIGITAL = re.compile(r"^(.+)_sensors_digital_(\d+)$")
_ANALOG = re.compile(r"^(.+)_sensors_analog_(\d+)$")
_RELAY = re.compile(r"^(.+)_relays?_(\d+)$", re.I)


def map_attribute_keys(device_id: str, values: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in values.items():
        mapped = _one(device_id, key)
        out[mapped] = value
    return out


def _one(device_id: str, key: str) -> str:
    if key == f"{device_id}_reportInterval":
        return "__report_interval__"
    if key == f"{device_id}_threshold":
        return "__threshold_config__"
    for pattern, fmt in ((_DIGITAL, "input_{}"), (_ANALOG, "analog_{}"), (_RELAY, "relay_{}")):
        match = pattern.match(key)
        if match and match.group(1) == device_id:
            return fmt.format(match.group(2))
    if key.startswith(f"{device_id}_"):
        return key.removeprefix(f"{device_id}_")
    return key
