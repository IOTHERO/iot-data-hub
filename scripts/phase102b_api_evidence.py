#!/usr/bin/env python3
"""Package C2b: API evidence for browser SAT (no secrets printed)."""

from __future__ import annotations

import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".phase85" / "phase102b-evidence"
DEVICE_ID = "dx4laimefmzpbo6vwwvkp"


def login(base: str) -> dict[str, str]:
    user, pwd = os.environ.get("HUB_USER"), os.environ.get("HUB_PASSWORD")
    if not user or not pwd:
        raise SystemExit("HUB_USER/HUB_PASSWORD required")
    r = httpx.post(f"{base}/api/auth/login", json={"username": user, "password": pwd}, timeout=30)
    r.raise_for_status()
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def main() -> int:
    base = os.environ.get("HUB_URL", "http://127.0.0.1:8010").rstrip("/")
    headers = login(base)
    report: dict = {"utc": datetime.now(UTC).isoformat(), "hub": base}
    hr = httpx.get(f"{base}/api/health", timeout=15)
    report["health"] = hr.json() if hr.status_code == 200 else {"http": hr.status_code}
    def _alarms(payload: object) -> list[dict]:
        if isinstance(payload, list):
            return payload
        if isinstance(payload, dict):
            return list(payload.get("alarms") or [])
        return []

    ua = httpx.get(f"{base}/api/alarms/unified", headers=headers, timeout=30)
    ua.raise_for_status()
    unified_body = ua.json()
    unified_list = _alarms(unified_body)
    report["unified_alarms_total"] = (
        unified_body.get("total", len(unified_list)) if isinstance(unified_body, dict) else len(unified_list)
    )
    report["unified_alarms"] = [
        {k: a.get(k) for k in ("composite_id", "source", "state", "device_id", "source_alarm_id")}
        for a in unified_list
    ]
    act = httpx.get(f"{base}/api/alarms/unified?active_only=true", headers=headers, timeout=30)
    act.raise_for_status()
    active_list = _alarms(act.json())
    report["active_only_count"] = len(active_list)
    report["active_alarms"] = [
        {k: a.get(k) for k in ("composite_id", "source", "state", "source_alarm_id")}
        for a in active_list
    ]
    # tenant isolation (secondary account)
    user2, pwd2 = os.environ.get("HUB_USER2"), os.environ.get("HUB_PASSWORD2")
    if user2 and pwd2:
        r2 = httpx.post(f"{base}/api/auth/login", json={"username": user2, "password": pwd2}, timeout=30)
        if r2.status_code == 200:
            h2 = {"Authorization": f"Bearer {r2.json()['access_token']}"}
            iso = httpx.get(
                f"{base}/api/platform/my/devices/{DEVICE_ID}/view", headers=h2, timeout=30
            )
            report["isolation_probe_device_view_http"] = iso.status_code
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "api-pre-browser.json"
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"written": str(path), "active_only_count": report["active_only_count"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())