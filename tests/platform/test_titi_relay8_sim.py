"""The TiTi Relay-8 reference model (simulators/titi_relay8.py) against the firmware contract.

The frames in the first tests are byte for byte the ones the ESP32 central hub sends to a
DEVICE 8DO on its RS-485 bus (firmware/esp32-hub/rs485.cpp), so the hub's master and the
module's slave are checked against one model of the register map.
"""

from __future__ import annotations

import struct
from datetime import UTC, datetime, timedelta

import pytest

from simulators.titi_relay8 import Relay8, Relay8Settings, crc16, with_crc


class Clock:
    def __init__(self) -> None:
        self.ms = 1000.0

    def __call__(self) -> float:
        return self.ms

    def advance(self, ms: float) -> None:
        self.ms += ms


def module(**settings: object) -> tuple[Relay8, Clock]:
    clock = Clock()
    return Relay8(Relay8Settings(**settings), clock=clock, device_id="d" + "b" * 20), clock  # type: ignore[arg-type]


def run(m: Relay8, clock: Clock, ms: float, step: float = 2.0) -> None:
    """The firmware's main loop for ``ms`` milliseconds (one pass every 2 ms)."""
    end = clock.ms + ms
    while clock.ms < end:
        m.loop()
        clock.advance(step)
    m.loop()


def req(unit: int, fn: int, *words: int) -> bytes:
    return with_crc(bytes([unit, fn]) + struct.pack(f">{len(words)}H", *words))


def ok(reply: bytes | None) -> bytes:
    assert reply is not None
    assert crc16(reply[:-2]) == int.from_bytes(reply[-2:], "little")
    return reply[:-2]


# --- the ESP32 hub's master frames (rs485.cpp) ------------------------------------------------

def test_hub_master_reads_the_eight_coils() -> None:
    m, clock = module(address=5)
    m.set(2, True)
    run(m, clock, 10)
    reply = ok(m.modbus(req(5, 0x01, 0, 8)))                # readBits(addr, 0x01): 6-byte answer
    assert reply == bytes([5, 0x01, 1, 0b0000_0100])


def test_hub_master_is_refused_when_the_interlock_partner_is_on() -> None:
    m, clock = module(address=5, interlock={1: 2, 2: 1})
    m.set(0, True)
    run(m, clock, 20)
    frame = req(5, 0x05, 1, 0xFF00)                          # relay_2 ON while relay_1 is ON
    reply = ok(m.modbus(frame))
    assert reply[1] == 0x85 and reply[2] == 4                # exception 04, coil unchanged
    assert m.cur == 0b0001


def test_hub_master_switches_a_relay_with_fc5() -> None:
    m, clock = module(address=5)
    frame = req(5, 0x05, 3, 0xFF00)                          # writeCoil(addr, relay_4, on)
    assert ok(m.modbus(frame)) == frame[:-2]                 # echo: 8 bytes with the CRC
    run(m, clock, 10)
    assert m.cur == 0b1000


def test_hub_master_pulses_through_holding_2_to_9() -> None:
    m, clock = module(address=5)
    frame = req(5, 0x06, 2 + 6, 15)                          # pulse relay_7 for 1.5 s
    assert ok(m.modbus(frame)) == frame[:-2]
    run(m, clock, 100)
    assert m.cur >> 6 & 1
    run(m, clock, 1500)
    assert not m.cur >> 6 & 1


# --- register map (README "Modbus RTU map") ---------------------------------------------------

def test_fc16_changes_no_register_when_a_later_value_is_invalid() -> None:
    m, _clock = module()
    frame = with_crc(struct.pack(">BBHHBHH", 1, 16, 20, 2, 4, 1, 5))
    reply = m.modbus(frame)
    assert reply is not None and reply[1] == 0x90 and reply[2] == 3
    assert m.cur == 0


def test_input_registers() -> None:
    m, clock = module(address=9)
    clock.advance(70_000 * 1000)                             # uptime 70 000 s = 0x0001_1170
    m.set(0, True)
    run(m, clock, 10)
    reply = ok(m.modbus(req(9, 0x04, 0, 6)))
    regs = struct.unpack(">6H", reply[3:])
    assert regs[0] == 1 and regs[2] == 9 and regs[3] == 0x0110
    assert (regs[4] << 16 | regs[5]) == 70_000               # high word first by default
    swapped, clock2 = module(address=9, word_swap=True)
    clock2.advance(70_000 * 1000)
    regs = struct.unpack(">2H", ok(swapped.modbus(req(9, 0x04, 4, 2)))[3:])
    assert (regs[1] << 16 | regs[0]) == 70_000


def test_relay_on_counters_are_32_bit_per_relay() -> None:
    m, clock = module(min_interval_ms=0, stagger_ms=0)
    for _ in range(3):
        m.set(1, True)
        run(m, clock, 4)
        m.set(1, False)
        run(m, clock, 4)
    regs = struct.unpack(">4H", ok(m.modbus(req(1, 0x04, 10, 4)))[3:])
    assert regs == (0, 0, 0, 3)                              # relay 1: 0, relay 2: 3


def test_holding_registers() -> None:
    m, clock = module()
    assert ok(m.modbus(req(1, 0x06, 0, 0b1010_0000)))         # mask
    run(m, clock, 200)
    assert m.cur == 0b1010_0000
    regs = struct.unpack(">8H", ok(m.modbus(req(1, 0x03, 20, 8)))[3:])
    assert regs == (0, 0, 0, 0, 0, 1, 0, 1)                  # 20..27: one register per relay
    assert ok(m.modbus(req(1, 0x06, 22, 1)))                  # relay 3 ON by its own register
    assert ok(m.modbus(req(1, 0x06, 1, 1)))                   # 1 = all OFF
    run(m, clock, 200)
    assert m.cur == 0
    assert ok(m.modbus(req(1, 0x06, 1, 2))) and m.identify_until is not None
    assert ok(m.modbus(req(1, 0x06, 1, 3)))[1:] == bytes([0x86, 3])     # bad command value
    assert ok(m.modbus(req(1, 0x06, 0, 256)))[1:] == bytes([0x86, 3])   # mask > 0xFF
    assert ok(m.modbus(req(1, 0x06, 25, 2)))[1:] == bytes([0x86, 3])    # per-relay 0/1 only
    assert ok(m.modbus(req(1, 0x06, 12, 1)))[1:] == bytes([0x86, 2])    # 10..19 reserved


def test_discrete_inputs_report_the_config_switch_only() -> None:
    m, _ = module()
    m.config_switch = True
    assert ok(m.modbus(req(1, 0x02, 0, 8)))[2:] == bytes([1, 0x80])


def test_start_at_one_preset_shifts_every_table() -> None:
    m, clock = module(base=(1, 1, 1, 1))
    assert ok(m.modbus(req(1, 0x01, 0, 8)))[1:] == bytes([0x81, 2])     # 0 is outside now
    assert ok(m.modbus(req(1, 0x05, 1, 0xFF00)))                         # wire 1 = relay 1
    run(m, clock, 10)
    assert m.cur == 1
    assert struct.unpack(">H", ok(m.modbus(req(1, 0x04, 3, 1)))[3:])[0] == 1    # wire 3 = reg 2


def test_tolerate_block_reads() -> None:
    strict, _ = module()
    lenient, _ = module(lenient=True)
    assert ok(strict.modbus(req(1, 0x04, 20, 10)))[1:] == bytes([0x84, 2])
    reply = ok(lenient.modbus(req(1, 0x04, 20, 10)))          # 20..25 mapped, 26..29 read as 0
    assert reply[2] == 20 and reply[-8:] == bytes(8)
    assert ok(lenient.modbus(req(1, 0x04, 100, 2)))[1:] == bytes([0x84, 2])   # all outside


def test_fc15_all_eight_is_one_mask_and_keeps_interlocks() -> None:
    m, clock = module(interlock={1: 2, 2: 1})
    frame = with_crc(bytes([1, 15]) + struct.pack(">HHB", 0, 8, 1) + bytes([0b0000_0111]))
    assert ok(m.modbus(frame)) == frame[:6]
    run(m, clock, 300)
    assert m.cur == 0b0000_0100                              # partners 1 and 2 both left off


def test_broadcast_foreign_slaves_crc_echo_and_unknown_functions() -> None:
    m, clock = module(address=3)
    assert m.modbus(req(0, 0x05, 1, 0xFF00)) is None          # broadcast: carried out, no reply
    run(m, clock, 10)
    assert m.cur == 0b10
    assert m.modbus(req(4, 0x01, 0, 8)) is None               # another slave's frame
    bad = bytearray(req(3, 0x01, 0, 8))
    bad[-1] ^= 0xFF
    assert m.modbus(bytes(bad)) is None and m.crc_errors == 1
    echo = with_crc(bytes([3, 8, 0, 0, 0x12, 0x34]))
    assert ok(m.modbus(echo)) == echo[:-2]
    assert ok(m.modbus(req(3, 0x07)))[1:] == bytes([0x87, 1])


# --- relay engine -----------------------------------------------------------------------------

def test_interlock_is_a_modbus_exception_and_the_coil_stays_off() -> None:
    m, clock = module(interlock={1: 2, 2: 1})
    m.set(0, True)
    run(m, clock, 10)
    reply = ok(m.modbus(req(1, 0x05, 1, 0xFF00)))
    assert reply[1:] == bytes([0x85, 4])
    run(m, clock, 300)
    assert m.cur == 0b01


def test_stagger_pulls_the_coils_in_one_by_one() -> None:
    m, clock = module(stagger_ms=30)
    m.set_mask(0xFF)
    run(m, clock, 2)
    assert bin(m.cur).count("1") == 1
    run(m, clock, 100)
    assert bin(m.cur).count("1") == 4
    run(m, clock, 200)
    assert m.cur == 0xFF


def test_minimum_interval_delays_a_fast_toggle() -> None:
    m, clock = module(min_interval_ms=100, stagger_ms=0)
    m.set(0, True)
    run(m, clock, 2)
    m.set(0, False)
    run(m, clock, 50)
    assert m.cur == 1                                        # held until 100 ms after it closed
    run(m, clock, 60)
    assert m.cur == 0


def test_relay_8_not_fitted_when_gpio12_is_left_out() -> None:
    m, clock = module(fitted=0x7F)
    assert m.command({"command_id": "c8", "tag": "relay_8", "value": True}) == [
        {"command_id": "c8", "status": "received"}]
    run(m, clock, 10)
    assert m.take_acks() == [{"command_id": "c8", "status": "failed", "value": False,
                              "error": "not_fitted"}]
    assert "relay_8" not in m.telemetry()["values"]


# --- platform commands (cloud.cpp) ------------------------------------------------------------

def test_command_received_then_done_and_never_twice() -> None:
    m, clock = module()
    cmd = {"command_id": "c1", "tag": "relay_2", "value": True}
    assert m.command(cmd) == [{"command_id": "c1", "status": "received"}]
    run(m, clock, 10)
    assert m.take_acks() == [{"command_id": "c1", "status": "done", "value": True}]
    driven = len(m.history)
    assert m.command(cmd) == [{"command_id": "c1", "status": "done", "value": True}]
    run(m, clock, 10)
    assert len(m.history) == driven                          # answered again, not repeated


def test_command_refusals() -> None:
    m, clock = module(interlock={3: 4, 4: 3})
    assert m.command({"command_id": "u", "tag": "pump", "value": True})[0]["error"] == "unknown_tag"
    assert m.command({"command_id": "b", "tag": "relay_1", "value": 7})[0]["error"] == "bad_value"
    past = (datetime.now(UTC) - timedelta(minutes=1)).isoformat()
    expired = m.command({"command_id": "e", "tag": "relay_1", "value": True, "expires_at": past},
                        now_utc=datetime.now(UTC))
    assert expired[0]["error"] == "expired"
    m.set(2, True)
    run(m, clock, 10)
    m.command({"command_id": "i", "tag": "relay_4", "value": True})
    run(m, clock, 10)
    assert m.take_acks() == [{"command_id": "i", "status": "failed", "value": False,
                              "error": "interlock"}]


def test_a_newer_command_supersedes_a_pending_one() -> None:
    m, clock = module(min_interval_ms=100, stagger_ms=0)
    m.set(0, True)
    run(m, clock, 2)
    m.command({"command_id": "off", "tag": "relay_1", "value": False})   # waits: min interval
    m.loop()
    m.command({"command_id": "on", "tag": "relay_1", "value": True})
    run(m, clock, 200)
    acks = {a["command_id"]: a for a in m.take_acks()}
    assert acks["off"]["error"] == "superseded" and acks["on"]["status"] == "done"


def test_pulse_and_identify_from_the_platform() -> None:
    m, clock = module()
    m.command({"command_id": "p", "tag": "relay_5", "value": True, "pulse_s": 0.5})
    run(m, clock, 10)
    assert m.cur >> 4 & 1
    run(m, clock, 600)
    assert not m.cur >> 4 & 1
    assert m.command({"command_id": "id", "tag": "identify", "value": True}) == [
        {"command_id": "id", "status": "done"}]


@pytest.mark.parametrize("payload, expected", [
    ({"relay_1": True, "relay_3": "on"}, 0b101),
    ({"mask": 0b1001}, 0b1001),
])
def test_generic_mqtt_command_forms(payload: dict[str, object], expected: int) -> None:
    m, clock = module()
    assert m.command(payload) == []
    run(m, clock, 200)
    assert m.cur == expected
