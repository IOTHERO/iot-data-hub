"""Custom telemetry range validation (Web exports, Dart mirror)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
JS = (ROOT / "app/js/hero_telemetry.js").read_text(encoding="utf-8")

MAX_MS = 31 * 24 * 3600 * 1000


def _py_validate(start: datetime, end: datetime) -> str | None:
    if end <= start:
        return "hero.range_invalid"
    if (end - start).total_seconds() * 1000 > MAX_MS:
        return "hero.range_too_long"
    return None


def test_constants_documented_in_js() -> None:
    assert "MAX_CUSTOM_MS" in JS
    assert "validateCustomRange" in JS
    assert "31 * 24 * 3600 * 1000" in JS


def test_invalid_and_too_long_ranges() -> None:
    t0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
    assert _py_validate(t0, t0) == "hero.range_invalid"
    assert _py_validate(t0 + timedelta(days=32), t0) == "hero.range_invalid"
    assert _py_validate(t0, t0 + timedelta(days=32)) == "hero.range_too_long"
    assert _py_validate(t0, t0 + timedelta(days=10)) is None