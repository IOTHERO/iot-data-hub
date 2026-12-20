"""ESP32 hub simulator: cmdBox inflight + cmdDone aligned with firmware/esp32-hub/broker.cpp."""

from __future__ import annotations

import pytest

from simulators.esp_hub import EspHubSim
from simulators.native_device import NativeDeviceSim


def _cmd(cid: str) -> dict[str, object]:
    return {"command_id": cid, "tag": "relay_1", "value": True}


async def _down_cmd(h: EspHubSim, mid: str, cid: str) -> None:
    await h.on_down({"type": "cmd", "d": mid, "p": _cmd(cid)})


@pytest.fixture
def hub_module() -> tuple[EspHubSim, NativeDeviceSim, str]:
    h = EspHubSim("h1", "secret")
    mod = NativeDeviceSim(device_id="d_mod_aaaaaaaaaaaaaaaa", secret="x", values={"relay_1": False})
    h.add_module(mod, "m1")
    return h, mod, "d_mod_aaaaaaaaaaaaaaaa"


async def test_inflight_persists_across_nvs_reload(
    hub_module: tuple[EspHubSim, NativeDeviceSim, str],
) -> None:
    h, mod, mid = hub_module
    payload = {"command_id": "c1", "tag": "relay_1", "value": True}
    h.cmd_queue.hold(mid, payload, "c1")
    h.cmd_queue.cmd_box[0].inflight = True
    h._cmd_nvs_save()
    h.cmd_nvs_load()
    await h._cmd_flush(mid)
    assert not mod.executed
    assert h.cmd_queue.try_send(mid, payload, "c1") == 1
    assert h.cmd_queue.sent == []


async def test_terminal_ack_clears_inflight_queue(
    hub_module: tuple[EspHubSim, NativeDeviceSim, str],
) -> None:
    h, mod, mid = hub_module
    await _down_cmd(h, mid, "c2")
    assert mod.executed
    assert h.cmd_queue.already_delivered("c2")
    assert not h.cmd_queue.cmd_box


async def test_offline_module_keeps_queue(
    hub_module: tuple[EspHubSim, NativeDeviceSim, str],
) -> None:
    h, mod, mid = hub_module
    h.online[mid] = False
    h._cmd_sync_module(mid)
    await _down_cmd(h, mid, "c3")
    assert len(h.cmd_queue.cmd_box) == 1
    assert not h.cmd_queue.cmd_box[0].inflight
    assert not mod.executed
    h.online[mid] = True
    h._cmd_sync_module(mid)
    await h._cmd_flush(mid)
    assert mod.executed
    assert h.cmd_queue.already_delivered("c3")


async def test_duplicate_server_cmd_id_is_ignored(
    hub_module: tuple[EspHubSim, NativeDeviceSim, str],
) -> None:
    h, mod, mid = hub_module
    p = {"command_id": "c4", "tag": "relay_1", "value": True}
    await h.on_down({"type": "cmd", "d": mid, "p": p})
    n = len(mod.executed)
    await h.on_down({"type": "cmd", "d": mid, "p": p})
    assert len(mod.executed) == n


async def test_cmd_done_survives_restart(
    hub_module: tuple[EspHubSim, NativeDeviceSim, str],
) -> None:
    h, mod, mid = hub_module
    h.cmd_queue.remember("done1")
    h._cmd_nvs_save()
    h.cmd_nvs_load()
    await _down_cmd(h, mid, "done1")
    assert not mod.executed


async def test_duplicate_terminal_ack_is_idempotent(
    hub_module: tuple[EspHubSim, NativeDeviceSim, str],
) -> None:
    h, _, mid = hub_module
    ack = {"command_id": "c5", "status": "done"}
    await h.module_message(mid, "ack", ack)
    await h.module_message(mid, "ack", ack)
    assert h.cmd_queue.cmd_once.count("c5") == 1
