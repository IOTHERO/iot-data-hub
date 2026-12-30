"""The TiTi Hub (hardware module 1): docs/hardware/hub.md, the firmware constants in
firmware/esp32-hub/config.h, the product template and the server relay must agree. A pin, port or
limit changed in the firmware without the reference page (or the other way round) fails here."""

import json
import re
from pathlib import Path

import pytest

from backend import hub_relay
from hub.platform.template import ProductTemplate, build_tags

ROOT = Path(__file__).parents[2]
FIRMWARE = ROOT / "firmware" / "esp32-hub"
HARDWARE_DOCS = ROOT / "docs" / "hardware"
HUB_DOC = HARDWARE_DOCS / "hub.md"


@pytest.fixture(scope="module")
def defines() -> dict[str, str]:
    text = (FIRMWARE / "config.h").read_text(encoding="utf-8")
    return {m[1]: m[2] for m in re.finditer(r"^#define\s+(\w+)\s+(-?\d+)\b", text, re.MULTILINE)}


@pytest.fixture(scope="module")
def doc() -> str:
    return HUB_DOC.read_text(encoding="utf-8")


def test_every_pin_in_config_h_is_documented_with_its_gpio(defines: dict[str, str],
                                                           doc: str) -> None:
    documented = dict(re.findall(r"`(PIN_[A-Z0-9_]+)`\s*\|\s*(-?\d+)\s*\|", doc))
    pins = {k: v for k, v in defines.items() if k.startswith("PIN_")}
    assert pins, "no pins parsed from config.h"
    assert documented == pins


@pytest.mark.parametrize("name", [
    "BROKER_PORT_DEFAULT", "PORTAL_PORT", "LOCAL_PORT_DEFAULT", "RS485_BAUD", "GSM_BAUD",
    "GSM_MIN_VBAT_MV", "MAX_MODULES", "MAX_VALUES", "MAX_CONTACTS", "MAX_SCENES", "MAX_ALARMS",
    "SCENES_MAX_BYTES", "MAX_HOLIDAYS", "MODULE_OFFLINE_S_DEFAULT", "CLOUD_LOST_ALARM_S",
    "CMD_EXPIRE_S", "SMS_PER_10MIN", "SMS_ALARM_PER_HOUR", "RTU_POLL_MS", "RTU_TIMEOUT_MS",
])
def test_limits_and_ports_match_config_h(name: str, defines: dict[str, str], doc: str) -> None:
    value = defines[name]
    assert re.search(rf"`{name}`[^|\n]*?\b{value}\b|\b{value}\b[^|\n]*?`{name}`", doc), \
        f"{name} = {value} is not in docs/hardware/hub.md"


def test_server_registry_cap_is_the_hub_capacity(defines: dict[str, str]) -> None:
    assert hub_relay.HUB_MAX_MODULES == int(defines["MAX_MODULES"])


def test_relayed_message_kinds_are_the_firmware_ones() -> None:
    broker = (FIRMWARE / "broker.cpp").read_text(encoding="utf-8")
    header = re.search(r'"k":"([a-z_|]+)"', broker)
    assert header is not None
    assert tuple(header[1].split("|")) == hub_relay.UP_KINDS


def test_product_template_is_valid_and_matches_the_relay() -> None:
    template = ProductTemplate.model_validate(
        json.loads((FIRMWARE / "product-template.json").read_text(encoding="utf-8")))
    keys = {t.key for t in template.tags}
    assert keys == {"modules_online", "modules_total", "alarms_active"}
    assert all(t.access.value == "read" for t in template.tags)
    assert template.commands == []
    assert {t.name for t in build_tags(template, "native")} == keys
    relay = (ROOT / "backend" / "hub_relay.py").read_text(encoding="utf-8")
    for key in keys:
        assert f'"{key}"' in relay


def test_module_pages_follow_the_template() -> None:
    template = (HARDWARE_DOCS / "_module-template.md").read_text(encoding="utf-8")
    headings = re.findall(r"^## (.+)$", template, re.MULTILINE)
    assert len(headings) == 10
    index = (HARDWARE_DOCS / "README.md").read_text(encoding="utf-8")
    pages = [p for p in HARDWARE_DOCS.glob("*.md") if p.name not in ("README.md",
                                                                       "_module-template.md")]
    assert pages
    for page in pages:
        text = page.read_text(encoding="utf-8")
        for heading in headings:
            assert re.search(rf"^## {re.escape(heading)}\b", text, re.MULTILINE), \
                f"{page.name}: missing section '{heading}'"
        assert f"]({page.name})" in index, f"{page.name} is not linked in docs/hardware/README.md"


def test_ota_has_two_slots_and_the_page_does_not_claim_rollback_is_proven() -> None:
    table = (FIRMWARE / "partitions.csv").read_text(encoding="utf-8")
    apps = re.findall(r"app,\s+ota_([01]),\s+\S+,\s+(0x[0-9A-Fa-f]+)", table)
    assert [name for name, _size in apps] == ["0", "1"]
    assert len({size.upper() for _name, size in apps}) == 1
    assert "otadata" in table
    page = HUB_DOC.read_text(encoding="utf-8")
    assert "CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE" in page
    assert "was not executed" in page
    ini = (FIRMWARE / "platformio.ini").read_text(encoding="utf-8")
    assert "CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE=y" in ini
