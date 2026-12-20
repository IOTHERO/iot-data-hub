"""The SPDX document lists every package in requirements.lock and nothing else."""

from __future__ import annotations

from pathlib import Path

from scripts.sbom import document, locked

ROOT = Path(__file__).resolve().parents[2]


def test_sbom_matches_the_lock() -> None:
    packages = locked(ROOT / "requirements.lock")
    assert len(packages) > 20
    payload = document(packages)
    listed = {(p["name"], p["versionInfo"]) for p in payload["packages"]}
    assert listed == set(packages)
    assert payload["spdxVersion"] == "SPDX-2.3"
