"""The TiTi Relay-8 (DEVICE 8DO) product template: eight relay outputs, native + Modbus RTU."""

import json
from pathlib import Path

import pytest

from hub.models import DataType
from hub.platform.template import ProductTemplate, TagKind, build_tags

ROOT = Path(__file__).parents[2]
PATH = ROOT / "docs" / "platform" / "products" / "titi-relay8.json"
FIRMWARE_COPY = ROOT / "firmware" / "TiTiRelay8" / "platform" / "product-template.json"
RELAYS = [f"relay_{i}" for i in range(1, 9)]


@pytest.fixture(scope="module")
def template() -> ProductTemplate:
    return ProductTemplate.model_validate(json.loads(PATH.read_text(encoding="utf-8")))


def test_same_template_as_the_firmware() -> None:
    # the maker panel copy and the one the release script ships must not drift apart
    assert json.loads(PATH.read_text(encoding="utf-8")) == json.loads(
        FIRMWARE_COPY.read_text(encoding="utf-8"))


def test_channels_are_named_outputs_and_the_maker_owns_the_coils(template: ProductTemplate) -> None:
    assert [t.display_name["fa"] for t in template.tags if t.key in RELAYS] == [
        "خروجی ۱", "خروجی ۲", "خروجی ۳", "خروجی ۴",
        "خروجی ۵", "خروجی ۶", "خروجی ۷", "خروجی ۸"]
    assert template.relays is not None
    assert template.relays.min_interval_ms == 100 and template.relays.stagger_ms == 30
    assert template.relays.power_on == [0] * 8 and template.relays.interlock == [0] * 8


def test_eight_writable_relays_and_a_hidden_uptime(template: ProductTemplate) -> None:
    outputs = [t for t in template.tags if t.kind is TagKind.DIGITAL_OUTPUT]
    assert [t.key for t in outputs] == RELAYS
    assert all(t.access.value == "read_write" and t.write_class is not None
               and t.write_class.value == "command" and t.data_type is DataType.BOOL
               for t in outputs)
    uptime = next(t for t in template.tags if t.key == "uptime_s")
    assert uptime.access.value == "read" and uptime.data_type is DataType.UINT32


def test_modbus_binding_matches_the_firmware_map(template: ProductTemplate) -> None:
    # README "Modbus RTU map", start addresses 0: coils 0..7, uptime = input registers 4..5
    tags = {t.name: t for t in build_tags(template, "modbus_rtu")}
    for i in range(1, 9):
        assert tags[f"relay_{i}"].register_type.value == "coil"
        assert tags[f"relay_{i}"].address == i - 1
    assert tags["uptime_s"].register_type.value == "input"
    assert tags["uptime_s"].address == 4 and tags["uptime_s"].register_count == 2
    conn = template.bindings["modbus_rtu"].connection
    assert (conn["baudrate"], conn["parity"], conn["stopbits"]) == (9600, "N", 1)


def test_native_binding_maps_every_tag(template: ProductTemplate) -> None:
    assert {t.name for t in build_tags(template, "native")} == {t.key for t in template.tags}
    assert template.bindings["native"].connection["transports"] == ["mqtt"]


def test_all_on_and_all_off_cover_every_relay(template: ProductTemplate) -> None:
    commands = {c.key: c for c in template.commands}
    assert set(commands) == {"all_on", "all_off"}
    for key, value in (("all_on", True), ("all_off", False)):
        assert [(p.tag, p.value) for p in commands[key].params] == [(r, value) for r in RELAYS]
