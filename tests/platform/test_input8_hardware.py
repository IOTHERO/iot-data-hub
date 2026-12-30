"""TiTi Input-8 / DEVICE 8DI (hardware module 3): docs/hardware/input8.md, the firmware constants in
firmware/TiTiInput8/config.h, the two copies of the product template and the hub YAML examples must
agree. A pin, limit or register changed on one side only fails here."""

import json
import re
from pathlib import Path

import pytest
import yaml
from pydantic import TypeAdapter

from hub.models import Device, ModbusRtuDevice, MqttDevice, RegisterType
from hub.platform.template import ProductTemplate

ROOT = Path(__file__).parents[2]
FIRMWARE = ROOT / "firmware" / "TiTiInput8"
PAGE = ROOT / "docs" / "hardware" / "input8.md"
DETAIL = ROOT / "docs" / "hardware" / "input8"


@pytest.fixture(scope="module")
def constants() -> dict[str, str]:
    text = (FIRMWARE / "config.h").read_text(encoding="utf-8")
    out = {m[1]: m[2] for m in re.finditer(r"^#define\s+(\w+)\s+(-?\d+)\b", text, re.MULTILINE)}
    out |= {m[1]: m[2] for m in re.finditer(
        r"^static constexpr\s+\w+\s+(\w+)\s*=\s*(-?\d+)(?:UL)?;", text, re.MULTILINE)}
    return out


@pytest.fixture(scope="module")
def di_pins() -> list[int]:
    text = (FIRMWARE / "config.h").read_text(encoding="utf-8")
    m = re.search(r"DI_PINS\[DI_COUNT\] = \{([^}]*)\}", text)
    assert m is not None
    return [int(x) for x in m[1].split(",")]


@pytest.fixture(scope="module")
def page() -> str:
    return PAGE.read_text(encoding="utf-8")


def test_every_pin_in_config_h_is_documented_with_its_gpio(constants: dict[str, str],
                                                           page: str) -> None:
    documented = dict(re.findall(r"`(PIN_[A-Z0-9_]+)`\s*\|\s*(-?\d+)\s*\|", page))
    pins = {k: v for k, v in constants.items() if k.startswith("PIN_")}
    assert pins, "no pins parsed from config.h"
    assert documented == pins


def test_input_pins_match_the_page_and_the_channel_map(di_pins: list[int], page: str) -> None:
    assert len(di_pins) == 8
    listed = [int(g) for g in re.findall(r"i\d \**(?:GPIO)?(\d+)", page.split("`DI_PINS`")[1])[:8]]
    assert listed == di_pins
    channel_map = (DETAIL / "channel-map.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| (\d) \| IN\1 .*?\| MCU_DI\1 \| \**(\d+)\** \|", channel_map,
                      re.MULTILINE)
    assert [int(g) for _, g in rows] == di_pins


@pytest.mark.parametrize("name", [
    "DI_COUNT", "DI_SAMPLE_MS", "DEFAULT_DI_DEBOUNCE_MS", "DEFAULT_TELEMETRY_S",
    "MQTT_TELEMETRY_MIN_GAP_MS", "MAX_SERVERS", "LOCAL_LOG_ENTRIES", "RULES_MAX_COUNT",
    "MB_INPUT_COUNT", "LOCAL_DEFAULT_PORT",
])
def test_limits_and_ports_match_config_h(name: str, constants: dict[str, str], page: str) -> None:
    value = constants[name]
    assert re.search(rf"`{name}`[^|\n]*?\b{value}\b", page), \
        f"{name} = {value} is not in docs/hardware/input8.md"


def test_product_template_copies_are_identical_and_read_only() -> None:
    a = json.loads((FIRMWARE / "platform" / "product-template.json").read_text(encoding="utf-8"))
    b = json.loads((ROOT / "docs" / "platform" / "products" / "titi-input8.json")
                   .read_text(encoding="utf-8"))
    assert a == b
    template = ProductTemplate.model_validate(a)
    assert all(t.access.value == "read" for t in template.tags)
    assert template.commands == []


def _example(name: str) -> object:
    data = yaml.safe_load((DETAIL / name).read_text(encoding="utf-8"))
    return TypeAdapter(Device).validate_python(data)


def test_modbus_example_matches_the_register_map(constants: dict[str, str]) -> None:
    device = _example("di8_rtu.example.yaml")
    assert isinstance(device, ModbusRtuDevice)
    tags = {t.name: t for t in device.tags}
    assert all(t.access.value == "read" for t in device.tags)
    for i in range(8):
        di, count = tags[f"input_{i + 1}"], tags[f"count_{i + 1}"]
        assert (di.register_type, di.address) == (RegisterType.DISCRETE_INPUT, i)
        assert (count.register_type, count.address, count.register_count) == \
            (RegisterType.INPUT, 10 + 2 * i, 2)
    last = max(t.address + t.register_count for t in device.tags
               if t.register_type is RegisterType.INPUT)
    assert last == int(constants["MB_INPUT_COUNT"])
    assert device.connection.word_order == "big"      # firmware default: high word first


def test_mqtt_example_reads_the_firmware_telemetry() -> None:
    device = _example("di8_mqtt.example.yaml")
    assert isinstance(device, MqttDevice)
    assert device.connection.timestamp_path == "$.ts"
    assert device.connection.timestamp_format == "unix_ms"
    assert [t.json_path for t in device.tags][:8] == [f"$.values.input_{i}" for i in range(1, 9)]
    cloud = (FIRMWARE / "cloud.cpp").read_text(encoding="utf-8")
    assert 'd["values"]' in cloud and '"input_%u"' in cloud and 'v["uptime_s"]' in cloud
