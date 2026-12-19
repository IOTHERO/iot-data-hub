"""The hub's own modbus_rtu driver against TiTi Relay-8 modules (simulators/titi_relay8.py).

The device is built from the product template's ``modbus_rtu`` binding, exactly as a platform
device of that product gets its tags, and reached over RTU frames (socket://, the real serial
code path). Writes use a WriteGrant here only because this is a driver test (CLAUDE.md rule 1).
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import pytest

from hub.drivers.base import WriteGrant
from hub.drivers.modbus_tcp import ModbusDeviceException, ModbusTcpDriver
from hub.platform.template import ProductTemplate, build_tags
from simulators.titi_relay8 import Relay8, Relay8RtuServer, Relay8Settings
from tests.drivers.helpers import Recorder, device

pytestmark = pytest.mark.integration

TEMPLATE = Path(__file__).parents[2] / "docs" / "platform" / "products" / "titi-relay8.json"


def relay8_device(port: int, unit_id: int, device_id: str) -> Any:
    template = ProductTemplate.model_validate(json.loads(TEMPLATE.read_text(encoding="utf-8")))
    binding = template.bindings["modbus_rtu"]
    tags = [t.model_dump(mode="json", exclude_none=True)
            for t in build_tags(template, "modbus_rtu")]
    return device({"device_id": device_id, "name": "DEVICE 8DO", "site": "kish",
                   "area": "panel_1", "protocol": "modbus_rtu",
                   "poll_interval_ms": binding.device["poll_interval_ms"],
                   "connection": binding.connection | {"port": f"socket://127.0.0.1:{port}",
                                                       "unit_id": unit_id, "retries": 0},
                   "tags": tags})


async def test_poll_and_switch_two_modules_on_one_line() -> None:
    a = Relay8(Relay8Settings(address=1))
    b = Relay8(Relay8Settings(address=2))
    b.set(7, True)
    async with Relay8RtuServer({1: a, 2: b}) as line:
        da = ModbusTcpDriver(relay8_device(line.port, 1, "do_a"), (rec := Recorder()).on_samples,
                             rec.on_status)
        db = ModbusTcpDriver(relay8_device(line.port, 2, "do_b"), rec.on_samples, rec.on_status)
        await da._connect()
        await db._connect()
        try:
            await da.poll_once()
            await db.poll_once()
            values = {s.tag: s.value for s in rec.samples}
            assert values["kish.panel_1.do_a.relay_1"] is False
            assert values["kish.panel_1.do_b.relay_8"] is True
            assert isinstance(values["kish.panel_1.do_a.uptime_s"], int)

            path = da.device.tag_path("relay_3")
            await da.write_tag("relay_3", WriteGrant("r1", path, True))
            assert await da.read_back("relay_3") is True
            assert a.cur == 0b100 and b.cur == 0b1000_0000
            path1 = da.device.tag_path("relay_1")
            await da.write_tag("relay_1", WriteGrant("p1", path1, True, pulse_s=0.1))
            await asyncio.sleep(0.08)              # stagger, then the 100 ms pulse is on
            assert a.cur & 1
            await asyncio.sleep(0.4)
            assert await da.read_back("relay_1") is False
        finally:
            await da._disconnect()
            await db._disconnect()


async def test_refused_interlock_write_is_an_exception_and_the_coil_stays_off() -> None:
    m = Relay8(Relay8Settings(address=1, interlock={1: 2, 2: 1}))
    m.set(0, True)
    async with Relay8RtuServer({1: m}) as line:
        dev = relay8_device(line.port, 1, "do_lock")
        rec = Recorder()
        driver = ModbusTcpDriver(dev, rec.on_samples, rec.on_status)
        await driver._connect()
        try:
            with pytest.raises(ModbusDeviceException):
                await driver.write_tag("relay_2", WriteGrant("r2", dev.tag_path("relay_2"), True))
            assert await driver.read_back("relay_2") is False
            assert await driver.read_back("relay_1") is True
        finally:
            await driver._disconnect()
