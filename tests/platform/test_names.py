"""One displayed name per channel: the buyer's, or the maker's when the buyer set none."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from backend.names import CHANNEL_BYTES, channel_rows, channel_slot, fit, for_module, shown

ROOT = Path(__file__).resolve().parents[2]


class _Tag:
    def __init__(self, key: str, fa: str, en: str = "") -> None:
        self.key = key
        self.display_name = {"fa": fa, "en": en}


def test_channel_slot_is_only_the_eight_hardware_channels() -> None:
    assert channel_slot("relay_1") == 0
    assert channel_slot("input_8") == 7
    assert channel_slot("relay_9") is None
    assert channel_slot("relay_0") is None
    assert channel_slot("uptime_s") is None
    assert channel_slot("count_1") is None


def test_fit_keeps_a_whole_utf8_character() -> None:
    # ten Persian letters are 20 bytes; 19 must not cut the last letter in half
    text = "ابپتثجچحخد"
    assert len(text.encode("utf-8")) == 20
    fitted = fit(text, CHANNEL_BYTES)
    assert fitted.encode("utf-8") == text.encode("utf-8")[:18]
    assert fitted == text[:9]


def test_shown_name_prefers_the_customer() -> None:
    maker = {"fa": "رله ۱", "en": "Relay 1"}
    assert shown(maker, "لوستر", CHANNEL_BYTES) == "لوستر"
    assert shown(maker, None, CHANNEL_BYTES) == "رله ۱"
    assert shown(maker, "", CHANNEL_BYTES) == "رله ۱"


def test_module_document_skips_readings_and_uses_one_name() -> None:
    tags = [_Tag("uptime_s", "روشن"), _Tag("relay_2", "رله ۲", "Relay 2"),
            _Tag("relay_1", "رله ۱", "Relay 1"), _Tag("relay_3", "پمپ", "Pump"),
            _Tag("count_1", "شمارش")]
    labels = {("d1", "relay_1"): SimpleNamespace(name="لوستر")}
    body = for_module("اتاق پذیرایی خیلی طولانی برای برد", tags, labels, "d1")
    assert [c["i"] for c in body["channels"]] == [0, 1, 2]
    assert body["channels"][0]["name"] == "لوستر"
    assert body["channels"][1]["name"] == "خروجی ۲"
    assert body["channels"][2]["name"] == "پمپ"
    assert len(body["device"].encode("utf-8")) <= 31
    rows = channel_rows("d1", tags, labels)
    assert rows[0]["customer"] == "لوستر"
    assert rows[1]["customer"] is None
    assert rows[1]["maker"] == {"fa": "خروجی ۲", "en": "Output 2"}
    assert rows[2]["maker"]["fa"] == "پمپ"


def test_menus_no_longer_edit_names_and_firmware_applies_them() -> None:
    for name in ("TiTiRelay8", "TiTiInput8"):
        page = (ROOT / "firmware" / name / "data" / "index.html").read_text(encoding="utf-8")
        local = (ROOT / "firmware" / name / "local.cpp").read_text(encoding="utf-8")
        portal = (ROOT / "firmware" / name / "portal.cpp").read_text(encoding="utf-8")
        assert 'data-k="deviceName"' not in page
        assert '+i+".name"' not in page
        assert "applyNames" in local and "fitCopy" in local
        assert 'doc["names"]' in local
        menu = portal.split("void fromJson")[1].split("void ")[0]
        assert 'str(o, "deviceName"' not in menu
        assert "restoreOwned" in portal
    relay = (ROOT / "firmware" / "TiTiRelay8" / "portal.cpp").read_text(encoding="utf-8")
    inputs = (ROOT / "firmware" / "TiTiInput8" / "portal.cpp").read_text(encoding="utf-8")
    assert 's.relayName' not in relay.split("void fromJson")[1].split("void ")[0]
    assert 's.diName' not in inputs.split("void fromJson")[1].split("void ")[0]
    maker = (ROOT / "maker" / "js" / "views" / "device.js").read_text(encoding="utf-8")
    assert "/channels" in maker and "device.customer_name" in maker
    assert "push_config" in (ROOT / "backend" / "api" / "home.py").read_text(encoding="utf-8")
    assert '"names"' in (ROOT / "backend" / "local.py").read_text(encoding="utf-8")
