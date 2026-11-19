"""DEVICE 8DO / TiTi Relay-8 (hardware module 2): docs/hardware/relay8.md must agree with the
firmware constants in firmware/TiTiRelay8/config.h, and the reference model with the register map.
A pin or limit changed in the firmware without the reference page (or the other way round) fails
here."""

import re
from pathlib import Path

import pytest

from simulators import titi_relay8

ROOT = Path(__file__).parents[2]
CONFIG_H = ROOT / "firmware" / "TiTiRelay8" / "config.h"
DOC = ROOT / "docs" / "hardware" / "relay8.md"


def _value(expr: str) -> int | None:
    """``8000``, ``12 * 1024``, ``10UL * 60 * 1000`` -> int; anything else -> None."""
    expr = re.sub(r"(?<=\d)[uUlL]+\b", "", expr.strip())
    number = r"(?:0x[0-9a-fA-F]+|\d+)"
    if not re.fullmatch(rf"-?{number}(\s*\*\s*{number})*", expr):
        return None
    out = 1
    for part in expr.split("*"):
        out *= int(part.strip(), 0)
    return out


@pytest.fixture(scope="module")
def constants() -> dict[str, int]:
    text = CONFIG_H.read_text(encoding="utf-8")
    found: dict[str, int] = {}
    for name, expr in re.findall(r"static constexpr\s+\w+\s+(\w+)\s*=\s*([^;{]+);", text):
        if (v := _value(expr)) is not None:
            found[name] = v
    for name, expr in re.findall(r"^#define\s+(\w+)\s+(\S+)", text, re.MULTILINE):
        if (v := _value(expr)) is not None:
            found[name] = v
    return found


@pytest.fixture(scope="module")
def doc() -> str:
    return DOC.read_text(encoding="utf-8")


def test_every_pin_is_documented_with_its_gpio(constants: dict[str, int], doc: str) -> None:
    documented = {k: int(v) for k, v in re.findall(r"`(PIN_[A-Z0-9_]+)`\s*\|\s*(-?\d+)\s*\|", doc)}
    pins = {k: v for k, v in constants.items() if k.startswith("PIN_")}
    assert pins, "no pins parsed from config.h"
    assert documented == pins


def test_relay_pins_are_documented_in_order(doc: str) -> None:
    text = CONFIG_H.read_text(encoding="utf-8")
    body = re.search(r"RELAY_PINS\[RELAY_COUNT\] = \{(.*?)\};", text, re.DOTALL)
    assert body is not None
    gpios = [int(x) for x in re.findall(r"\b(\d+)\b", body[1].replace("? 12 : -1", ""))]
    gpios.append(12)                                   # ENABLE_RELAY8_GPIO12 ? 12 : -1
    documented = [int(v) for _, v in sorted(
        re.findall(r"`RELAY_PINS\[(\d)\]`\s*\|\s*(\d+)\s*\|", doc))]
    assert documented == gpios[:8]


@pytest.mark.parametrize("name", [
    "RELAY_COUNT", "RELAY_QUEUE_LEN", "RELAY_CMDS_PER_LOOP", "DEFAULT_MIN_INTERVAL_MS",
    "DEFAULT_STAGGER_MS", "RELAY_STATE_STABLE_MS", "RELAY_STATE_MIN_GAP_MS", "DEFAULT_TELEMETRY_S",
    "MQTT_TELEMETRY_MIN_GAP_MS", "MAX_SERVERS", "MQTT_SEEN_IDS", "MQTT_RX_BUFFER",
    "RULES_MAX_JSON_BYTES", "RULES_MAX_COUNT", "RULES_MAX_RUNS", "LOCAL_DEFAULT_PORT",
    "LOCAL_MAX_NONCES", "LOCAL_NONCE_TTL_MS", "LOCAL_LOG_ENTRIES", "MB_FRAME_MAX",
    "DEFAULT_MB_BAUD", "DEFAULT_MB_ADDR", "HEALTH_WDT_TIMEOUT_MS", "HEALTH_CRASH_LIMIT",
    "PORTAL_MAX_TOKENS", "PORTAL_MAX_FAILS", "PAIRING_HOLD_MS",
])
def test_limits_match_config_h(name: str, constants: dict[str, int], doc: str) -> None:
    value = constants[name]
    assert re.search(rf"`{name}` = {value}\b", doc), f"{name} = {value} is not in relay8.md"


def test_reference_model_uses_the_firmware_map(constants: dict[str, int]) -> None:
    assert titi_relay8.RELAY_COUNT == constants["RELAY_COUNT"]
    assert titi_relay8.QUEUE_LEN == constants["RELAY_QUEUE_LEN"]
    assert titi_relay8.CMDS_PER_LOOP == constants["RELAY_CMDS_PER_LOOP"]
    assert titi_relay8.SEEN_IDS == constants["MQTT_SEEN_IDS"]
    assert titi_relay8.FW_VER_HEX == constants["FW_VER_HEX"]
    assert titi_relay8.RELAY_REGS_START == constants["MB_RELAY_REGS_START"]
    assert titi_relay8.TABLE_LEN == (constants["RELAY_COUNT"], constants["MB_DISCRETE_COUNT"],
                                     constants["MB_INPUT_COUNT"], constants["MB_HOLDING_COUNT"])
    defaults = titi_relay8.Relay8Settings()
    assert defaults.min_interval_ms == constants["DEFAULT_MIN_INTERVAL_MS"]
    assert defaults.stagger_ms == constants["DEFAULT_STAGGER_MS"]
    assert defaults.address == constants["DEFAULT_MB_ADDR"]
