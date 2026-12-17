"""Unified alarm read API."""

from __future__ import annotations

import json

import pytest

from backend.settings import Settings
from tests.api.conftest import Backend, make_settings
from tests.api.test_ingest_api import owned_device
from tests.api.test_phase6_mqtt import mqtt_stack

pytestmark = [pytest.mark.integration, pytest.mark.postgres]


@pytest.fixture
def settings() -> Settings:
    return make_settings(signup_enabled=True, public_url="https://hub.test",
                         tcp_ingest_port=0, tcp_ingest_insecure=True,
                         tcp_ingest_host="127.0.0.1", broker_hook_token="h" * 32)


async def test_unified_lists_telemetry_alarm(backend: Backend) -> None:
    b = backend
    _, sara, _, device_id, secret = await owned_device(b, transports=["mqtt"])
    await b.client.post(f"/api/platform/my/devices/{device_id}/thresholds", headers=sara,
                        json={"parameter_key": "power", "condition_type": "upper",
                              "upper_bound": 1.0, "severity": "major"})
    import aiomqtt

    async with mqtt_stack(b) as (broker, _):
        async with aiomqtt.Client(broker.host, broker.port, username=device_id,
                                  password=secret) as client:
            await client.publish(f"d/{device_id}/telemetry",
                                 json.dumps({"values": {"power": 5.0}}), qos=1)
            await b.wait(lambda: f"platform.devices.{device_id}.power" in b.services.hub.latest)
    r = await b.client.get("/api/alarms/unified?source=telemetry", headers=sara)
    assert r.status_code == 200
    body = r.json()
    hits = [a for a in body["alarms"] if a["device_id"] == device_id]
    assert hits and hits[0]["source"] == "telemetry"
    assert hits[0]["composite_id"] == f"telemetry:{hits[0]['source_alarm_id']}"
