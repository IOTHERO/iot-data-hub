"""Backward-compatible adapter for TiTi firmware MQTT V1 topics."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from backend.mqtt_ingest import MqttIngest, acl_allows
from hub.v1_device_contract import (
    correlate_attributes_ack,
    encode_get_values,
    encode_set_values,
    firmware_key_for_tag,
    rpc_topic,
)


DEVICE = "d_dev_aaaaaaaaaaaaaaaa"


def test_firmware_keys_match_relay8_and_input8_maps() -> None:
    assert firmware_key_for_tag(DEVICE, "relay_1") == f"{DEVICE}_relays_21"
    assert firmware_key_for_tag(DEVICE, "relay_21") == f"{DEVICE}_relays_21"
    assert firmware_key_for_tag(DEVICE, "relay_8") == f"{DEVICE}_relays_28"
    assert firmware_key_for_tag(DEVICE, "input_11") == f"{DEVICE}_sensors_digital_11"
    assert firmware_key_for_tag(DEVICE, "input_1") == f"{DEVICE}_sensors_digital_1"
    assert firmware_key_for_tag(DEVICE, "debounceMs") == f"{DEVICE}_debounceMs"


def test_set_and_get_payloads_use_firmware_command_id() -> None:
    body = encode_set_values(DEVICE, "relay_1", 1, "00000000-0000-0000-0000-000000000001")
    assert body["method"] == "setValues"
    assert body["params"] == {f"{DEVICE}_relays_21": 1}
    assert body["commandId"] == "00000000-0000-0000-0000-000000000001"
    get_body = encode_get_values(DEVICE, ["input_1", "input_8"], "get-1")
    assert get_body["params"]["keys"] == [
        f"{DEVICE}_sensors_digital_1",
        f"{DEVICE}_sensors_digital_8",
    ]


def test_ack_correlation_without_command_id_echo() -> None:
    key = f"{DEVICE}_relays_21"
    assert correlate_attributes_ack(DEVICE, {key: 1}, [key]) == {
        "status": "done", "value": {key: 1}}
    assert correlate_attributes_ack(
        DEVICE, {f"{DEVICE}_rpc_error": "expired"}, [key]
    ) == {"status": "failed", "error": "expired"}
    assert correlate_attributes_ack(DEVICE, {f"{DEVICE}_firmware": "1.2.0"}, [key]) is None


def test_acl_allows_firmware_rpc_subscribe_and_blocks_cross_device() -> None:
    assert acl_allows(DEVICE, f"v1/device/{DEVICE}/rpc", "subscribe")
    assert not acl_allows(DEVICE, "v1/device/other/rpc", "subscribe")
    assert acl_allows(DEVICE, f"v1/device/{DEVICE}/attributes", "publish")
    assert not acl_allows(DEVICE, f"v1/device/{DEVICE}/rpc", "publish")
    # Existing Hero ThingsBoard topics remain allowed.
    assert acl_allows(DEVICE, f"v1/device/{DEVICE}/rpc/request/9", "subscribe")
    assert acl_allows(DEVICE, f"v1/device/{DEVICE}/rpc/response/1", "publish")


@pytest.mark.asyncio
async def test_publish_command_v1_device_rpc_uses_firmware_topic() -> None:
    ingest = MagicMock()
    ingest.driver = MagicMock(return_value=MagicMock())
    mi = MqttIngest(ingest, broker=MagicMock())
    mi.client = AsyncMock()
    mi.prefix = ""
    await mi.publish_command(
        DEVICE,
        {"command_id": "00000000-0000-0000-0000-000000000001", "tag": "relay_1", "value": 1},
        v1_device_rpc=True,
    )
    topic, body = mi.client.publish.call_args[0]
    assert topic == rpc_topic(DEVICE)
    payload = json.loads(body)
    assert payload["params"] == {f"{DEVICE}_relays_21": 1}
    assert payload["commandId"] == "00000000-0000-0000-0000-000000000001"


@pytest.mark.asyncio
async def test_existing_hero_rpc_topic_is_unchanged() -> None:
    ingest = MagicMock()
    ingest.driver = MagicMock(return_value=MagicMock())
    mi = MqttIngest(ingest, broker=MagicMock())
    mi.client = AsyncMock()
    mi.prefix = ""
    await mi.publish_command(
        DEVICE,
        {"command_id": "00000000-0000-0000-0000-000000000001", "tag": "relay_1", "value": True},
        hero_rpc=True,
    )
    topic, _body = mi.client.publish.call_args[0]
    assert topic.startswith(f"v1/device/{DEVICE}/rpc/request/")
