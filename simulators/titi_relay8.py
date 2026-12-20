"""Reference model of the TiTi Relay-8 / DEVICE 8DO output module (firmware/titi-relay8).

The firmware (ESP32, Arduino) cannot run in CI, so this module mirrors the behaviour the hub
depends on, written from the firmware sources (``relays.cpp``, ``modbus.cpp``, ``cloud.cpp``):

* the relay engine: one command queue, interlock pairs (partner released first, a mask that
  closes both partners leaves both off), per-relay minimum interval, coil stagger, pulses, ON
  counters, and the result of every command that carries an id (done / failed + reason);
* the Modbus RTU slave: the register map of the module README ("Modbus RTU map"), the per-table
  start addresses, "tolerate block reads", the 32-bit word order switch, broadcast, FC8 echo,
  CRC errors, and the exception codes the firmware returns;
* the platform (native) command path: ``received`` at once, then ``done`` / ``failed``, a
  redelivered ``command_id`` answered but not executed again, ``expires_at``, ``identify``.

``Relay8RtuServer`` serves one or more modules as Modbus RTU frames over a TCP socket (what an
RS-485 line looks like through a transparent serial server), so the hub's own ``modbus_rtu``
driver reaches it with ``socket://127.0.0.1:<port>``:

    python -m simulators.titi_relay8 --port 1502 --unit 1 --unit 2

What the model leaves out: Wi-Fi/LAN, MQTT transport, the portal, offline rules, OTA and the
power-on restore (see firmware/docs/hardware/relay8/firmware.md).
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import logging
import struct
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

log = logging.getLogger(__name__)

RELAY_COUNT = 8
FW_VERSION = "1.1.0"
FW_VER_HEX = 0x0110                        # input register 3: major << 8 | minor

# Table sizes and the holding layout (config.h, section 10)
COIL, DISCRETE, INPUT, HOLDING = 0, 1, 2, 3
TABLE_LEN = (RELAY_COUNT, 8, 26, 28)
RELAY_REGS_START = 20                      # holding 20..27: one register per relay (0/1)
PULSE_REGS_START = 2                       # holding 2..9: pulse relay 1..8, value x 0.1 s

EX_FUNCTION, EX_ADDRESS, EX_VALUE, EX_SLAVE = 1, 2, 3, 4

QUEUE_LEN = 24                             # RELAY_QUEUE_LEN
CMDS_PER_LOOP = 16                         # RELAY_CMDS_PER_LOOP
SEEN_IDS = 24                              # MQTT_SEEN_IDS
IDENTIFY_MS = 10_000

OP_SET, OP_MASK, OP_ALL_OFF = 0, 1, 2
SOURCES = ("boot", "web", "mqtt", "modbus", "link-loss", "system", "local", "rule")


def crc16(data: bytes) -> int:
    """Modbus RTU CRC-16 (poly 0xA001, init 0xFFFF); on the wire low byte first."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc


def with_crc(body: bytes) -> bytes:
    return body + crc16(body).to_bytes(2, "little")


@dataclass
class Relay8Settings:
    """The part of the firmware's ``Settings`` the model uses (defaults as in settings.cpp)."""

    address: int = 1                                       # mbAddr, 1..247
    base: tuple[int, int, int, int] = (0, 0, 0, 0)         # mbBase: coil, discrete, input, holding
    lenient: bool = False                                  # mbLenient
    word_swap: bool = False                                # mbWordSwap: low word first
    interlock: dict[int, int] = field(default_factory=dict)  # relay -> partner, 1-based, both ways
    min_interval_ms: int = 100                             # DEFAULT_MIN_INTERVAL_MS
    stagger_ms: int = 30                                   # DEFAULT_STAGGER_MS
    fitted: int = 0xFF                                     # ENABLE_RELAY8_GPIO12 0 -> 0x7F

    def __post_init__(self) -> None:
        for r, p in self.interlock.items():                # settings::validate
            if not (1 <= r <= RELAY_COUNT and 1 <= p <= RELAY_COUNT) or r == p \
                    or self.interlock.get(p) != r:
                raise ValueError("relays.interlock: pairs must be two different relays, both ways")
        if not 1 <= self.address <= 247:
            raise ValueError("mb.addr: 1..247")
        for t, b in enumerate(self.base):
            if b + TABLE_LEN[t] > 65536:
                raise ValueError("mb.base")


@dataclass
class _Cmd:
    op: int
    relay: int = 0                       # 0-based
    value: bool = False
    mask: int = 0
    src: int = 0
    force: bool = False
    pulse_ms: int = 0
    id: str = ""


Result = tuple[str, bool, int, bool, str | None]           # id, ok, relay (0-based), value, error


class Relay8:
    """One module: relay engine + Modbus RTU slave + native command handling.

    Time comes from ``clock`` (milliseconds, monotonic); tests pass a fake one and call
    ``loop()`` like the firmware's main loop does every 2 ms.
    """

    def __init__(self, settings: Relay8Settings | None = None,
                 clock: Callable[[], float] | None = None, device_id: str = "") -> None:
        self.settings = settings or Relay8Settings()
        self._clock = clock or (lambda: time.monotonic() * 1000.0)
        self.device_id = device_id
        self.config_switch = False
        self.boots = 1
        self.safe_mode = False
        self._start = self._clock()
        # relay engine
        self.cur = 0
        self.want = 0
        self._forced = 0
        self._queue: deque[_Cmd] = deque()
        self._last_change = [float("-inf")] * RELAY_COUNT
        self._pulse_until: list[float | None] = [None] * RELAY_COUNT
        self._last_on_at = float("-inf")
        self._pending: list[str] = [""] * RELAY_COUNT
        self.cycles = [0] * RELAY_COUNT
        self.results: list[Result] = []
        self.history: list[tuple[str, int, bool]] = []          # (source, relay, on) as driven
        self.identify_until: float | None = None
        # modbus
        self.good_frames = 0
        self.crc_errors = 0
        self.last_frame_ms: float | None = None
        # native
        self._seen: dict[str, tuple[int, int, bool]] = {}       # id -> (status, relay, value)
        self._seen_order: deque[str] = deque()

    # ----------------------------------------------------------------- relay engine (relays.cpp)

    def now(self) -> float:
        return self._clock()

    def fitted(self, r: int) -> bool:
        return 0 <= r < RELAY_COUNT and bool(self.settings.fitted >> r & 1)

    def pulsing(self) -> int:
        return sum(1 << r for r in range(RELAY_COUNT) if self._pulse_until[r] is not None)

    def post(self, cmd: _Cmd) -> bool:
        if len(self._queue) >= QUEUE_LEN:
            log.warning("relay8: command queue full, %s command dropped", SOURCES[cmd.src])
            return False
        self._queue.append(cmd)
        return True

    def set(self, relay: int, on: bool, src: int = 3, pulse_ms: int = 0, cmd_id: str = "") -> bool:
        return self.post(_Cmd(OP_SET, relay=relay, value=on, src=src, pulse_ms=pulse_ms, id=cmd_id))

    def set_mask(self, mask: int, src: int = 3) -> bool:
        return self.post(_Cmd(OP_MASK, mask=mask & 0xFF, src=src))

    def all_off(self, src: int = 3, force: bool = False) -> bool:
        return self.post(_Cmd(OP_ALL_OFF, src=src, force=force))

    def _report(self, cmd_id: str, ok: bool, r: int, value: bool, err: str | None) -> None:
        if cmd_id:
            self.results.append((cmd_id, ok, r, value, err))
            self._remember(cmd_id, 1 if ok else 2, r, value)

    def refusal(self, relay: int, on: bool) -> int:
        """Modbus exception 04, or 0 when a single-relay write may be queued."""
        if not self.fitted(relay):
            return EX_SLAVE
        if on and self._interlocked(relay, self.want & ~(1 << relay)):
            return EX_SLAVE
        return 0

    def _interlocked(self, r: int, target: int) -> bool:
        p = self.settings.interlock.get(r + 1)
        if not p:
            return False
        bit = 1 << (p - 1)
        return bool(self.cur & bit or target & bit)

    def _supersede(self, r: int) -> None:
        if self._pending[r]:
            self._report(self._pending[r], False, r, bool(self.cur >> r & 1), "superseded")
            self._pending[r] = ""

    def _handle(self, c: _Cmd) -> None:
        if c.op == OP_SET:
            r = c.relay
            if not self.fitted(r):
                self._report(c.id, False, r, False, "not_fitted")
                return
            if c.value and self._interlocked(r, self.want & ~(1 << r)):
                self._report(c.id, False, r, bool(self.cur >> r & 1), "interlock")
                return
            self._supersede(r)
            self.want = self.want | 1 << r if c.value else self.want & ~(1 << r)
            if c.force:
                self._forced |= 1 << r
            self._pulse_until[r] = self.now() + c.pulse_ms if c.value and c.pulse_ms else None
            if c.id:
                self._pending[r] = c.id
        elif c.op == OP_MASK:
            m = c.mask & self.settings.fitted
            for r in range(RELAY_COUNT):
                p = self.settings.interlock.get(r + 1)
                if m >> r & 1 and p and m >> (p - 1) & 1:
                    m &= ~(1 << r | 1 << (p - 1))           # both partners asked ON: both stay off
            for r in range(RELAY_COUNT):
                if (self.want >> r & 1) != (m >> r & 1):
                    self._supersede(r)
                self._pulse_until[r] = None
            self.want = m
            if c.force:
                self._forced = 0xFF
        else:                                               # OP_ALL_OFF
            for r in range(RELAY_COUNT):
                self._supersede(r)
                self._pulse_until[r] = None
            self.want = 0
            if c.force:
                self._forced = 0xFF

    def _drive(self, r: int, on: bool, src: str) -> None:
        now = self.now()
        if on:
            self.cur |= 1 << r
            self.cycles[r] += 1
            self._last_on_at = now
        else:
            self.cur &= ~(1 << r)
        self._last_change[r] = now
        self.history.append((src, r, on))

    def _apply(self) -> None:
        now = self.now()
        s = self.settings
        for r in range(RELAY_COUNT):                         # OFF first: frees a partner
            bit = 1 << r
            if not self.cur & bit or self.want & bit or not self.fitted(r):
                continue
            if not self._forced & bit and now - self._last_change[r] < s.min_interval_ms:
                continue
            self._drive(r, False, "apply")
            self._forced &= ~bit
        for r in range(RELAY_COUNT):                         # then ON, one coil per stagger
            bit = 1 << r
            if self.cur & bit or not self.want & bit or not self.fitted(r):
                continue
            if not self._forced & bit and now - self._last_change[r] < s.min_interval_ms:
                continue
            if now - self._last_on_at < s.stagger_ms:
                break
            p = s.interlock.get(r + 1)
            if p and self.cur >> (p - 1) & 1:
                continue                                     # partner still releasing
            self._drive(r, True, "apply")
            self._forced &= ~bit
        for r in range(RELAY_COUNT):
            if self._pending[r] and (self.cur >> r & 1) == (self.want >> r & 1):
                self._report(self._pending[r], True, r, bool(self.want >> r & 1), None)
                self._pending[r] = ""

    def loop(self) -> None:
        """One pass of the firmware's main loop (relays::loop)."""
        for _ in range(CMDS_PER_LOOP):
            if not self._queue:
                break
            self._handle(self._queue.popleft())
        now = self.now()
        for r in range(RELAY_COUNT):
            until = self._pulse_until[r]
            if until is not None and self.cur >> r & 1 and now >= until:
                self._pulse_until[r] = None
                self.want &= ~(1 << r)
        self._apply()

    def settle(self, steps: int = 50) -> None:
        """Run the loop until nothing changes (for a fake clock that does not move)."""
        for _ in range(steps):
            before = (self.cur, self.want, len(self._queue))
            self.loop()
            if (self.cur, self.want, len(self._queue)) == before and not self._queue:
                return

    def identify(self) -> None:
        self.identify_until = self.now() + IDENTIFY_MS

    def uptime_s(self) -> int:
        return int((self.now() - self._start) // 1000)

    # ------------------------------------------------------------------ Modbus slave (modbus.cpp)

    def _fit(self, table: int, a: int, q: int) -> int:
        lo = self.settings.base[table]
        hi = lo + TABLE_LEN[table]
        if a >= lo and a + q <= hi:
            return 2                                         # FIT_FULL
        if a + q <= lo or a >= hi:
            return 0                                         # FIT_NONE
        return 1 if self.settings.lenient else 0             # FIT_PARTIAL

    def _idx(self, table: int, wire: int) -> int:
        lo = self.settings.base[table]
        return wire - lo if lo <= wire < lo + TABLE_LEN[table] else -1

    def _word32(self, v: int, first: bool) -> int:
        high = first != self.settings.word_swap
        return (v >> 16) & 0xFFFF if high else v & 0xFFFF

    def _inputs_raw(self) -> int:
        return 0x80 if self.config_switch else 0

    def _read_bit(self, table: int, idx: int) -> bool:
        if table == COIL:
            return bool(self.cur >> idx & 1)
        return bool(self._inputs_raw() >> idx & 1)

    def _holding(self, idx: int) -> int:
        if idx == 0:
            return self.cur
        if RELAY_REGS_START <= idx < RELAY_REGS_START + RELAY_COUNT:
            return self.cur >> (idx - RELAY_REGS_START) & 1
        return 0

    def _input(self, idx: int) -> int:
        up = self.uptime_s()
        fixed = {0: self.cur, 1: self._inputs_raw(), 2: self.settings.address, 3: FW_VER_HEX,
                 4: self._word32(up, True), 5: self._word32(up, False),
                 6: self.good_frames & 0xFFFF, 7: self.crc_errors & 0xFFFF,
                 8: self.boots & 0xFFFF, 9: int(self.safe_mode)}
        if idx in fixed:
            return fixed[idx]
        if 10 <= idx < 26:
            return self._word32(self.cycles[(idx - 10) // 2], (idx - 10) % 2 == 0)
        return 0

    def _write_holding(self, idx: int, v: int, *, commit: bool = True) -> int:
        if idx == 0:
            if v > 0xFF:
                return EX_VALUE
            if commit:
                self.set_mask(v)
        elif idx == 1:
            if v == 1:
                if commit:
                    self.all_off()
            elif v == 2:
                if commit:
                    self.identify()
            elif v != 0:
                return EX_VALUE
        elif PULSE_REGS_START <= idx < PULSE_REGS_START + RELAY_COUNT:
            r = idx - PULSE_REGS_START
            if ex := self.refusal(r, bool(v)):
                return ex
            if commit and not self.set(r, bool(v), pulse_ms=v * 100 if v else 0):
                return EX_SLAVE
        elif RELAY_REGS_START <= idx < RELAY_REGS_START + RELAY_COUNT:
            if v > 1:
                return EX_VALUE
            r = idx - RELAY_REGS_START
            if ex := self.refusal(r, v == 1):
                return ex
            if commit and not self.set(r, v == 1):
                return EX_SLAVE
        else:
            return EX_ADDRESS                                # 10..19 reserved
        return 0

    def modbus(self, frame: bytes) -> bytes | None:
        """One complete RTU request (address + PDU + CRC) -> the reply frame, or None (no reply:
        another slave's frame, a CRC error, a broadcast, or an invalid own address)."""
        if len(frame) < 4 or frame[0] not in (0, self.settings.address):
            return None
        if crc16(frame[:-2]) != int.from_bytes(frame[-2:], "little"):
            self.crc_errors += 1
            return None
        self.good_frames += 1
        self.last_frame_ms = self.now()
        out = self._pdu(frame[:-2], broadcast=frame[0] == 0)
        return None if out is None else with_crc(bytes([self.settings.address]) + out)

    def _exc(self, fn: int, code: int, broadcast: bool) -> bytes | None:
        return None if broadcast else bytes([fn | 0x80, code])

    def _pdu(self, f: bytes, broadcast: bool) -> bytes | None:  # noqa: C901 - mirrors handle()
        fn = f[1]
        if fn in (1, 2):
            t = COIL if fn == 1 else DISCRETE
            a, q = struct.unpack(">HH", f[2:6])
            if broadcast:
                return None
            if not 1 <= q <= 2000:
                return self._exc(fn, EX_VALUE, False)
            if self._fit(t, a, q) == 0:
                return self._exc(fn, EX_ADDRESS, False)
            packed = bytearray((q + 7) // 8)
            for i in range(q):
                idx = self._idx(t, a + i)
                if idx >= 0 and self._read_bit(t, idx):
                    packed[i // 8] |= 1 << (i % 8)
            return bytes([fn, len(packed)]) + bytes(packed)
        if fn in (3, 4):
            t = HOLDING if fn == 3 else INPUT
            a, q = struct.unpack(">HH", f[2:6])
            if broadcast:
                return None
            if not 1 <= q <= 125:
                return self._exc(fn, EX_VALUE, False)
            if self._fit(t, a, q) == 0:
                return self._exc(fn, EX_ADDRESS, False)
            regs = []
            for i in range(q):
                idx = self._idx(t, a + i)
                regs.append(0 if idx < 0 else self._holding(idx) if fn == 3 else self._input(idx))
            return bytes([fn, q * 2]) + struct.pack(f">{q}H", *regs)
        if fn == 5:
            a, v = struct.unpack(">HH", f[2:6])
            if v not in (0xFF00, 0x0000):
                return self._exc(fn, EX_VALUE, broadcast)
            idx = self._idx(COIL, a)
            if idx < 0:
                return self._exc(fn, EX_ADDRESS, broadcast)
            if ex := self.refusal(idx, v == 0xFF00):
                return self._exc(fn, ex, broadcast)
            if not self.set(idx, v == 0xFF00):
                return self._exc(fn, EX_SLAVE, broadcast)
            return None if broadcast else f[1:6]
        if fn == 6:
            a, v = struct.unpack(">HH", f[2:6])
            idx = self._idx(HOLDING, a)
            if idx < 0:
                return self._exc(fn, EX_ADDRESS, broadcast)
            ex = self._write_holding(idx, v)
            if ex:
                return self._exc(fn, ex, broadcast)
            return None if broadcast else f[1:6]
        if fn == 15:
            a, q, bc = struct.unpack(">HHB", f[2:7])
            if not 1 <= q <= 1968 or bc != (q + 7) // 8:
                return self._exc(fn, EX_VALUE, broadcast)
            if self._fit(COIL, a, q) == 0:
                return self._exc(fn, EX_ADDRESS, broadcast)
            data = f[7:7 + bc]
            if a == self.settings.base[COIL] and q == RELAY_COUNT:
                self.set_mask(data[0])                       # all eight at once, interlocks kept
            else:
                for i in range(q):
                    idx = self._idx(COIL, a + i)
                    if idx >= 0:
                        self.set(idx, bool(data[i // 8] >> (i % 8) & 1))
            return None if broadcast else f[1:6]
        if fn == 16:
            a, q, bc = struct.unpack(">HHB", f[2:7])
            if not 1 <= q <= 123 or bc != q * 2:
                return self._exc(fn, EX_VALUE, broadcast)
            if self._fit(HOLDING, a, q) == 0:
                return self._exc(fn, EX_ADDRESS, broadcast)
            values = struct.unpack(f">{q}H", f[7:7 + bc])
            accepted: list[tuple[int, int]] = []
            for i, v in enumerate(values):
                idx = self._idx(HOLDING, a + i)
                if idx < 0:
                    if self.settings.lenient:
                        continue
                    return self._exc(fn, EX_ADDRESS, broadcast)
                ex = self._write_holding(idx, v, commit=False)
                if ex == EX_ADDRESS and self.settings.lenient:
                    continue
                if ex:
                    return self._exc(fn, ex, broadcast)      # nothing in the block is written
                accepted.append((idx, v))
            for idx, v in accepted:
                self._write_holding(idx, v)
            return None if broadcast else f[1:6]
        if fn == 8:
            if broadcast:
                return None
            if struct.unpack(">H", f[2:4])[0] != 0:
                return self._exc(fn, EX_FUNCTION, False)
            return f[1:]
        return self._exc(fn, EX_FUNCTION, broadcast)

    # ------------------------------------------------------- platform commands (cloud.cpp)

    def _remember(self, cmd_id: str, status: int, relay: int, value: bool) -> None:
        if cmd_id not in self._seen:
            self._seen_order.append(cmd_id)
            if len(self._seen_order) > SEEN_IDS:
                self._seen.pop(self._seen_order.popleft(), None)
        self._seen[cmd_id] = (status, relay, value)

    def telemetry(self) -> dict[str, Any]:
        values: dict[str, Any] = {f"relay_{r + 1}": bool(self.cur >> r & 1)
                                  for r in range(RELAY_COUNT) if self.fitted(r)}
        values["uptime_s"] = self.uptime_s()
        return {"values": values}

    def command(self, msg: dict[str, Any], now_utc: datetime | None = None) -> list[dict[str, Any]]:
        """A ``d/<id>/cmd`` message -> the acks sent at once. ``done`` / ``failed`` follow from
        ``loop()`` through ``take_acks()``."""
        if isinstance(msg.get("type"), str):                 # rules / config on cmd: ignored
            return []
        cmd_id = msg.get("command_id") or ""
        if cmd_id and cmd_id in self._seen:                 # redelivered (QoS 1): answer again
            status, relay, value = self._seen[cmd_id]
            ack: dict[str, Any] = {"command_id": cmd_id,
                                   "status": ("received", "done", "failed")[status]}
            if status == 1 and relay >= 0:
                ack["value"] = value
            if status == 2:
                ack["error"] = "failed"
            return [ack]
        tag = msg.get("tag")
        if tag == "identify":
            self.identify()
            if cmd_id:
                self._remember(cmd_id, 1, -1, True)
                return [{"command_id": cmd_id, "status": "done"}]
            return []
        if cmd_id or isinstance(tag, str):
            r = _relay_from_tag(tag)
            v = _bool_value(msg.get("value"))
            if r < 0 or v is None:
                if cmd_id:
                    self._remember(cmd_id, 2, -1, False)
                    return [{"command_id": cmd_id, "status": "failed",
                             "error": "unknown_tag" if r < 0 else "bad_value"}]
                return []
            expires = msg.get("expires_at")
            if isinstance(expires, str) and now_utc is not None:
                with contextlib.suppress(ValueError):
                    exp = datetime.fromisoformat(expires.replace("Z", "+00:00"))
                    if exp < now_utc:
                        if not cmd_id:
                            return []
                        self._remember(cmd_id, 2, r, False)
                        return [{"command_id": cmd_id, "status": "failed",
                                 "value": bool(self.cur >> r & 1), "error": "expired"}]
            pulse = msg.get("pulse_s") or 0
            pulse_ms = int(float(pulse) * 1000) if 0 < float(pulse) <= 86400 else 0
            if not self.post(_Cmd(OP_SET, relay=r, value=v, src=2, pulse_ms=pulse_ms, id=cmd_id)):
                return ([{"command_id": cmd_id, "status": "failed",
                          "value": bool(self.cur >> r & 1), "error": "busy"}] if cmd_id else [])
            if cmd_id:
                self._remember(cmd_id, 0, r, v)
                return [{"command_id": cmd_id, "status": "received"}]
            return []
        if isinstance(msg.get("mask"), int):                 # generic MQTT form
            self.set_mask(msg["mask"], src=2)
            return []
        for key, value in msg.items():
            r, v = _relay_from_tag(key), _bool_value(value)
            if r >= 0 and v is not None:
                self.set(r, v, src=2)
        return []

    def take_acks(self) -> list[dict[str, Any]]:
        """``done`` / ``failed`` acks for the commands the relay loop finished."""
        out = []
        for cmd_id, ok, _relay, value, err in self.results:
            ack: dict[str, Any] = {"command_id": cmd_id, "status": "done" if ok else "failed",
                                   "value": value}
            if err:
                ack["error"] = err
            out.append(ack)
        self.results.clear()
        return out


def _relay_from_tag(tag: Any) -> int:
    if not isinstance(tag, str) or not tag.startswith("relay_"):
        return -1
    try:
        n = int(tag[6:])
    except ValueError:
        return -1                    # the firmware's atoi() would read "relay_3x" as 3
    return n - 1 if 1 <= n <= RELAY_COUNT else -1


def _bool_value(v: Any) -> bool | None:
    if isinstance(v, bool):
        return v
    if isinstance(v, int):
        return {0: False, 1: True}.get(v)
    if isinstance(v, str):
        if v.lower() in ("on", "true") or v == "1":
            return True
        if v.lower() in ("off", "false") or v == "0":
            return False
    return None


class Relay8RtuServer:
    """Modules on one RS-485 line, reached as RTU frames over a TCP socket."""

    def __init__(self, modules: dict[int, Relay8], host: str = "127.0.0.1", port: int = 0,
                 tick_s: float = 0.005) -> None:
        self.modules = modules
        self.host = host
        self.port = port
        self.tick_s = tick_s
        self.frames: list[bytes] = []
        self._server: asyncio.base_events.Server | None = None
        self._ticker: asyncio.Task[None] | None = None
        self._clients: set[asyncio.StreamWriter] = set()

    async def __aenter__(self) -> Relay8RtuServer:
        self._server = await asyncio.start_server(self._handle, self.host, self.port)
        self.port = self._server.sockets[0].getsockname()[1]
        self._ticker = asyncio.create_task(self._tick())
        return self

    async def __aexit__(self, *exc: object) -> None:
        if self._ticker:
            self._ticker.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._ticker
        for w in list(self._clients):
            w.close()
        if self._server:
            self._server.close()
            with contextlib.suppress(Exception):
                await asyncio.wait_for(self._server.wait_closed(), 2)

    async def _tick(self) -> None:
        while True:                                          # the firmware's 2 ms main loop
            for m in self.modules.values():
                m.loop()
            await asyncio.sleep(self.tick_s)

    async def _read_frame(self, reader: asyncio.StreamReader) -> bytes:
        head = await reader.readexactly(2)
        if head[1] in (15, 16):
            rest = await reader.readexactly(5)
            rest += await reader.readexactly(rest[4] + 2)
        elif head[1] in (1, 2, 3, 4, 5, 6, 8):
            rest = await reader.readexactly(6)
        else:                                                # unknown function: up to line silence
            rest = b""
            with contextlib.suppress(TimeoutError):
                while True:
                    rest += await asyncio.wait_for(reader.read(256), 0.02)
        return head + rest

    async def _handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self._clients.add(writer)
        try:
            while True:
                frame = await self._read_frame(reader)
                self.frames.append(frame)
                for m in self.modules.values():
                    m.loop()
                    reply = m.modbus(frame)
                    m.loop()
                    if reply is not None:
                        writer.write(reply)
                        await writer.drain()
        except (asyncio.IncompleteReadError, ConnectionError):
            pass
        finally:
            self._clients.discard(writer)
            writer.close()


def main(argv: list[str] | None = None) -> int:
    from hub.runtime import run

    p = argparse.ArgumentParser(description="TiTi Relay-8 modules as Modbus RTU over TCP")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=1502)
    p.add_argument("--unit", type=int, action="append", help="slave address (repeatable)")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    units = args.unit or [1]
    modules = {u: Relay8(Relay8Settings(address=u)) for u in units}

    async def serve() -> None:
        async with Relay8RtuServer(modules, args.host, args.port) as srv:
            log.info("TiTi Relay-8 units %s on socket://%s:%d (Modbus RTU frames)",
                     units, args.host, srv.port)
            await asyncio.Event().wait()

    with contextlib.suppress(KeyboardInterrupt):
        run(serve())
    return 0


__all__ = ["Relay8", "Relay8RtuServer", "Relay8Settings", "crc16", "with_crc"]

if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
