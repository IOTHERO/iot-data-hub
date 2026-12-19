# Phase 8.4 — E2E results

## API helper

Script: `scripts/phase83_e2e_api.py` (extended with push preferences + token `PUT`).

```text
hub-sim --config-dir config --out .sim
hub-api --config-dir .sim/config --env-file .sim/sim.env --dev --embedded-db .sim/db
set HUB_URL=http://127.0.0.1:8000
set HUB_USER=<customer email>
set HUB_PASSWORD=<password>
.venv\Scripts\python.exe scripts\phase83_e2e_api.py
```

| Run on audit host | Result |
|-------------------|--------|
| Without `HUB_URL` / credentials | **NOT TESTED** (exit 2 by design) |
| With live hub + credentials | **NOT TESTED** (no credentials supplied) |

## 20-scenario matrix (UI vs API)

See `PHASE_8_3_E2E_VALIDATION.md` for scenario list. Phase 8.4 does **not** claim UI PASS without browser/emulator evidence.

| Layer | Status |
|-------|--------|
| API integration (pytest + optional script) | **PASS** subset — see Security/CI docs |
| Customer Web UI E2E | **NOT TESTED** |
| Flutter UI E2E | **NOT TESTED** |

## Cross-client parity

Static parity: `tests/frontend/test_hero_client_parity.py` — **PASS**.

Runtime comparison of Web vs Flutter on same account — **NOT TESTED**.