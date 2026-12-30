#!/usr/bin/env python3
"""API-level checks for Phase 8.3 E2E when hub-api is running.

Usage (after hub-sim + hub-api --dev):
  set HUB_URL=http://127.0.0.1:8000
  set HUB_USER=demo@example.com
  set HUB_PASSWORD=...
  python scripts/phase83_e2e_api.py

Writes docs/mobile/PHASE_8_3_E2E_VALIDATION.md snippets to stdout; does not fabricate UI results.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("HUB_URL", "").rstrip("/")
USER = os.environ.get("HUB_USER", "")
PASSWORD = os.environ.get("HUB_PASSWORD", "")


def put(path: str, body: dict, token: str) -> dict:
    data = json.dumps(body).encode()
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=data,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
        method="PUT",
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def post(path: str, body: dict, token: str | None = None) -> dict:
    data = json.dumps(body).encode()
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=data,
        headers={"Content-Type": "application/json", **({"Authorization": f"Bearer {token}"}
                                                         if token else {})},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def get(path: str, token: str) -> dict | list:
    req = urllib.request.Request(f"{BASE}{path}", headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def main() -> int:
    if not BASE or not USER or not PASSWORD:
        print("NOT TESTED: set HUB_URL, HUB_USER, HUB_PASSWORD", file=sys.stderr)
        return 2
    results: list[tuple[str, str]] = []
    try:
        tok = post("/api/auth/login", {"username": USER, "password": PASSWORD})
        access = tok["access_token"]
        results.append(("1 Login API", "PASS"))
        me = get("/api/auth/me", access)
        results.append(("3 Shared account /me", "PASS" if me.get("username") else "FAIL"))
        devices = get("/api/platform/my/devices", access)
        results.append(("4 Device list API", "PASS" if isinstance(devices, list) else "FAIL"))
        alarms = get("/api/alarms/unified?limit=5", access)
        results.append(("14 Alarm unified read", "PASS" if "alarms" in alarms else "FAIL"))
        events = get("/api/platform/my/events?limit=5", access)
        results.append(("17 Events list", "PASS" if isinstance(events, list) else "FAIL"))
        prefs = get("/api/platform/my/notification-preferences", access)
        results.append(("20 Push preferences", "PASS" if "telemetry_alarm" in prefs else "FAIL"))
        fake_token = "e2e" + "0" * 60
        put("/api/platform/my/push-tokens", {"platform": "web", "token": fake_token}, access)
        results.append(("20 Push token register", "PASS"))
        listed = get("/api/platform/my/push-tokens", access)
        ok_list = isinstance(listed, list) and listed
        results.append(("20 Push token list", "PASS" if ok_list else "FAIL"))
    except urllib.error.HTTPError as e:
        results.append(("API", f"FAIL HTTP {e.code}"))
    except OSError as e:
        results.append(("API", f"NOT TESTED {e}"))
    for name, status in results:
        print(f"| {name} | {status} |")
    return 0 if all(s == "PASS" for _, s in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
