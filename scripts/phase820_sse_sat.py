#!/usr/bin/env python3
"""Phase 8.20: trigger synthetic ingest (no secret printed). Writes timing log JSON."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
DEVICE_ID = "dx4laimefmzpbo6vwwvkp"


def _login(base: str, user: str, password: str) -> dict[str, str]:
    r = httpx.post(f"{base}/api/auth/login", json={"username": user, "password": password},
                   timeout=30)
    r.raise_for_status()
    tok = r.json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def _secret() -> str:
    data = json.loads((ROOT / ".phase85" / "phase819-device-secret.json").read_text(encoding="utf-8"))
    if data.get("device_id") != DEVICE_ID:
        raise SystemExit("device_id mismatch in secret file")
    return data["device_secret"]


def ingest(base: str, power: float, relay: bool = False) -> str:
    secret = _secret()
    ts = datetime.now(UTC).isoformat()
    r = httpx.post(
        f"{base}/ingest/v1/devices/{DEVICE_ID}/telemetry",
        headers={"Authorization": f"Bearer {secret}"},
        json={"ts": ts, "values": {"power": power, "relay_1": relay}},
        timeout=30,
    )
    return f"{ts} http={r.status_code}"


def ensure_threshold(base: str, headers: dict[str, str]) -> None:
    r = httpx.get(f"{base}/api/platform/my/devices/{DEVICE_ID}/thresholds", headers=headers,
                  timeout=30)
    if r.status_code == 200 and r.json():
        return
    httpx.post(
        f"{base}/api/platform/my/devices/{DEVICE_ID}/thresholds",
        headers=headers,
        json={"parameter_key": "power", "condition_type": "upper", "upper_bound": 2.0,
              "duration_s": 0, "severity": "major", "description": "phase820"},
        timeout=30,
    ).raise_for_status()


def control_probe(base: str, headers: dict[str, str]) -> dict:
    tag = f"platform.devices.{DEVICE_ID}.relay_1"
    r = httpx.post(f"{base}/api/control/write", headers=headers,
                   json={"tag": tag, "value": True, "reason": "phase820-probe"},
                   timeout=30)
    body = r.json() if r.status_code == 200 else {"status": r.status_code, "text": r.text[:200]}
    return {"http": r.status_code, "result": body.get("result"), "message": body.get("message")}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["telemetry", "alarm", "control-probe", "threshold"])
    p.add_argument("--power", type=float, default=7.77)
    p.add_argument("--out", type=Path, default=ROOT / ".phase85" / "phase820-actions.jsonl")
    args = p.parse_args()
    base = os.environ.get("HUB_URL", "http://127.0.0.1:8010").rstrip("/")
    user = os.environ["HUB_USER"]
    password = os.environ["HUB_PASSWORD"]
    headers = _login(base, user, password)
    line: dict = {"action": args.action, "utc": datetime.now(UTC).isoformat()}
    if args.action == "telemetry":
        line["marker"] = ingest(base, args.power)
    elif args.action == "alarm":
        ensure_threshold(base, headers)
        line["marker"] = ingest(base, 9.25)
    elif args.action == "threshold":
        ensure_threshold(base, headers)
        line["marker"] = "threshold_ok"
    else:
        line["control_probe"] = control_probe(base, headers)
    with args.out.open("a", encoding="utf-8") as f:
        f.write(json.dumps(line) + "\n")
    print(json.dumps({k: v for k, v in line.items() if k != "control_probe"}))
    if args.action == "control-probe":
        print(json.dumps(line["control_probe"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())