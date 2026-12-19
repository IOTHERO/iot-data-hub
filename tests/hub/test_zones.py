"""IEC 62443 zone rule: a plaintext bus does not sit on a conduit that leaves the site."""

from __future__ import annotations

from hub.config_loader import Severity, load_config
from hub.models import S7Device
from hub.zones import DEFAULT_ZONES, FUTURE_LINKS, zone_problem
from tests.hub.builders import modbus_device


def test_s7_is_refused_in_the_platform_zone() -> None:
    device = S7Device.model_validate({
        "device_id": "plc_9", "name": "PLC", "site": "kish", "area": "hall",
        "protocol": "s7", "zone": "platform",
        "connection": {"host": "10.0.0.8"},
    })
    problem = zone_problem(device, DEFAULT_ZONES)
    assert problem and "plaintext" in problem


def test_modbus_tls_may_use_the_edge_zone() -> None:
    raw = modbus_device()
    raw["zone"] = "edge"
    raw["connection"]["tls"] = True
    from hub.models import ModbusDevice
    device = ModbusDevice.model_validate(raw)
    assert zone_problem(device, DEFAULT_ZONES) is None


def test_plain_modbus_is_refused_on_the_edge(write_config) -> None:
    raw = modbus_device()
    raw["zone"] = "edge"
    report = load_config(write_config(raw), env={})
    assert any(i.severity is Severity.ERROR and i.location == "zone" for i in report.issues)


def test_future_links_are_not_protocols_yet() -> None:
    from hub.models import PROTOCOLS
    assert set(FUTURE_LINKS).isdisjoint(PROTOCOLS)


def test_modbus_tls_context_is_at_least_tls_1_2() -> None:
    from hub.net_tls import client_context
    ctx = client_context(None)
    assert ctx.minimum_version.name == "TLSv1_2"
