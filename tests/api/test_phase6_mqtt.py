"""Phase 6: Hero MQTT and TiTi MQTT contracts, RPC, registry, dedup, persistence."""

from __future__ import annotations

import asyncio
import contextlib
import json

import pytest

from backend.hub_relay import HUB_MAX_MODULES
from backend.mqtt_ingest import MqttIngest
from backend.settings import Settings
from hub.hero_params import map_attribute_keys
from hub.models import Broker
from simulators.mqtt_sim import EmbeddedBroker
from simulators.native_device import NativeDeviceSim
from tests.api.conftest import Backend, make_settings
from tests.api.test_ingest_api import commands, owned_device, running, write

pytestmark = [pytest.mark.integration, pytest.mark.postgres]
HOOK = "h" * 32


@pytest.fixture
def settings() -> Settings:
    return make_settings(signup_enabled=True, public_url="https://hub.test",
                         tcp_ingest_port=0, tcp_ingest_insecure=True,
                         tcp_ingest_host="127.0.0.1", broker_hook_token=HOOK)


async def _mqtt_ingest(b: Backend) -> tuple[EmbeddedBroker, MqttIngest]:
    broker = EmbeddedBroker()
    await broker.__aenter__()
    mqtt = MqttIngest(b.services.ingest, Broker(broker_id="platform", host=broker.host,
                                                port=broker.port, keepalive_s=60))
    await mqtt.start()
    for _ in range(40):
        if mqtt.connected:
            return broker, mqtt
        await asyncio.sleep(0.05)
    raise RuntimeError("mqtt ingest did not connect")


@contextlib.asynccontextmanager
async def mqtt_stack(b: Backend):
    broker, mqtt = await _mqtt_ingest(b)
    b.services.ingest.mqtt = mqtt
    try:
        yield broker, mqtt
    finally:
        await mqtt.stop()
        await broker.__aexit__(None, None, None)


async def test_titi_mqtt_telemetry_and_command(backend: Backend) -> None:
    b = backend
    _, sara, _, device_id, secret = await owned_device(b, transports=["mqtt"])
    tag = f"platform.devices.{device_id}.relay_1"
    sim = NativeDeviceSim(device_id, secret, {"relay_1": False, "power": 1.0})
    async with mqtt_stack(b) as (broker, _):
        async with running(sim.run_mqtt(broker.host, broker.port, hero_rpc=False)):
            await b.wait(lambda: tag in b.services.hub.latest)
            assert b.services.hub.latest[tag].value is False
            await write(b, sara, tag, True)
            await b.wait(lambda: sim.values.get("relay_1") is True)


async def test_hero_attributes_map_to_tags(backend: Backend) -> None:
    b = backend
    _, _, _, device_id, secret = await owned_device(b, transports=["mqtt"])
    import aiomqtt

    relay_key = f"{device_id}_relay_1"
    mapped = map_attribute_keys(device_id, {relay_key: True})
    assert mapped == {"relay_1": True}
    path = f"platform.devices.{device_id}.relay_1"
    async with mqtt_stack(b) as (broker, mqtt):
        async with aiomqtt.Client(broker.host, broker.port, username=device_id,
                                  password=secret) as client:
            await client.publish(f"v1/device/{device_id}/attributes",
                                 json.dumps({relay_key: True}), qos=1)
            await b.wait(lambda: path in b.services.hub.latest and
                         b.services.hub.latest[path].value is True)


async def test_hero_rpc_mqtt_end_to_end(backend: Backend) -> None:
    b = backend
    _, sara, _, device_id, secret = await owned_device(
        b, transports=["mqtt"])
    conn = {"transports": ["mqtt"], "hero_mqtt_rpc": True}
    r = await b.client.patch(f"/api/platform/my/devices/{device_id}", headers=sara, json={
        "connection": conn})
    assert r.status_code == 200, r.text
    tag = f"platform.devices.{device_id}.relay_1"
    sim = NativeDeviceSim(device_id, secret, {"relay_1": False})
    ready = asyncio.Event()
    async with mqtt_stack(b) as (broker, _):
        async with running(sim.run_mqtt(broker.host, broker.port, hero_rpc=True, ready=ready)):
            await ready.wait()
            await b.wait(lambda: tag in b.services.hub.latest)
            result = await write(b, sara, tag, True)
            assert result["result"] == "applied", result
            assert sim.values.get("relay_1") is True
            hist = await commands(b, sara, device_id)
            assert hist[0]["lifecycle"] in ("EXECUTING", "DONE", "SENT", "RECEIVED")
            assert hist[0]["status"] in ("executed", "confirmed", "delivered", "sent")


async def test_mixed_titi_telemetry_ingests_digital_analog_relay(backend: Backend) -> None:
    b = backend
    _, _, _, device_id, secret = await owned_device(b, transports=["mqtt"])
    import aiomqtt

    paths = {
        f"platform.devices.{device_id}.relay_1": True,
        f"platform.devices.{device_id}.relay_2": False,
        f"platform.devices.{device_id}.power": 2.5,
    }
    body = {"values": {"relay_1": True, "relay_2": False, "power": 2.5}}
    async with mqtt_stack(b) as (broker, _):
        async with aiomqtt.Client(broker.host, broker.port, username=device_id,
                                  password=secret) as client:
            await client.publish(f"d/{device_id}/telemetry", json.dumps(body), qos=1)
            for path, want in paths.items():
                await b.wait(lambda p=path, w=want: (
                    p in b.services.hub.latest and b.services.hub.latest[p].value == w))


async def test_telemetry_updates_follow_publish_order(backend: Backend) -> None:
    b = backend
    _, _, _, device_id, secret = await owned_device(b, transports=["mqtt"])
    import aiomqtt

    path = f"platform.devices.{device_id}.power"
    async with mqtt_stack(b) as (broker, _):
        async with aiomqtt.Client(broker.host, broker.port, username=device_id,
                                  password=secret) as client:
            for seq, value in enumerate((1.0, 2.0, 3.0)):
                await client.publish(f"d/{device_id}/telemetry",
                                     json.dumps({"values": {"power": value}, "seq": seq}),
                                     qos=1)
                await b.wait(lambda v=value: (
                    path in b.services.hub.latest and b.services.hub.latest[path].value == v))
            assert b.services.hub.latest[path].value == 3.0


async def test_mqtt_ingest_reconnect_keeps_command_rows(backend: Backend) -> None:
    b = backend
    _, sara, _, device_id, secret = await owned_device(b, transports=["mqtt"])
    tag = f"platform.devices.{device_id}.relay_1"
    sim = NativeDeviceSim(device_id, secret, {"relay_1": False})
    async with mqtt_stack(b) as (broker, mqtt):
        async with running(sim.run_mqtt(broker.host, broker.port)):
            result = await write(b, sara, tag, True)
            cid = str(result["request_id"])
            await mqtt.stop()
            await mqtt.start()
            for _ in range(40):
                if mqtt.connected:
                    break
                await asyncio.sleep(0.05)
            row = await b.store.commands.get(cid)
            assert row is not None and str(row.command_id) == cid


async def test_duplicate_msg_id_is_ignored(backend: Backend) -> None:
    b = backend
    _, _, _, device_id, secret = await owned_device(b, transports=["mqtt"])
    import aiomqtt

    path = f"platform.devices.{device_id}.power"
    body = {"msg_id": "dup-1", "values": {"power": 3.3}}
    async with mqtt_stack(b) as (broker, mqtt):
        async with aiomqtt.Client(broker.host, broker.port, username=device_id,
                                  password=secret) as client:
            await client.publish(f"d/{device_id}/telemetry", json.dumps(body), qos=1)
            await b.wait(lambda: path in b.services.hub.latest)
            tel0 = b.services.ingest.counters.get("telemetry", 0)
            await client.publish(f"d/{device_id}/telemetry", json.dumps(body), qos=1)
            await asyncio.sleep(0.3)
            assert b.services.ingest.counters.get("telemetry", 0) == tel0
            assert b.services.hub.latest[path].value == 3.3


async def test_hub_registry_reports_registered_active_and_omitted(backend: Backend) -> None:
    from unittest.mock import AsyncMock, MagicMock

    relay = backend.services.ingest.relay
    ingest = backend.services.ingest
    rows = [{"device_id": f"d{i:032x}"[:22], "secret_hash": "ab" * 32,
             "identifier": f"M{i}", "options": {}} for i in range(HUB_MAX_MODULES + 2)]
    ingest.svc.store.accounts.owner_orgs = AsyncMock(return_value={"hub1": "home1"})
    ingest.svc.store.claims.hub_registry = AsyncMock(return_value=rows)
    ingest.driver = MagicMock(return_value=object())
    bundle = await relay.registry_bundle("hub1")
    assert bundle["module_registered"] == HUB_MAX_MODULES + 2
    assert bundle["module_active"] == HUB_MAX_MODULES + 2
    assert bundle["module_omitted"] == 2
    assert len(bundle["module_ids_omitted"]) == 2


async def test_command_rows_persist_when_ingest_is_rebuilt(backend: Backend) -> None:
    b = backend
    _, sara, _, device_id, _ = await owned_device(b, transports=["http"])
    tag = f"platform.devices.{device_id}.relay_1"
    result = await write(b, sara, tag, True)
    cid = result["request_id"]
    row = await b.store.commands.get(cid)
    assert row is not None
    from backend.ingest import Ingest

    old = b.services.ingest
    b.services.ingest = Ingest(b.services)
    b.services.ingest.svc = b.services
    b.services.hub.native_channel = b.services.ingest
    row2 = await b.store.commands.get(cid)
    assert row2 is not None and str(row2.command_id) == str(cid)
    b.services.ingest = old
