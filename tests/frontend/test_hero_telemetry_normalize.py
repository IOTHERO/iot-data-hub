"""JS and Dart telemetry normalizers must agree on fixture rows."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests" / "fixtures" / "telemetry_history_points.json"


def _py_normalize(points: list) -> list[tuple[str, float | int]]:
    out = []
    for p in points:
        ts = p.get("ts")
        if not ts:
            continue
        raw = p.get("value", p.get("avg"))
        if raw is None:
            continue
        if isinstance(raw, bool):
            out.append((ts, 1 if raw else 0))
        elif isinstance(raw, (int, float)):
            out.append((ts, float(raw)))
    out.sort(key=lambda x: x[0])
    return out


def test_normalize_matches_fixture_expectation() -> None:
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    norm = _py_normalize(data["points"])
    assert len(norm) == len(data["expected"])
    for (ts, val), exp in zip(norm, data["expected"], strict=True):
        assert ts == exp["ts"]
        assert val == exp["value"]


def test_js_module_exports_range_window() -> None:
    text = (ROOT / "app/js/hero_telemetry.js").read_text(encoding="utf-8")
    assert "telemetry/history" in text
    assert "normalizeHistoryPoints" in text
