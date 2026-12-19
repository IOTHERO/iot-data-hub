#!/usr/bin/env python3
"""Phase 8.22 live hero API smoke (8010). No secrets printed."""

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
        print("NOT TESTED: set HUB_USER, HUB_PASSWORD", file=sys.stderr)
        return 2
    r = httpx.post(f"{BASE}/api/auth/login", json={"username": user, "password": pwd}, timeout=30)
    r.raise_for_status()
    h = {"Authorization": f"Bearer {r.json()['access_token']}"}
    out: dict[str, str] = {}
    devs = httpx.get(f"{BASE}/api/platform/my/devices", headers=h, timeout=30)
    out["devices"] = "PASS" if devs.status_code == 200 and any(
        d["device_id"] == DEVICE_ID for d in devs.json()) else "FAIL"
    view = httpx.get(f"{BASE}/api/platform/my/devices/{DEVICE_ID}/view", headers=h, timeout=30)
    out["device_view"] = "PASS" if view.status_code == 200 and view.json().get("tags") else "FAIL"
    summ = httpx.get(f"{BASE}/api/platform/my/summary", headers=h, timeout=30)
    out["summary"] = "PASS" if summ.status_code == 200 else "FAIL"
    hist = httpx.get(
        f"{BASE}/api/platform/my/devices/{DEVICE_ID}/telemetry/history",
        headers=h,
        params={"parameter_key": "power", "limit": 10},
        timeout=30,
    )
    out["history"] = "PASS" if hist.status_code == 200 and len(hist.json().get("points", [])) >= 1 else "FAIL"
    al = httpx.get(f"{BASE}/api/alarms/unified?limit=20&active_only=false", headers=h, timeout=30)
    out["unified_alarms"] = "PASS" if al.status_code == 200 and "alarms" in al.json() else "FAIL"
    ev = httpx.get(f"{BASE}/api/platform/my/events?limit=10", headers=h, timeout=30)
    out["events"] = "PASS" if ev.status_code == 200 else "FAIL"
    cmds = httpx.get(f"{BASE}/api/platform/my/devices/{DEVICE_ID}/commands?limit=5", headers=h, timeout=30)
    out["commands_list"] = "PASS" if cmds.status_code == 200 else "FAIL"
    tag = f"platform.devices.{DEVICE_ID}.relay_1"
    wr = httpx.post(f"{BASE}/api/control/write", headers=h,
                    json={"tag": tag, "value": True, "reason": "phase822-probe"}, timeout=30)
    body = wr.json() if wr.status_code == 200 else {}
    out["control_reject"] = "PASS" if body.get("result") == "rejected_disabled" else "FAIL"
    with httpx.stream("GET", f"{BASE}/api/platform/my/stream", headers=h, timeout=5.0) as stream:
        out["stream_http"] = "PASS" if stream.status_code == 200 else "FAIL"
        stream.close()
    print(json.dumps(out, indent=2))
    return 1 if any(v == "FAIL" for v in out.values()) else 0


if __name__ == "__main__":
    raise SystemExit(main())
