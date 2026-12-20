"""Reference model of esp32-hub command queue (broker.cpp cmdBox / cmdDone / inflight).

Used for regression tests; keep behaviour aligned with firmware when changing broker.cpp.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


@dataclass
class CmdHold:
    module_id: str
    payload: dict[str, Any]
    cid: str
    inflight: bool = False


@dataclass
class Module:
    device_id: str
    online: bool = True


class FirmwareCmdQueue:
    """Minimal cmdBox + cmdOnce semantics."""

    def __init__(self) -> None:
        self.cmd_box: list[CmdHold] = []
        self.cmd_once: list[str] = []
        self.modules: dict[str, Module] = {}
        self.sent: list[tuple[str, dict[str, Any]]] = []

    def load(self, cmds_blob: str, done_blob: str = "") -> None:
        self.cmd_box.clear()
        for row in json.loads(cmds_blob or "[]"):
            self.cmd_box.append(
                CmdHold(
                    row["m"],
                    json.loads(row["p"]) if isinstance(row["p"], str) else row["p"],
                    row.get("c", ""),
                    bool(row.get("f")),
                )
            )
        self.cmd_once.clear()
        if done_blob:
            self.cmd_once.extend(json.loads(done_blob))

    def save(self) -> tuple[str, str]:
        cmds = [
            {"m": q.module_id, "p": q.payload, "c": q.cid, **({"f": True} if q.inflight else {})}
            for q in self.cmd_box
        ]
        return json.dumps(cmds), json.dumps(self.cmd_once)

    def already_delivered(self, cid: str) -> bool:
        return bool(cid) and cid in self.cmd_once

    def remember(self, cid: str) -> None:
        if not cid or cid in self.cmd_once:
            return
        if len(self.cmd_once) >= 64:
            self.cmd_once.pop(0)
        self.cmd_once.append(cid)

    def hold(self, module_id: str, payload: dict[str, Any], cid: str) -> None:
        if self.already_delivered(cid):
            return
        if cid and any(q.cid == cid for q in self.cmd_box):
            return
        if len(self.cmd_box) >= 64:
            self.cmd_box.pop(0)
        self.cmd_box.append(CmdHold(module_id, payload, cid))

    def try_send(self, module_id: str, payload: dict[str, Any], cid: str) -> int:
        """1 sent/in-flight, 0 offline, -1 dropped."""
        if self.already_delivered(cid):
            return 1
        if any(q.cid == cid and q.inflight for q in self.cmd_box):
            return 1
        mod = self.modules.get(module_id)
        if mod is None or not mod.online:
            return 0
        self.sent.append((module_id, payload))
        return 1

    def flush_module(self, module_id: str) -> None:
        i = 0
        while i < len(self.cmd_box):
            q = self.cmd_box[i]
            if q.module_id != module_id:
                i += 1
                continue
            if q.inflight:
                i += 1
                continue
            r = self.try_send(module_id, q.payload, q.cid)
            if r == 0:
                break
            if r < 0:
                del self.cmd_box[i]
                continue
            q.inflight = True
            i += 1

    def on_ack(self, module_id: str, cid: str, status: str) -> None:
        if status not in ("done", "failed"):
            return
        self.remember(cid)
        self.cmd_box = [q for q in self.cmd_box if not (q.cid == cid and q.module_id == module_id)]

    def inflight_for(self, module_id: str) -> list[CmdHold]:
        return [q for q in self.cmd_box if q.module_id == module_id and q.inflight]

    def restart(self) -> None:
        """Simulate hub reboot: RAM cmd_once cleared, NVS blobs restored via save/load."""
        cmds, done = self.save()
        self.cmd_once.clear()
        self.sent.clear()
        self.load(cmds, done)
