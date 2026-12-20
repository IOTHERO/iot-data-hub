"""One name per channel, sent to the module.

The product template holds the maker's name. The home's label, when set, replaces it.
The module stores that one name and does not edit it. ``relay_N`` and ``input_N`` map to
channel ``N - 1``. The module's fields hold 31 bytes for the device and 19 for a channel,
cut on a UTF-8 boundary.
"""

from __future__ import annotations

import json
import re
from functools import cache
from pathlib import Path
from typing import Any

_CHANNEL = re.compile(r"^(?:relay|input)_(\d+)$")
_OLD_RELAY_FA = re.compile(r"^رله[\s\u200c]*[0-9۰-۹]+$")
_OLD_RELAY_EN = re.compile(r"^Relay\s+[0-9]+$", re.IGNORECASE)
DEVICE_BYTES = 31
CHANNEL_BYTES = 19
_SHIPPED = (Path(__file__).resolve().parents[1] / "docs" / "platform" / "products"
            / "titi-relay8.json")


def channel_slot(key: str) -> int | None:
    found = _CHANNEL.fullmatch(key)
    if found is None:
        return None
    slot = int(found.group(1)) - 1
    return slot if 0 <= slot < 8 else None


def fit(text: str, nbytes: int) -> str:
    """Keep a whole UTF-8 character at the end of a fixed byte field."""
    return text.encode("utf-8")[:nbytes].decode("utf-8", "ignore")


@cache
def _shipped_outputs() -> dict[str, dict[str, str]]:
    """Display names of the shipped 8-output template, keyed by ``relay_N``."""
    try:
        tags = json.loads(_SHIPPED.read_text(encoding="utf-8")).get("tags") or []
    except (OSError, ValueError):
        return {}
    return {tag["key"]: dict(tag["display_name"]) for tag in tags
            if _CHANNEL.fullmatch(str(tag.get("key", ""))) and str(tag["key"]).startswith("relay_")}


def maker_names(tag: Any) -> dict[str, str]:
    """The maker's name for one tag.

    A product already stored with the old default ``رله N`` / ``Relay N`` shows the shipped
    ``خروجی`` / ``Output`` name. A name the maker changed, and a customer's label, stay.
    """
    names = dict(tag.display_name)
    shipped = _shipped_outputs().get(tag.key)
    old = _OLD_RELAY_FA.match(names.get("fa", "")) and _OLD_RELAY_EN.match(names.get("en", ""))
    if shipped and old:
        return shipped
    return names


def shown(maker: dict[str, str], customer: str | None, nbytes: int) -> str:
    text = customer if customer else (maker.get("fa") or maker.get("en") or "")
    return fit(text, nbytes)


def channel_rows(device_id: str, tags: Any, labels: dict[tuple[str, str], Any]
                 ) -> list[dict[str, Any]]:
    """Maker name and the buyer's name, for the maker's device page."""
    rows = []
    for tag in tags:
        if channel_slot(tag.key) is None:
            continue
        label = labels.get((device_id, tag.key))
        rows.append({"key": tag.key, "maker": maker_names(tag),
                     "customer": label.name if label and label.name else None})
    rows.sort(key=lambda row: channel_slot(row["key"]) or 0)
    return rows


def for_module(device_name: str, tags: Any, labels: dict[tuple[str, str], Any],
               device_id: str) -> dict[str, Any]:
    """The names the module displays: the buyer's, or the maker's when the buyer set none."""
    channels = []
    for tag in tags:
        slot = channel_slot(tag.key)
        if slot is None:
            continue
        label = labels.get((device_id, tag.key))
        customer = label.name if label and label.name else None
        channels.append({"i": slot,
                         "name": shown(maker_names(tag), customer, CHANNEL_BYTES)})
    channels.sort(key=lambda row: row["i"])
    return {"device": fit(device_name, DEVICE_BYTES), "channels": channels}
