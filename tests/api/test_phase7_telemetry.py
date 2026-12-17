"""Phase 7: thresholds, alarms, events, telemetry APIs (integration)."""

from __future__ import annotations

import asyncio
import json

import pytest

from backend.settings import Settings
from hub.hero_params import map_attribute_keys
from tests.api.conftest import Backend, make_settings
from tests.api.test_ingest_api import owned_device
from tests.api.test_phase6_mqtt import mqtt_stack

pytestmark = [pytest.mark.integration, pytest.mark.postgres]
HOOK = "h" * 32


@pytest.fixture
def settings() -> Settings:
    return make_settings(signup_enabled=True, public_url="https://hub.test",
                         tcp_ingest_port=0, tcp_ingest_insecure=True,
                         tcp_ingest_host="127.0.0.1", broker_hook_token=HOOK)


async def test_threshold_crud_and_alarm_lifecycle(backend: Backend) -> None:
    b = backend
    _, sara, _, device_id, secret = await owned_device(b, transports=["mqtt"])
    tag = f"platform.devices.{device_id}.power"
    r = await b.client.post(f"/api/platform/my/devices/{device_id}/thresholds", headers=sara,
                            json={"parameter_key": "power", "condition_type": "upper",
                                  "upper_bound": 5.0, "duration_s": 0, "severity": "major",
                                  "description": "high power"})
    assert r.status_code == 200, r.text
    tid = r.json()["threshold_id"]
    import aiomqtt

    async with mqtt_stack(b) as (broker, _):
        async with aiomqtt.Client(broker.host, broker.port, username=device_id,
                                  password=secret) as client:
            await client.publish(f"d/{device_id}/telemetry",
                                 json.dumps({"values": {"power": 9.0}}), qos=1)
            await b.wait(lambda: tag in b.services.hub.latest)
            await asyncio.sleep(0.5)
    alarms = await b.client.get("/api/platform/my/alarms", headers=sara)
    assert alarms.status_code == 200
    found = [a for a in alarms.json() if a["device_id"] == device_id]
    assert found and found[0]["state"] == "ACTIVE"
    aid = found[0]["alarm_id"]
    r2 = await b.client.post(
        f"/api/platform/my/devices/{device_id}/alarms/{aid}/acknowledge", headers=sara)
    assert r2.status_code == 200 and r2.json()["state"] == "ACKNOWLEDGED"
    r3 = await b.client.post(
        f"/api/platform/my/devices/{device_id}/alarms/{aid}/resolve", headers=sara)
    assert r3.status_code == 200 and r3.json()["state"] == "RESOLVED"
    r4 = await b.client.delete(f"/api/platform/my/devices/{device_id}/thresholds/{tid}",
                               headers=sara)
    assert r4.status_code == 204


async def test_duplicate_alarm_suppressed(backend: Backend) -> None:
    b = backend
    _, sara, _, device_id, secret = await owned_device(b, transports=["mqtt"])
    await b.client.post(f"/api/platform/my/devices/{device_id}/thresholds", headers=sara,
                      json={"parameter_key": "power", "condition_type": "upper",
                            "upper_bound": 1.0, "severity": "warning"})
    import aiomqtt

    async with mqtt_stack(b) as (broker, _):
        async with aiomqtt.Client(broker.host, broker.port, username=device_id,
                                  password=secret) as client:
            for _ in range(3):
                await client.publish(f"d/{device_id}/telemetry",
                                     json.dumps({"values": {"power": 3.0}}), qos=1)
                await asyncio.sleep(0.1)
    alarms = await b.client.get(f"/api/platform/my/devices/{device_id}/alarms?active_only=true",
                                headers=sara)
    assert len(alarms.json()) == 1


async def test_report_interval_attribute_persists(backend: Backend) -> None:
    b = backend
    _, sara, _, device_id, secret = await owned_device(b, transports=["mqtt"])
    import aiomqtt
    key = f"{device_id}_reportInterval"
    assert map_attribute_keys(device_id, {key: 120}) == {"__report_interval__": 120}
    async with mqtt_stack(b) as (broker, _):
        async with aiomqtt.Client(broker.host, broker.port, username=device_id,
                                  password=secret) as client:
            await client.publish(f"v1/device/{device_id}/attributes", json.dumps({key: 120}),
                                 qos=1)
            await asyncio.sleep(0.4)
    cfg = await b.client.get(f"/api/platform/my/devices/{device_id}/telemetry/config",
                             headers=sara)
    assert cfg.status_code == 200 and cfg.json()["report_interval_s"] == 120


async def test_telemetry_history_api(backend: Backend) -> None:
    b = backend
    _, sara, _, device_id, secret = await owned_device(b, transports=["mqtt"])
    import aiomqtt

    async with mqtt_stack(b) as (broker, _):
        async with aiomqtt.Client(broker.host, broker.port, username=device_id,
                                  password=secret) as client:
            await client.publish(f"d/{device_id}/telemetry",
                                 json.dumps({"values": {"power": 1.1}}), qos=1)
            await b.wait(lambda: f"platform.devices.{device_id}.power" in b.services.hub.latest)
    await b.services.hub.flush()
    r = await b.client.get(
        f"/api/platform/my/devices/{device_id}/telemetry/history?parameter_key=power",
        headers=sara)
    assert r.status_code == 200
    assert len(r.json()["points"]) >= 1


async def test_cross_account_threshold_denied(backend: Backend) -> None:
    b = backend
    h, sara, omid, device_id, _ = await owned_device(b, transports=["mqtt"])
    r = await b.client.post(f"/api/platform/my/devices/{device_id}/thresholds", headers=omid,
                            json={"parameter_key": "power", "condition_type": "upper",
                                  "upper_bound": 1.0})
    assert r.status_code == 404
