#!/usr/bin/env python3
"""Phase 9.2 API backing for Chrome SAT (no secrets printed)."""

from __future__ import annotations

import json
import os
import sys

import httpx

DEVICE_ID = "dx4laimefmzpbo6vwwvkp"
BASE = os.environ.get("HUB_URL", "http://127.0.0.1:8010").rstrip("/")


def main() -> int:
    user, pwd = os.environ.get("HUB_USER"), os.environ.get("HUB_PASSWORD")
    if not user or not pwd:
        print(json.dumps({"error": "HUB_USER/HUB_PASSWORD unset"}))
        return 2
    h = httpx.post(f"{BASE}/api/auth/login", json={"username": user, "password": pwd}, timeout=30)
    h.raise_for_status()
    token = h.json()["access_token"]
    auth = {"Authorization": f"Bearer {token}"}
    out: dict[str, object] = {"health": None, "devices": None, "push_prefs": None}
    r = httpx.get(f"{BASE}/api/health", timeout=15)
    out["health"] = r.json() if r.status_code == 200 else r.status_code
    devs = httpx.get(f"{BASE}/api/platform/my/devices", headers=auth, timeout=30)
    if devs.status_code == 200:
        lst = devs.json()
        out["devices"] = {"count": len(lst), "has_fixture": any(d["device_id"] == DEVICE_ID for d in lst)}
    else:
        out["devices"] = devs.status_code
    prefs = httpx.get(f"{BASE}/api/platform/my/notification-preferences", headers=auth, timeout=30)
    if prefs.status_code == 200:
        out["push_prefs"] = {"status": 200, "keys": sorted(prefs.json().keys())}
    else:
        try:
            body = prefs.json()
        except Exception:
            body = prefs.text[:200]
        out["push_prefs"] = {"status": prefs.status_code, "body": body}
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
