#!/usr/bin/env python3
"""Phase 8.19: disposable platform device on live hub-api (8010 / .phase85/db).

Creates maker org (if needed), one native product device, claims to E2E customer,
ingests synthetic telemetry, runs optional API checks. Does not delete existing rows.

Env: HUB_URL (default http://127.0.0.1:8010), HUB_USER, HUB_PASSWORD, HUB_EMBEDDED_DB (.phase85/db)
Writes JSON summary path from --out (no secrets).
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import io
import json
import os
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hub.runtime import run

MAKER_ORG = "e2e819_mk"
PRODUCT = {
    "code": "E2E819-NAT",
    "name": "E2E819 Native Sim",
    "category": "test fixture",
    "identifier_pattern": "E2E819-{0000}",
}
IDENTIFIER = "E2E819-0001"
DEVICE_NAME = "Phase819 Test Device"


def _native_template() -> dict[str, Any]:
    from tests.platform.test_template import relay_template

    t = relay_template()
    t["bindings"] = {
        "native": {
            "connection": {"command_timeout_s": 5},
            "tags": {tag["key"]: {} for tag in t["tags"]},
        }
    }
    return t


def _api(base: str, user: str, password: str) -> tuple[str, dict[str, str]]:
    r = httpx.post(f"{base}/api/auth/login", json={"username": user, "password": password},
                   timeout=30)
    r.raise_for_status()
    access = r.json()["access_token"]
    return access, {"Authorization": f"Bearer {access}"}


async def _ensure_maker(db_dir: Path, email: str) -> None:
    from backend.admin import _create_maker
    from backend.server import embedded_database

    url = embedded_database(db_dir)
    rc = await _create_maker(url, MAKER_ORG, "E2E819 Maker", email, "E2E", "fa", 10)
    if rc not in (0,):
        raise RuntimeError(f"create-maker failed rc={rc}")


def provision(base: str, headers: dict[str, str]) -> dict[str, Any]:
    out: dict[str, Any] = {"identifier": IDENTIFIER, "maker_org": MAKER_ORG}
    # product
    r = httpx.post(f"{base}/api/platform/products", headers=headers,
                   json=PRODUCT | {"org_id": MAKER_ORG}, timeout=60)
    if r.status_code == 201:
        pid = r.json()["product_id"]
    elif r.status_code == 409:
        prods = httpx.get(f"{base}/api/platform/products", headers=headers, timeout=30).json()
        pid = next(p["product_id"] for p in prods if p["code"] == PRODUCT["code"])
    else:
        r.raise_for_status()
        pid = r.json()["product_id"]
    out["product_id"] = pid
    tpl = _native_template()
    httpx.put(f"{base}/api/platform/products/{pid}/draft", headers=headers,
              json={"definition": tpl, "notes": "phase819"}, timeout=60).raise_for_status()
    pub = httpx.post(f"{base}/api/platform/products/{pid}/versions/1/publish", headers=headers,
                     timeout=60)
    pub.raise_for_status()
    # register single device if missing
    devs = httpx.get(f"{base}/api/platform/devices", headers=headers,
                     params={"product": pid, "q": "0001"}, timeout=30).json()
    if devs.get("total", 0) == 0:
        reg = httpx.post(f"{base}/api/platform/products/{pid}/devices", headers=headers,
                         json={"version": 1, "protocol": "native", "start": 1, "count": 1,
                               "batch": "phase819"}, timeout=60)
        reg.raise_for_status()
        device_id = reg.json()["devices"][0]["device_id"]
    else:
        device_id = devs["devices"][0]["device_id"]
    out["device_id"] = device_id
    # labels
    lab = httpx.post(f"{base}/api/platform/products/{pid}/labels", headers=headers,
                     json={"credentials": True, "device_ids": [device_id]}, timeout=60)
    lab.raise_for_status()
    rows = list(csv.DictReader(io.StringIO(lab.text)))
    row = next(r for r in rows if r.get("identifier") == IDENTIFIER or r.get("device_id") == device_id)
    out["claim_code_present"] = bool(row.get("claim_code"))
    secret = row.get("device_secret", "")
    out["has_device_secret"] = bool(secret)
    # claim to customer org
    claim_body = {"identifier": IDENTIFIER, "code": row["claim_code"], "name": DEVICE_NAME}
    cr = httpx.post(f"{base}/api/platform/claim", headers=headers, json=claim_body, timeout=60)
    if cr.status_code not in (200, 422):
        cr.raise_for_status()
    out["claim_status"] = cr.status_code
    if cr.status_code == 200:
        out["claim"] = "ok"
    elif cr.json().get("error") == "invalid_claim":
        out["claim"] = "already_claimed"
    else:
        out["claim"] = cr.text[:200]
    patch = httpx.patch(f"{base}/api/platform/my/devices/{device_id}", headers=headers,
                        json={"enabled": True, "connection": {"transports": ["http"]}},
                        timeout=60)
    patch.raise_for_status()
    out["enabled"] = patch.json().get("enabled")
    out["_secret_file"] = str(ROOT / ".phase85" / "phase819-device-secret.json")
    (ROOT / ".phase85" / "phase819-device-secret.json").write_text(
        json.dumps({"device_id": device_id, "device_secret": secret}, indent=2),
        encoding="utf-8",
    )
    return out


def ingest(base: str, device_id: str, secret: str, values: dict[str, Any]) -> int:
    r = httpx.post(f"{base}/ingest/v1/devices/{device_id}/telemetry",
                   headers={"Authorization": f"Bearer {secret}"},
                   json={"ts": datetime.now(UTC).isoformat(), "values": values}, timeout=30)
    return r.status_code


async def _run_sim_command(base: str, device_id: str, secret: str, tag: str) -> str:
    from simulators.native_device import NativeDeviceSim

    sim = NativeDeviceSim(device_id, secret, {"relay_1": False, "power": 1.0})
    stop = asyncio.Event()
    async with httpx.AsyncClient(base_url=base, timeout=30) as client:

        async def pump() -> None:
            await sim.run_http(client, 0.05, stop)

        task = asyncio.create_task(pump())
        await asyncio.sleep(0.8)
        return "sim_started"


def e2e_checks(base: str, headers: dict[str, str], device_id: str, secret: str) -> dict[str, str]:
    results: dict[str, str] = {}
    relay = f"platform.devices.{device_id}.relay_1"
    power_tag = "power"
    # list + detail
    lst = httpx.get(f"{base}/api/platform/my/devices", headers=headers, timeout=30)
    results["device_list"] = "PASS" if lst.status_code == 200 and any(
        d["device_id"] == device_id for d in lst.json()) else "FAIL"
    view = httpx.get(f"{base}/api/platform/my/devices/{device_id}/view", headers=headers,
                     timeout=30)
    results["device_view"] = "PASS" if view.status_code == 200 else "FAIL"
    # telemetry
    for v in (1.2, 2.4, 3.1):
        sc = ingest(base, device_id, secret, {power_tag: v, "relay_1": False})
        if sc != 200:
            results["telemetry_ingest"] = f"FAIL http {sc}"
            break
    else:
        results["telemetry_ingest"] = "PASS"
    end = datetime.now(UTC)
    start = end - timedelta(hours=1)
    hist = httpx.get(
        f"{base}/api/platform/my/devices/{device_id}/telemetry/history",
        headers=headers,
        params={"parameter_key": power_tag,
                "start": start.isoformat(), "end": end.isoformat(), "limit": 100},
        timeout=30,
    )
    pts = len(hist.json().get("points", [])) if hist.status_code == 200 else 0
    results["telemetry_history"] = "PASS" if pts >= 1 else f"FAIL pts={pts}"
    bad_start = (end - timedelta(days=40)).isoformat()
    bad = httpx.get(
        f"{base}/api/platform/my/devices/{device_id}/telemetry/history",
        headers=headers,
        params={"parameter_key": power_tag, "start": bad_start, "end": end.isoformat()},
        timeout=30,
    )
    results["range_too_long"] = "PASS" if bad.status_code in (400, 422) else f"FAIL {bad.status_code}"
    # threshold + alarm
    thr = httpx.post(f"{base}/api/platform/my/devices/{device_id}/thresholds", headers=headers,
                     json={"parameter_key": power_tag, "condition_type": "upper",
                           "upper_bound": 2.0, "duration_s": 0, "severity": "major",
                           "description": "phase819"}, timeout=30)
    results["threshold_create"] = "PASS" if thr.status_code == 200 else "FAIL"
    ingest(base, device_id, secret, {power_tag: 9.0, "relay_1": False})
    import time
    time.sleep(0.6)
    alarms = httpx.get(f"{base}/api/alarms/unified?limit=20&active_only=true",
                       headers=headers, timeout=30)
    u = alarms.json().get("alarms", []) if alarms.status_code == 200 else []
    mine = [a for a in u if a.get("device_id") == device_id]
    results["alarm_raise"] = "PASS" if mine else "FAIL"
    if mine:
        aid = mine[0].get("source_alarm_id") or mine[0].get("alarm_id")
        ack = httpx.post(
            f"{base}/api/platform/my/devices/{device_id}/alarms/{aid}/acknowledge",
            headers=headers, timeout=30)
        results["alarm_ack"] = "PASS" if ack.status_code == 200 else "FAIL"
    # command via sim + control write
    try:
        run(_run_sim_short(base, device_id, secret, relay, headers))
        results["command_lifecycle"] = "PASS"
    except Exception as exc:
        results["command_lifecycle"] = f"FAIL {exc!s}"[:120]
    # isolation: wrong-user probe if HUB_USER2 set
    other = os.environ.get("HUB_USER2")
    if other and os.environ.get("HUB_PASSWORD2"):
        oheaders = _api(base, other, os.environ["HUB_PASSWORD2"])[1]
        denied = httpx.get(f"{base}/api/platform/my/devices/{device_id}/view", headers=oheaders,
                           timeout=30)
        results["tenant_isolation"] = "PASS" if denied.status_code in (403, 404) else "FAIL"
    else:
        results["tenant_isolation"] = "NOT TESTED"
    cmds = httpx.get(f"{base}/api/platform/my/devices/{device_id}/commands?limit=5",
                     headers=headers, timeout=30)
    results["commands_list"] = "PASS" if cmds.status_code == 200 else "FAIL"
    return results


async def _run_sim_short(base: str, device_id: str, secret: str, relay_tag: str,
                         headers: dict[str, str]) -> None:
    from simulators.native_device import NativeDeviceSim

    sim = NativeDeviceSim(device_id, secret, {"relay_1": False, "power": 2.0})
    stop = asyncio.Event()
    async with httpx.AsyncClient(base_url=base, timeout=30) as client:
        task = asyncio.create_task(sim.run_http(client, 0.05, stop))
        await asyncio.sleep(1.0)
        wr = httpx.post(f"{base}/api/control/write", headers=headers,
                        json={"tag": relay_tag, "value": True, "reason": "phase819"},
                        timeout=30)
        body = wr.json() if wr.status_code == 200 else {}
        if wr.status_code != 200 or body.get("result") != "applied":
            raise RuntimeError(f"write {wr.status_code} result={body.get('result')} "
                               f"{body.get('message', '')[:120]}")
        await asyncio.sleep(2.0)
        stop.set()
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError, Exception):
            await task


import contextlib


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=ROOT / ".phase85" / "phase819-fixture.json")
    p.add_argument("--embedded-db", type=Path, default=ROOT / ".phase85" / "db")
    p.add_argument("--provision-only", action="store_true")
    args = p.parse_args()
    base = os.environ.get("HUB_URL", "http://127.0.0.1:8010").rstrip("/")
    user = os.environ.get("HUB_USER", "")
    password = os.environ.get("HUB_PASSWORD", "")
    if not user or not password:
        print("Set HUB_USER and HUB_PASSWORD", file=sys.stderr)
        return 2
    run(_ensure_maker(args.embedded_db, user))
    access, headers = _api(base, user, password)
    summary = provision(base, headers)
    summary["access_via"] = "api"
    if args.provision_only:
        args.out.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(json.dumps(summary, indent=2))
        return 0
    secret_data = json.loads(
        (ROOT / ".phase85" / "phase819-device-secret.json").read_text(encoding="utf-8"))
    summary["e2e"] = e2e_checks(base, headers, summary["device_id"], secret_data["device_secret"])
    args.out.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    failed = [k for k, v in summary["e2e"].items() if v.startswith("FAIL")]
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())