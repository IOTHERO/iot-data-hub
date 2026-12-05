"""Command path shared by the server, the apps and the boards.

A module that has a hub is reached through the hub first. Scenes and schedules that name
more than one module exist only when those modules share one hub.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

from backend.hub_relay import (
    HUB_MAX_MODULES,
    firmware_via_hub,
    hub_uplink,
    modules_on_one_hub,
    sensor_event_allowed,
)
from backend.ingest import paths_in_order
from simulators.esp_hub import EspHubSim
from simulators.native_device import NativeDeviceSim


def test_hub_comes_before_the_devices_own_link() -> None:
    assert paths_in_order(hub="hub-1", tcp=True, mqtt=True, http=True) == [
        "hub", "tcp", "mqtt", "http"]
    assert paths_in_order(hub=None, tcp=True, mqtt=False, http=True) == ["tcp", "http"]
    assert paths_in_order(hub=None, tcp=False, mqtt=False, http=False) == []


def test_several_modules_need_one_hub() -> None:
    via = {"a": "h1", "b": "h1"}
    assert modules_on_one_hub(via, {}, {"a"}) is True
    assert modules_on_one_hub(via, {}, {"a", "b"}) is True
    assert modules_on_one_hub({"a": "h1", "b": "h2"}, {}, {"a", "b"}) is False
    assert modules_on_one_hub({}, {}, {"a", "b"}) is False
    assert modules_on_one_hub({}, {"a": "h1", "b": "h1"}, {"a", "b"}) is True


def test_one_hub_holds_the_firmware_module_cap() -> None:
    assert HUB_MAX_MODULES == 32


def test_firmware_offer_points_at_the_hub() -> None:
    offer = {"job_id": "j", "release_id": 3, "version": "1.2.0",
             "sha256": "ab" * 32, "size": 10, "url": "/ingest/v1/devices/m/firmware/3"}
    msg = firmware_via_hub(offer, "192.168.1.20:1883", hub_id="h1", module_id="m",
                           public_url="http://cloud.example")
    assert msg["type"] == "firmware" and msg["d"] == "m"
    assert msg["p"]["url"] == "http://192.168.1.20:8080/fw/3"
    fetch = "http://cloud.example/ingest/v1/devices/h1/firmware/3?module=m"
    assert msg["p"]["fetch"] == fetch


def test_hub_sim_offers_the_image_on_the_lan() -> None:
    hub = EspHubSim("h", "s")
    mod = NativeDeviceSim(device_id="m", secret="x")
    hub.add_module(mod, "m1")
    asyncio.run(hub.on_down({"type": "firmware", "d": "m", "p": {
        "job_id": "j", "version": "2", "sha256": "ab" * 32, "size": 4,
        "url": "http://192.168.1.20:8080/fw/3"}}))
    assert mod.pending_ota is not None
    assert mod.pending_ota["url"] == "http://192.168.1.20:8080/fw/3"


def test_sensor_events_follow_the_active_path() -> None:
    assert sensor_event_allowed("http", False) is True
    assert sensor_event_allowed("mqtt", False) is True
    assert sensor_event_allowed("tcp", False) is True
    assert sensor_event_allowed("mqtt", False, behind_hub=True) is False
    assert sensor_event_allowed("hub", False) is True
    assert sensor_event_allowed("hub", False, behind_hub=True) is True
    assert sensor_event_allowed(None, True) is True
    assert sensor_event_allowed(None, False) is False


def test_gsm_is_only_the_backup_link() -> None:
    assert hub_uplink(True, False, True, True) == "lan"
    assert hub_uplink(False, True, True, True) == "wifi"
    assert hub_uplink(False, False, True, True) == "gsm"
    assert hub_uplink(False, False, False, True) == "down"
    assert hub_uplink(False, False, True, False) == "down"


def test_output_board_does_not_take_the_hub_clock_pins() -> None:
    root = Path(__file__).resolve().parents[2]
    relay = (root / "firmware" / "TiTiRelay8" / "config.h").read_text(encoding="utf-8")
    rtc = (root / "firmware" / "TiTiRelay8" / "rtc.cpp").read_text(encoding="utf-8")
    hub = (root / "firmware" / "esp32-hub" / "config.h").read_text(encoding="utf-8")
    clock = (root / "firmware" / "esp32-hub" / "clock.cpp").read_text(encoding="utf-8")
    assert "HAS_RTC" in relay and "HAS_RTC" in rtc
    assert "PIN_I2C_SDA" not in relay and "PIN_RTC_SQW" not in relay
    assert "#define PIN_I2C_SDA   21" in hub
    assert "#define PIN_I2C_SCL   22" in hub
    assert "#define PIN_RTC_SQW   34" in hub
    assert "pinMode(PIN_RTC_SQW, INPUT)" in clock
