"""Store & forward: a first-in, first-out queue on disk that survives restarts.

Used while a destination is unreachable: samples waiting for the database (hub.runtime) and
messages waiting for a northbound MQTT broker (backend.northbound). One SQLite file per queue
(WAL journal, synchronous=NORMAL: a power cut loses at most the last transaction, never the
file). The size is bounded: past ``max_bytes`` the oldest items are dropped and counted,
because a remote site can be cut off for longer than any disk lasts.

SQLite is used from a worker thread (``asyncio.to_thread``), one operation at a time.
"""

from __future__ import annotations

import asyncio
import json
import logging
import sqlite3
import threading
import zlib
from dataclasses import dataclass, field
from pathlib import Path

log = logging.getLogger(__name__)


class DiskQueue:
    def __init__(self, path: Path, max_bytes: int) -> None:
        self.path = Path(path)
        self.max_bytes = max_bytes
        self.dropped = 0
        self._lock = threading.Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(self.path, check_same_thread=False, isolation_level=None)
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA synchronous=NORMAL")
        self._db.execute("CREATE TABLE IF NOT EXISTS queue (id INTEGER PRIMARY KEY "
                         "AUTOINCREMENT, item BLOB NOT NULL)")
        self._bytes = self._db.execute(
            "SELECT coalesce(sum(length(item)), 0) FROM queue").fetchone()[0]
        self._count = self._db.execute("SELECT count(*) FROM queue").fetchone()[0]
        if self._count:
            log.info("%s: %d item(s) waiting from before the restart", self.path.name,
                     self._count)

    # --- synchronous core (one thread at a time) ----------------------------------------------

    def _put(self, items: list[bytes]) -> int:
        with self._lock:
            self._db.execute("BEGIN")
            self._db.executemany("INSERT INTO queue (item) VALUES (?)", [(i,) for i in items])
            self._db.execute("COMMIT")
            self._count += len(items)
            self._bytes += sum(len(i) for i in items)
            dropped = 0
            while self._bytes > self.max_bytes and self._count:
                row = self._db.execute(
                    "SELECT id, length(item) FROM queue ORDER BY id LIMIT 1").fetchone()
                self._db.execute("DELETE FROM queue WHERE id = ?", (row[0],))
                self._count -= 1
                self._bytes -= row[1]
                dropped += 1
            self.dropped += dropped
            return dropped

    def _peek(self, n: int) -> list[tuple[int, bytes]]:
        with self._lock:
            return [(r[0], bytes(r[1])) for r in self._db.execute(
                "SELECT id, item FROM queue ORDER BY id LIMIT ?", (n,))]

    def _ack(self, last_id: int) -> None:
        with self._lock:
            row = self._db.execute(
                "SELECT count(*), coalesce(sum(length(item)), 0) FROM queue WHERE id <= ?",
                (last_id,)).fetchone()
            self._db.execute("DELETE FROM queue WHERE id <= ?", (last_id,))
            self._count -= row[0]
            self._bytes -= row[1]

    # --- async API ----------------------------------------------------------------------------

    @property
    def count(self) -> int:
        with self._lock:
            return self._count

    @property
    def size_bytes(self) -> int:
        with self._lock:
            return self._bytes

    async def put(self, items: list[bytes]) -> int:
        """Append; returns how many old items were dropped to stay within ``max_bytes``."""
        if not items:
            return 0
        dropped = await asyncio.to_thread(self._put, items)
        if dropped:
            log.warning("%s: full (%d MB), dropped the %d oldest item(s)", self.path.name,
                        self.max_bytes // 2**20, dropped)
        return dropped

    async def peek(self, n: int) -> list[tuple[int, bytes]]:
        """The ``n`` oldest items with their ids (still in the queue until ``ack``)."""
        if not self._count:
            return []
        return await asyncio.to_thread(self._peek, n)

    async def ack(self, last_id: int) -> None:
        """Remove every item up to ``last_id`` (they were delivered)."""
        await asyncio.to_thread(self._ack, last_id)

    def close(self) -> None:
        with self._lock:
            self._db.close()


# --- Hub link queue (simulator and the firmware contract) ------------------------------------
# DiskQueue above is the server-side sample/northbound buffer. Spool is the hub's own
# store-and-forward: a record stays until the server answers spool_ack for its eid.
# A full queue drops the lowest-priority record that is less important than the new one.
# When every stored record is at least as important, the new record is refused.

# Higher is kept when the queue is full.
RANK = {
    "telemetry": 0,
    "log": 1,
    "state": 2,
    "local_log": 3,
    "scene_log": 4,
    "ack": 5,
    "alarm": 6,
}
MAX_RECORDS = 24
MAX_TRIES = 8
# Seconds before the same record is offered again: 1, 2, 4, ... capped.
RETRY_CAP_S = 300.0


def rank_of(kind: str, payload: dict | None = None) -> int:
    """``up`` envelopes carry the module message kind in ``k``."""
    if kind == "up" and isinstance(payload, dict):
        return RANK.get(str(payload.get("k") or ""), 2)
    return RANK.get(kind, 1)


@dataclass
class SpoolRecord:
    eid: str
    kind: str
    body: dict
    retain: bool = False
    tries: int = 0
    sent: bool = False
    rank: int = 0


@dataclass
class Spool:
    limit: int = MAX_RECORDS
    records: list[SpoolRecord] = field(default_factory=list)
    dropped: int = 0
    refused: int = 0

    def put(self, kind: str, body: dict, *, retain: bool = False) -> str:
        """Store ``body`` (it must already contain ``eid``). Returns stored, duplicate,
        dropped_old or refused."""
        eid = str(body.get("eid") or "")
        if not eid:
            raise ValueError("a spooled record needs an eid")
        if any(r.eid == eid for r in self.records):
            return "duplicate"
        rank = rank_of(kind, body)
        if len(self.records) >= self.limit:
            victim = self._victim(rank)
            if victim is None:
                self.refused += 1
                return "refused"
            self.records.remove(victim)
            self.dropped += 1
            result = "dropped_old"
        else:
            result = "stored"
        self.records.append(SpoolRecord(eid, kind, body, retain, rank=rank))
        return result

    def _victim(self, new_rank: int) -> SpoolRecord | None:
        lower = [r for r in self.records if r.rank < new_rank]
        if not lower:
            return None
        lower.sort(key=lambda r: (r.rank, self.records.index(r)))
        return lower[0]

    def due(self, now_s: float) -> list[SpoolRecord]:
        """Records that may be sent now. ``now_s`` is seconds on a monotonic clock."""
        out = []
        for r in self.records:
            if r.tries >= MAX_TRIES:
                continue
            nxt = float(r.body.get("_next") or 0)
            if r.sent and now_s < nxt:
                continue
            out.append(r)
        return out

    def mark_sent(self, eid: str, now_s: float) -> None:
        for r in self.records:
            if r.eid == eid:
                r.sent = True
                r.tries += 1
                wait = min(RETRY_CAP_S, float(1 << max(r.tries - 1, 0)))
                r.body["_next"] = now_s + wait
                return

    def ack(self, eid: str) -> bool:
        before = len(self.records)
        self.records = [r for r in self.records if r.eid != eid]
        return len(self.records) < before

    def on_link(self) -> None:
        """A new server session: offer everything again, including records that hit the
        retry cap, but do not forget them."""
        for r in self.records:
            r.tries = 0
            r.sent = False
            r.body.pop("_next", None)

    def dump(self) -> str:
        rows = [{"eid": r.eid, "kind": r.kind, "body": r.body, "retain": r.retain,
                 "tries": r.tries, "sent": r.sent, "rank": r.rank} for r in self.records]
        return json.dumps({"dropped": self.dropped, "refused": self.refused, "rows": rows})

    def load(self, raw: str) -> None:
        data = json.loads(raw)
        self.dropped = int(data.get("dropped") or 0)
        self.refused = int(data.get("refused") or 0)
        self.records = []
        for row in data.get("rows") or []:
            if not isinstance(row, dict) or not row.get("eid"):
                continue
            self.records.append(SpoolRecord(
                str(row["eid"]), str(row.get("kind") or "log"), dict(row.get("body") or {}),
                bool(row.get("retain")), int(row.get("tries") or 0), bool(row.get("sent")),
                int(row.get("rank") or 0)))


# 8 KB matches the firmware journal (firmware/esp32-hub/broker.cpp SPOOL_BYTES).
SPOOL_BYTES = 8192


def record_bytes(kind: str, body: dict) -> int:
    """A lower bound on one stored envelope, used to judge the journal against a real hub."""
    return len(json.dumps({"eid": body.get("eid"), "k": kind, "p": body}, separators=(",", ":")))


class Journal:
    """Two NVS slots and a pointer written last.

    A power cut while the new slot is only partly written leaves the pointer on the previous
    slot. The pointer itself is one small key; the large slot is the part that can tear.
    """

    def __init__(self) -> None:
        self.slots = ["", ""]
        self.pointer = -1

    def commit(self, payload: str) -> None:
        slot = 0 if self.pointer != 0 else 1
        gen = self._gen(self.pointer) + 1
        digest = zlib.crc32(payload.encode()) & 0xFFFFFFFF
        self.slots[slot] = json.dumps(
            {"gen": gen, "crc": digest, "body": payload}, separators=(",", ":"))
        self.pointer = slot                                 # a crash before this keeps the old slot

    def tear_new_slot(self, payload: str) -> None:
        """Write a damaged slot and do not move the pointer (power lost mid-write)."""
        slot = 0 if self.pointer != 0 else 1
        self.slots[slot] = payload[: max(1, len(payload) // 2)]

    def read(self) -> str | None:
        order = [self.pointer] if self.pointer >= 0 else []
        order.append(1 - self.pointer if self.pointer >= 0 else 0)
        if self.pointer < 0:
            order = [0, 1]
        seen: list[int] = []
        for slot in order:
            if slot in seen or slot < 0:
                continue
            seen.append(slot)
            body = self._body(self.slots[slot])
            if body is not None:
                return body
        return None

    def _gen(self, slot: int) -> int:
        if slot < 0:
            return 0
        try:
            return int(json.loads(self.slots[slot]).get("gen") or 0)
        except (json.JSONDecodeError, AttributeError):
            return 0

    def _body(self, raw: str) -> str | None:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return None
        body = data.get("body")
        if not isinstance(body, str):
            return None
        digest = zlib.crc32(body.encode()) & 0xFFFFFFFF
        if digest != int(data.get("crc") or 0):
            return None
        return body
