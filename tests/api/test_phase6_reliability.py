"""Phase 6.1: reliability, telemetry accounting, RPC lifecycle (integration / simulated E2E)."""

from __future__ import annotations

import asyncio
import json
import uuid
from typing import Any

import aiomqtt
import pytest

from backend.ingest import Ingest
from backend.settings import Settings
from simulators.native_device import NativeDeviceSim
from tests.api.conftest import Backend, make_settings
from tests.api.test_ingest_api import commands, owned_device, running, write
from tests.api.test_phase6_mqtt import mqtt_stack

pytestmark = [pytest.mark.integration, pytest.mark.postgres]
HOOK = "h" * 32


@pytest.fixture
def settings() -> Settings:
    return make_settings(signup_enabled=True, public_url="https://hub.test",
                         tcp_ingest_port=0, tcp_ingest_insecure=True,
                         tcp_ingest_host="127.0.0.1", broker_hook_token=HOOK)


async def test_telemetry_accounting_equation(backend: Backend) -> None:
    """Integration: every hub sample is either history-filtered or queued for storage."""
    b = backend
    _, _, _, device_id, secret = await owned_device(b, transports=["mqtt"])
    hub = b.services.hub
    hist = hub.history
    received0 = hub.stats.samples_received
    filtered0 = hub.stats.samples_filtered
    passed0 = hist.passed
    dedup0 = b.services.ingest.counters.get("telemetry_deduped", 0)
    async with mqtt_stack(b) as (broker, _):
        async with aiomqtt.Client(broker.host, broker.port, username=device_id,
                                  password=secret) as client:
            for i in range(8):
                await client.publish(
                    f"d/{device_id}/telemetry",
                    json.dumps({"msg_id": f"acct-{i}",
                                "values": {"power": 1.0 + i * 0.5, "relay_1": i % 2 == 0}}),
                    qos=1)
            await client.publish(
                f"d/{device_id}/telemetry",
                json.dumps({"msg_id": "acct-dup", "values": {"power": 99.0}}), qos=1)
            await client.publish(
                f"d/{device_id}/telemetry",
                json.dumps({"msg_id": "acct-dup", "values": {"power": 100.0}}), qos=1)
            path = f"platform.devices.{device_id}.power"
            await b.wait(lambda: path in hub.latest and hub.latest[path].value == 99.0)
            await asyncio.sleep(0.3)
    await hub.flush()
    received = hub.stats.samples_received - received0
    filtered = hub.stats.samples_filtered - filtered0
    passed = hist.passed - passed0
    deduped = b.services.ingest.counters.get("telemetry_deduped", 0) - dedup0
    assert received == filtered + passed
    assert deduped == 1
    assert hub.stats.buffered == 0


async def test_hero_rpc_set_values_api_lifecycle(backend: Backend) -> None:
    """Simulated E2E: HTTP RPC setValues -> control -> DB -> command history API."""
    b = backend
    _, sara, _, device_id, secret = await owned_device(b, transports=["mqtt"])
    tag = f"platform.devices.{device_id}.relay_1"
    sim = NativeDeviceSim(device_id, secret, {"relay_1": False})
    async with mqtt_stack(b) as (broker, _):
        async with running(sim.run_mqtt(broker.host, broker.port)):
            await b.wait(lambda: tag in b.services.hub.latest)
            r = await b.client.post(f"/api/platform/my/devices/{device_id}/rpc",
                                    headers=sara,
                                    json={"method": "setValues", "params": {"relay_1": True}})
            assert r.status_code == 200, r.text
            body = r.json()
            assert body["method"] == "setValues"
            cid = body["results"][0]["command_id"]
            await b.wait(lambda: sim.values.get("relay_1") is True)
            hist = await commands(b, sara, device_id)
            row = next(h for h in hist if h["command_id"] == cid)
            assert row["lifecycle"] in ("EXECUTING", "DONE")
            assert row["status"] in ("executed", "confirmed", "delivered", "sent")


async def test_hero_rpc_get_values_reads_cache(backend: Backend) -> None:
    """Integration: getValues reads live hub cache (no MQTT)."""
    b = backend
    _, sara, _, device_id, secret = await owned_device(b, transports=["mqtt"])
    path = f"platform.devices.{device_id}.power"
    async with mqtt_stack(b) as (broker, _):
        async with aiomqtt.Client(broker.host, broker.port, username=device_id,
                                  password=secret) as client:
            await client.publish(f"d/{device_id}/telemetry",
                                 json.dumps({"values": {"power": 12.34}}), qos=1)
            await b.wait(lambda: path in b.services.hub.latest)
    r = await b.client.post(f"/api/platform/my/devices/{device_id}/rpc",
                            headers=sara,
                            json={"method": "getValues", "params": {"keys": ["power"]}})
    assert r.status_code == 200, r.text
    assert r.json()["values"]["power"] == pytest.approx(12.34)


async def test_hero_mqtt_rpc_native_tag_keys(backend: Backend) -> None:
    """Simulated E2E: hero RPC MQTT body uses native tag key relay_1 in setValues params."""
    b = backend
    _, sara, _, device_id, secret = await owned_device(b, transports=["mqtt"])
    r = await b.client.patch(f"/api/platform/my/devices/{device_id}", headers=sara, json={
        "connection": {"transports": ["mqtt"], "hero_mqtt_rpc": True}})
    assert r.status_code == 200
    rpc_bodies: list[dict[str, Any]] = []
    tag = f"platform.devices.{device_id}.relay_1"
    sim = NativeDeviceSim(device_id, secret, {"relay_1": False})
    async with mqtt_stack(b) as (broker, mqtt):
        orig_publish = mqtt.publish

        async def capture_publish(topic: str, message: dict[str, Any]) -> None:
            if "/rpc/request/" in topic:
                rpc_bodies.append(message)
            await orig_publish(topic, message)

        mqtt.publish = capture_publish  # type: ignore[method-assign]
        async with running(sim.run_mqtt(broker.host, broker.port, hero_rpc=True)):
            await write(b, sara, tag, True)
            await b.wait(lambda: rpc_bodies)
        mqtt.publish = orig_publish
    assert rpc_bodies[0]["method"] == "setValues"
    assert "relay_1" in rpc_bodies[0]["params"]
    assert tag not in "".join(rpc_bodies[0]["params"])


async def test_duplicate_hero_rpc_response_does_not_regress_status(backend: Backend) -> None:
    """Simulated E2E: second identical rpc response is ignored once command is confirmed."""
    b = backend
    _, sara, _, device_id, secret = await owned_device(
        b, transports=["mqtt"])
    conn = {"transports": ["mqtt"], "hero_mqtt_rpc": True, "command_timeout_s": 8}
    await b.client.patch(f"/api/platform/my/devices/{device_id}", headers=sara, json={
        "connection": conn})
    tag = f"platform.devices.{device_id}.relay_1"
    sim = NativeDeviceSim(device_id, secret, {"relay_1": False})
    async with mqtt_stack(b) as (broker, _):
        async with running(sim.run_mqtt(broker.host, broker.port, hero_rpc=True)):
            result = await write(b, sara, tag, True)
            cid = str(result["request_id"])
            await b.wait(lambda: sim.values.get("relay_1") is True)
            driver = b.services.hub.drivers[device_id]
            dup = {"command_id": cid, "success": True, "value": True}
            await b.services.ingest.hero_rpc_ack(driver, dup, "mqtt")
            await b.services.ingest.hero_rpc_ack(driver, dup, "mqtt")
            row = await b.store.commands.get(cid)
            assert row is not None and row.status == "confirmed"


async def test_late_rpc_ack_after_timeout_is_ignored(backend: Backend) -> None:
    """Simulated E2E: ack after expired does not reopen the command."""
    b = backend
    _, sara, _, device_id, secret = await owned_device(b, transports=["mqtt"])
    sim = NativeDeviceSim(device_id, secret, {"relay_1": False})
    sim.silent = True
    tag = f"platform.devices.{device_id}.relay_1"
    ready = asyncio.Event()
    async with mqtt_stack(b) as (broker, _):
        async with running(sim.run_mqtt(broker.host, broker.port, ready=ready)):
            await ready.wait()
            await b.wait(lambda: tag in b.services.hub.latest)
            result = await write(b, sara, tag, True)
            cid = str(result["request_id"])
            assert result["result"] == "timeout"
            row = await b.store.commands.get(cid)
            assert row is not None and row.status == "expired"
            driver = b.services.hub.drivers[device_id]
            status = await b.services.ingest.ack(
                driver, {"command_id": cid, "status": "done"}, "mqtt")
            assert status == "ignored"
            row2 = await b.store.commands.get(cid)
            assert row2 is not None and row2.status == "expired"


async def test_invalid_rpc_response_increments_mqtt_dropped(backend: Backend) -> None:
    """Integration: malformed hero rpc response is dropped at ingest."""
    b = backend
    _, _, _, device_id, secret = await owned_device(b, transports=["mqtt"])
    async with mqtt_stack(b) as (broker, mqtt):
        dropped0 = mqtt.counters["dropped"]
        async with aiomqtt.Client(broker.host, broker.port, username=device_id,
                                  password=secret) as client:
            await client.publish(f"v1/device/{device_id}/rpc/response/{uuid.uuid4()}",
                                 json.dumps({"success": True}), qos=1)
            await asyncio.sleep(0.3)
        assert mqtt.counters["dropped"] >= dropped0 + 1


async def test_dedup_ring_resets_when_ingest_rebuilt(backend: Backend) -> None:
    """Integration: msg_id dedup persists in DB (Phase 7); rebuild still rejects same msg_id."""
    b = backend
    _, _, _, device_id, secret = await owned_device(b, transports=["mqtt"])
    body = {"msg_id": "persist-dedup", "values": {"power": 4.0}}
    async with mqtt_stack(b) as (broker, _):
        async with aiomqtt.Client(broker.host, broker.port, username=device_id,
                                  password=secret) as client:
            await client.publish(f"d/{device_id}/telemetry", json.dumps(body), qos=1)
            path = f"platform.devices.{device_id}.power"
            await b.wait(lambda: path in b.services.hub.latest)
    async with mqtt_stack(b) as (broker, mqtt):
        b.services.ingest = Ingest(b.services)
        b.services.ingest.svc = b.services
        b.services.hub.native_channel = b.services.ingest
        mqtt.ingest = b.services.ingest
        async with aiomqtt.Client(broker.host, broker.port, username=device_id,
                                  password=secret) as client:
            await client.publish(f"d/{device_id}/telemetry", json.dumps(body), qos=1)
            await asyncio.sleep(0.2)
        assert b.services.ingest.counters["telemetry"] == 0
        assert b.services.ingest.counters["telemetry_deduped"] >= 1


async def test_duplicate_msg_id_after_mqtt_reconnect(backend: Backend) -> None:
    """Integration: dedup survives MqttIngest stop/start on the same Ingest object."""
    b = backend
    _, _, _, device_id, secret = await owned_device(b, transports=["mqtt"])
    body = {"msg_id": "recon-dup", "values": {"power": 7.0}}
    async with mqtt_stack(b) as (broker, mqtt):
        async with aiomqtt.Client(broker.host, broker.port, username=device_id,
                                  password=secret) as client:
            await client.publish(f"d/{device_id}/telemetry", json.dumps(body), qos=1)
            await b.wait(lambda: f"platform.devices.{device_id}.power" in b.services.hub.latest)
            tel0 = b.services.ingest.counters["telemetry"]
            await mqtt.stop()
            await mqtt.start()
            for _ in range(40):
                if mqtt.connected:
                    break
                await asyncio.sleep(0.05)
            await client.publish(f"d/{device_id}/telemetry", json.dumps(body), qos=1)
            await asyncio.sleep(0.2)
    assert b.services.ingest.counters["telemetry"] == tel0


async def test_command_persisted_after_control_service_rebuild(backend: Backend) -> None:
    """Integration: command rows survive ingest replacement (pending recovery via DB)."""
    b = backend
    _, sara, _, device_id, secret = await owned_device(b, transports=["http"])
    tag = f"platform.devices.{device_id}.relay_1"
    sim = NativeDeviceSim(device_id, secret, {"relay_1": False})
    stop = asyncio.Event()
    async with running(sim.run_http(b.client, 0.05, stop)):
        result = await write(b, sara, tag, True)
        cid = str(result["request_id"])
    old = b.services.ingest
    b.services.ingest = Ingest(b.services)
    b.services.ingest.svc = b.services
    b.services.hub.native_channel = b.services.ingest
    row = await b.store.commands.get(cid)
    assert row is not None and str(row.command_id) == cid
    b.services.ingest = old
