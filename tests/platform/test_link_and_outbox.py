"""Internet cut and hub-first, without a broker: the hub keeps one copy of each message, and a
module remembers that the home hub comes before the server.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from simulators.esp_hub import EspHubSim
from simulators.native_device import NativeDeviceSim

ROOT = Path(__file__).resolve().parents[2]


class _Client:
    def __init__(self) -> None:
        self.sent: list[dict] = []

    async def publish(self, topic: str, payload: str, qos: int = 1, retain: bool = False) -> None:
        self.sent.append(json.loads(payload))


def test_outbox_sends_each_event_once_when_the_link_returns() -> None:
    hub = EspHubSim("hub_1", "secret")

    async def run() -> None:
        await hub.publish("alarm", {"code": "mains", "text": "power"})
        await hub.publish("alarm", {"code": "mains", "text": "power"})
        assert len(hub._outbox) == 1
        client = _Client()
        hub._client = client
        await hub._flush()
        assert hub._outbox == []
        assert len(client.sent) == 1 and client.sent[0]["eid"]
        await hub.publish("alarm", {"code": "mains", "text": "power"})
        assert client.sent[-1]["eid"] == client.sent[0]["eid"]

    asyncio.run(run())


def test_module_keeps_hub_then_server() -> None:
    device = NativeDeviceSim("d1", "secret", {"relay_1": False})
    device.receive({"type": "config", "local": {"enabled": False},
                    "link": {"order": ["hub", "server"], "hub_host": "192.168.1.20"}})
    assert device.link_order == ["hub", "server"]


def test_firmware_asks_the_hub_first_and_hides_the_setup_page() -> None:
    relay_local = (ROOT / "firmware" / "TiTiRelay8" / "local.cpp").read_text(encoding="utf-8")
    relay_cloud = (ROOT / "firmware" / "TiTiRelay8" / "cloud.cpp").read_text(encoding="utf-8")
    relay_portal = (ROOT / "firmware" / "TiTiRelay8" / "portal.cpp").read_text(encoding="utf-8")
    input_local = (ROOT / "firmware" / "TiTiInput8" / "local.cpp").read_text(encoding="utf-8")
    input_portal = (ROOT / "firmware" / "TiTiInput8" / "portal.cpp").read_text(encoding="utf-8")
    broker = (ROOT / "firmware" / "esp32-hub" / "broker.cpp").read_text(encoding="utf-8")
    assert "hub1st" in relay_local and "hub1st" in input_local
    assert "config_rev" in relay_cloud
    assert "/api/provision" in relay_portal and "/api/provision" in input_portal
    assert "cloudBox" in broker
