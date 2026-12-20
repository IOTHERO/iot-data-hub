#!/usr/bin/env python3
"""After browser ack: capture alarm state and acknowledge endpoint (no secrets)."""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".phase85" / "phase102b-evidence"
DEVICE_ID = "dx4laimefmzpbo6vwwvkp"


def main() -> int:
    base = os.environ.get("HUB_URL", "http://127.0.0.1:8010").rstrip("/")
    user, pwd = os.environ["HUB_USER"], os.environ["HUB_PASSWORD"]
    tok = httpx.post(f"{base}/api/auth/login", json={"username": user, "password": pwd},
                       timeout=30).json()["access_token"]
    h = {"Authorization": f"Bearer {tok}"}
    alarms = httpx.get(
        f"{base}/api/platform/my/devices/{DEVICE_ID}/alarms", headers=h, timeout=30
    ).json()
    top = alarms[0] if alarms else {}
    report = {
        "utc": datetime.now(UTC).isoformat(),
        "alarm_id": top.get("alarm_id"),
        "state": top.get("state"),
        "acknowledged_at": top.get("acknowledged_at"),
        "expected_endpoint_pattern": f"/api/platform/my/devices/{DEVICE_ID}/alarms/{{id}}/acknowledge",
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "api-post-ack.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())