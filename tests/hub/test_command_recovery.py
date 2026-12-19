"""Hub command queue recovery (esp32-hub broker.cpp) — reference model tests."""

from __future__ import annotations

from hub.firmware_cmd_queue import FirmwareCmdQueue, Module


def _cid(n: int) -> str:
    return f"c{n:08d}-0000-4000-8000-000000000000"


def test_sent_command_survives_hub_restart_before_ack() -> None:
    q = FirmwareCmdQueue()
    q.modules["m1"] = Module("m1")
    payload = {"command_id": _cid(1), "tag": "relay_1", "value": True}
    q.hold("m1", payload, _cid(1))
    q.flush_module("m1")
    assert len(q.sent) == 1
    assert any(h.inflight for h in q.cmd_box)
    cmds, done = q.save()
    q.restart()
    assert len(q.cmd_box) == 1 and q.cmd_box[0].inflight
    assert q.sent == []                          # not re-published until module back + policy
    assert not q.already_delivered(_cid(1))


def test_ack_removes_inflight_and_blocks_duplicate() -> None:
    q = FirmwareCmdQueue()
    q.modules["m1"] = Module("m1")
    cid = _cid(2)
    payload = {"command_id": cid, "tag": "relay_1", "value": True}
    q.hold("m1", payload, cid)
    q.flush_module("m1")
    q.on_ack("m1", cid, "done")
    assert q.cmd_box == []
    assert q.already_delivered(cid)
    q.hold("m1", payload, cid)
    q.flush_module("m1")
    assert len(q.sent) == 1


def test_offline_module_keeps_queue_without_inflight() -> None:
    q = FirmwareCmdQueue()
    mod = Module("m1", online=False)
    q.modules["m1"] = mod
    cid = _cid(3)
    q.hold("m1", {"command_id": cid, "tag": "relay_1", "value": False}, cid)
    q.flush_module("m1")
    assert q.sent == []
    assert q.cmd_box and not q.cmd_box[0].inflight
    mod.online = True
    q.flush_module("m1")
    assert len(q.sent) == 1 and q.cmd_box[0].inflight


def test_cmd_done_restored_after_restart() -> None:
    q = FirmwareCmdQueue()
    q.modules["m1"] = Module("m1")
    cid = _cid(4)
    q.remember(cid)
    _, done = q.save()
    q.restart()
    q.load("[]", done)
    assert q.already_delivered(cid)
