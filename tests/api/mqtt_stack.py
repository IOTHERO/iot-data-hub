"""Shared MQTT broker + ingest stack for platform integration tests."""

from __future__ import annotations

import asyncio
import contextlib

from backend.mqtt_ingest import MqttIngest
from hub.models import Broker
from simulators.mqtt_sim import EmbeddedBroker
from tests.api.conftest import Backend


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
