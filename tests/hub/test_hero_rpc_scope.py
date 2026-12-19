"""Hero RPC scope: which methods use MQTT vs server-side HTTP only."""

from __future__ import annotations

import json

import pytest

from simulators.native_device import NativeDeviceSim


def test_native_hero_mqtt_handler_supports_set_values_only() -> None:
    sim = NativeDeviceSim("d_test_aaaaaaaaaaaaaaaa", "secret", {"relay_1": False})
    ok = sim._hero_command(  # noqa: SLF001 — contract surface for Hero MQTT RPC
        {"method": "setValues", "params": {"relay_1": True}, "command_id": "c1"},
        "req-1",
    )
    assert ok is not None and ok.get("success") is True
    denied = sim._hero_command({"method": "getValues", "params": {"keys": ["relay_1"]}}, "req-2")
    assert denied is not None and denied.get("success") is False


@pytest.mark.asyncio
async def test_mqtt_publish_command_hero_rpc_is_set_values_only() -> None:
    """publish_command(hero_rpc=True) encodes setValues; getValues is not a device MQTT RPC."""
    from unittest.mock import AsyncMock, MagicMock

    from backend.mqtt_ingest import MqttIngest

    ingest = MagicMock()
    ingest.driver = MagicMock(return_value=MagicMock())
    mi = MqttIngest(ingest, broker=MagicMock())
    mi.client = AsyncMock()
    mi.prefix = ""
    await mi.publish_command(
        "d_dev_aaaaaaaaaaaaaaaa",
        {"command_id": "00000000-0000-0000-0000-000000000001", "tag": "relay_1", "value": True},
        hero_rpc=True,
    )
    topic, body = mi.client.publish.call_args[0]
    assert topic.startswith("v1/device/d_dev_aaaaaaaaaaaaaaaa/rpc/request/")
    payload = json.loads(body)
    assert payload["method"] == "setValues"
    assert payload["params"] == {"relay_1": True}
