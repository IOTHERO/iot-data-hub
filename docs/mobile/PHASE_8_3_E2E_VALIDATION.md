# Phase 8.3 — E2E validation (20 scenarios)

## Automation

| Tool | Scope |
|------|--------|
| `scripts/phase83_e2e_api.py` | Login, devices, unified alarms, events when `HUB_URL` + credentials set |
| pytest integration | Telemetry, SSE bus, history range |
| Flutter/Web UI | Manual |

## Twenty-scenario matrix

| # | Scenario | Result | Evidence |
|---|----------|--------|----------|
| 1 | Login Web | **NOT TESTED** | Requires browser + running hub |
| 2 | Login Flutter | **NOT TESTED** | Requires emulator |
| 3 | Shared account/RBAC | **CONDITIONAL** | `/api/auth/me` via script when hub up |
| 4 | Device list consistency | **CONDITIONAL** | API list; UI not compared |
| 5 | Device detail | **NOT TESTED** | |
| 6 | Rename propagation | **NOT TESTED** | |
| 7 | Hub registry | **NOT TESTED** | |
| 8 | Relay from Flutter | **NOT TESTED** | |
| 9 | Relay from Web | **NOT TESTED** | |
| 10 | Relay state both clients | **NOT TESTED** | |
| 11 | Telemetry consistency | **CONDITIONAL** | Same history API contract |
| 12 | Chart consistency | **NOT TESTED** | Visual |
| 13 | Custom date range | **PASS** | Shared validation tests + implementation |
| 14 | Alarm creation/visibility | **CONDITIONAL** | `test_platform_stream_hero` |
| 15 | Ack from Web | **NOT TESTED** | |
| 16 | Ack from Flutter | **NOT TESTED** | |
| 17 | Event sync | **CONDITIONAL** | SSE `platform_event` + API list |
| 18 | Command lifecycle | **CONDITIONAL** | SSE `command` event exists |
| 19 | SSE interrupt/recover | **NOT TESTED** | Manual network drop |
| 20 | Session expiration | **NOT TESTED** | |

## How to run API subset

```text
hub-sim --config-dir config --out .sim
hub-api --config-dir .sim/config --env-file .sim/sim.env --dev --embedded-db .sim/db
set HUB_URL=http://127.0.0.1:8000
set HUB_USER=...
set HUB_PASSWORD=...
python scripts/phase83_e2e_api.py
```

Update this table with PASS/FAIL when executed.