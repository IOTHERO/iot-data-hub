# Phase 8.5 — Live API E2E

## Setup (disposable dev only)

```text
# .phase85/e2e.env (no secrets; signup flag did not apply to already-running process — user created via store)
HUB_SIGNUP_ENABLED=true
HUB_EMAIL_VERIFICATION=off
HUB_PUBLIC_URL=http://127.0.0.1:8010/app

.venv\Scripts\python.exe -m backend.server --config-dir config --env-file .phase85\e2e.env --dev --embedded-db .phase85\db --port 8010
```

Migration log confirmed: `0025_telemetry_alarms_events` → `0026_push_notifications`.

Customer account `e2e85@example.com` created in embedded DB (verified, personal org) using `hub.runtime.run()` — **not** production data.

## `scripts/phase83_e2e_api.py`

```text
set HUB_URL=http://127.0.0.1:8010
set HUB_USER=e2e85@example.com
set HUB_PASSWORD=Correct-Horse-42
.venv\Scripts\python.exe scripts\phase83_e2e_api.py
```

| Check | Result |
|-------|--------|
| Login API | **PASS** |
| Shared account `/me` | **PASS** |
| Device list API | **PASS** |
| Unified alarms read | **PASS** |
| Events list | **PASS** |
| Push preferences | **PASS** |
| Push token register (`PUT`) | **PASS** |
| Push token list | **PASS** |

Exit code: **0** (2026-12-17).

## Not exercised on live hub

- `hub-sim` field devices (drivers warn offline — expected without simulators)
- Relay writes (`HUB_CONTROL_ENABLED=false` in dev log)
- SSE disconnect manual test
- UI browsers / Flutter emulator

## 20-scenario UI matrix

See `PHASE_8_3_E2E_VALIDATION.md`. **All UI rows remain NOT TESTED** in this phase unless manually executed — API helper success does **not** imply UI PASS.