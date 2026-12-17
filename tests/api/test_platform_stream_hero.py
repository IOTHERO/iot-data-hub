"""SSE /api/platform/my/stream forwards hero bus events (Phase 8.2)."""

from __future__ import annotations

import asyncio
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
                         tcp_ingest_host="127.0.0.1")


async def test_telemetry_alarm_on_bus_after_threshold(backend: Backend) -> None:
    b = backend
    _, sara, _, device_id, secret = await owned_device(b, transports=["mqtt"])
    await b.client.post(
        f"/api/platform/my/devices/{device_id}/thresholds",
        headers=sara,
        json={"parameter_key": "power", "condition_type": "upper", "upper_bound": 1.0,
              "severity": "major"},
    )
    queue = b.services.hub.bus.subscribe()
    import aiomqtt

    try:
        async with mqtt_stack(b) as (broker, _):
            async with aiomqtt.Client(broker.host, broker.port, username=device_id,
                                      password=secret) as client:
                await client.publish(
                    f"d/{device_id}/telemetry", json.dumps({"values": {"power": 5.0}}), qos=1)
                await b.wait(lambda: f"platform.devices.{device_id}.power" in b.services.hub.latest)
                await asyncio.sleep(0.6)
        event: dict = {}
        deadline = asyncio.get_running_loop().time() + 10
        while event.get("type") != "telemetry_alarm":
            remaining = deadline - asyncio.get_running_loop().time()
            assert remaining > 0
            event = await asyncio.wait_for(queue.get(), remaining)
        assert event["device_id"] == device_id
        assert event["action"] == "created"
    finally:
        b.services.hub.bus.unsubscribe(queue)
