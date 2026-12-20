"""Coil timing lives on the product, and the module menu cannot change it."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from hub.platform.template import ProductTemplate, RelaySetup, relay_payload

ROOT = Path(__file__).resolve().parents[2]


def test_an_interlock_has_to_point_both_ways() -> None:
    with pytest.raises(ValidationError):
        RelaySetup(interlock=[2, 0, 0, 0, 0, 0, 0, 0])
    board = RelaySetup(interlock=[2, 1, 0, 0, 0, 0, 0, 0])
    assert board.interlock[0] == 2 and board.interlock[1] == 1


def test_only_a_relay_product_sends_coil_settings() -> None:
    relay = ProductTemplate.model_validate(json.loads(
        (ROOT / "docs" / "platform" / "products" / "titi-relay8.json").read_text(encoding="utf-8")))
    body = relay_payload(relay)
    assert body is not None
    assert body["minIntervalMs"] == 100 and body["staggerMs"] == 30
    assert [item["i"] for item in body["items"]] == list(range(8))
    inputs = ProductTemplate.model_validate(json.loads(
        (ROOT / "docs" / "platform" / "products" / "titi-input8.json").read_text(encoding="utf-8")))
    assert relay_payload(inputs) is None


def test_the_module_menu_no_longer_edits_coil_settings() -> None:
    page = (ROOT / "firmware" / "TiTiRelay8" / "data" / "index.html").read_text(encoding="utf-8")
    portal = (ROOT / "firmware" / "TiTiRelay8" / "portal.cpp").read_text(encoding="utf-8")
    local = (ROOT / "firmware" / "TiTiRelay8" / "local.cpp").read_text(encoding="utf-8")
    maker = (ROOT / "maker" / "js" / "views" / "product.js").read_text(encoding="utf-8")
    assert 'data-k="relays.minIntervalMs"' not in page
    assert 'data-k="relays.staggerMs"' not in page
    assert "+i+\".powerOn\"" not in page and "+i+\".interlock\"" not in page
    form = portal.split("void fromJson")[1].split("void ")[0]
    assert "minIntervalMs" not in form and "powerOn" not in form and "interlock" not in form
    assert "applyRelays" in local and 'doc["relays"]' in local
    assert "io.relay_title" in maker and 'value: "خروجی"' in maker
    assert "push_product" in (ROOT / "backend" / "api" / "platform.py").read_text(encoding="utf-8")
