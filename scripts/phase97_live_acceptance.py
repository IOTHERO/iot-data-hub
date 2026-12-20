#!/usr/bin/env python3
"""Phase 9.7 live API + SSE evidence (no secrets in stdout)."""

from __future__ import annotations

import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
DEVICE = "dx4laimefmzpbo6vwwvkp"
OUT = ROOT / ".phase85" / "phase97-evidence"


def _login(base: str, user: str, password: str) -> tuple[int, dict[str, str] | None]:
    r = httpx.post(f"{base}/api/auth/login", json={"username": user, "password": password},
                   timeout=30)
    if r.status_code != 200:
        return r.status_code, None
    return 200, {"Authorization": f"Bearer {r.json()['access_token']}"}


def _ingest(base: str, power: float) -> int:
    data = json.loads((ROOT / ".phase85" / "phase819-device-secret.json").read_text(encoding="utf-8"))
    secret = data["device_secret"]
    r = httpx.post(
        f"{base}/ingest/v1/devices/{DEVICE}/telemetry",
        headers={"Authorization": f"Bearer {secret}"},
        json={"ts": datetime.now(UTC).isoformat(), "values": {"power": power, "relay_1": False}},
        timeout=30,
    )
    return r.status_code


def sse_probe(base: str, headers: dict[str, str]) -> dict:
    """Read SSE while ingesting; keep-alives prove the connection (not replay)."""
    import threading

    seen: list[dict[str, object]] = []
    t0 = time.monotonic()
    status: dict[str, int] = {}
    timeout = httpx.Timeout(connect=15.0, read=20.0, write=15.0, pool=15.0)

    def reader() -> None:
        with httpx.stream("GET", f"{base}/api/platform/my/stream", headers=headers,
                          timeout=timeout) as s:
            status["http"] = s.status_code
            if s.status_code != 200:
                return
            for line in s.iter_lines():
                elapsed = round(time.monotonic() - t0, 2)
                if line.startswith(":"):
                    seen.append({"t_s": elapsed, "kind": "keep-alive"})
                elif line.startswith("event:"):
                    seen.append({"t_s": elapsed, "kind": "event", "name": line[6:].strip()})
                if len(seen) >= 12 or time.monotonic() - t0 > 25:
                    break

    th = threading.Thread(target=reader, daemon=True)
    th.start()
    time.sleep(1.5)
    ingest_http = _ingest(base, 8.88)
    th.join(timeout=30)
    kinds = {x.get("name") for x in seen if x.get("kind") == "event"}
    return {
        "http": status.get("http", 0),
        "ingest_http": ingest_http,
        "frames": seen,
        "keep_alive_seen": any(x.get("kind") == "keep-alive" for x in seen),
        "live_samples_event": "samples" in kinds,
        "note": "SSE is live hints only; disconnect may miss events (no replay guarantee).",
    }


def main() -> int:
    base = os.environ.get("HUB_URL", "http://127.0.0.1:8010").rstrip("/")
    user = os.environ.get("HUB_USER", "")
    pwd = os.environ.get("HUB_PASSWORD", "")
    user2 = os.environ.get("HUB_USER2", "")
    pwd2 = os.environ.get("HUB_PASSWORD2", "")
    OUT.mkdir(parents=True, exist_ok=True)
    report: dict[str, object] = {"base": base, "utc": datetime.now(UTC).isoformat()}
    h1s, h1 = _login(base, user, pwd)
    report["login_primary"] = h1s
    if not h1:
        (OUT / "phase97-api-sse.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        return 1
    assert h1 is not None
    devs = httpx.get(f"{base}/api/platform/my/devices", headers=h1, timeout=30)
    lst = devs.json() if devs.status_code == 200 else []
    report["devices"] = {"http": devs.status_code, "count": len(lst),
                         "has_e2e": any(d.get("device_id") == DEVICE for d in lst)}
    iso_http = None
    if user2 and pwd2:
        _s, h2 = _login(base, user2, pwd2)
        if h2:
            v = httpx.get(f"{base}/api/platform/my/devices/{DEVICE}/view", headers=h2, timeout=30)
            iso_http = v.status_code
    report["tenant_isolation_view_http"] = iso_http
    wr = httpx.post(f"{base}/api/control/write", headers=h1,
                    json={"tag": f"platform.devices.{DEVICE}.relay_1", "value": True,
                          "reason": "phase97-probe"}, timeout=30)
    report["control_probe"] = wr.json().get("result") if wr.status_code == 200 else wr.status_code
    report["sse_telemetry"] = sse_probe(base, h1)
    (OUT / "phase97-api-sse.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "base"}, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
