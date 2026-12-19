# Phase 8.7 — Final report (controlled release execution)

## Executive summary

Phase **8.7** completed: **Release A** and **Release B** are on `origin/platform`, with five follow-up commits for CI and missing backend/test wiring. **Integration HEAD:** `9567c611389064c1dadfd87a9185257eec58b111`.

- **Hero customer platform** and **push notifications** are **released in git** with migrations **0025** and **0026**.
- **GitHub Actions:** pytest matrix **PASS** on `9567c61`; **mobile** workflow **PASS** (Flutter 3.47.9, APK built). **loadtest** job **FAIL** on Windows pgserver — treat as **environment**, not release code.
- **Production deploy, FCM live delivery, full UI E2E, and iOS** are **not** part of this phase.

## Git and release

| Item | Value |
|------|--------|
| Release A | `a86d67f564b3c1d41d038c4b72227637f4d82752` (parent `ee3b37e`) |
| Release B | `0a524bf9e83503d2a663d54f47b9395da6f1608a` (parent `a86d67f`) |
| Integration HEAD | `9567c611389064c1dadfd87a9185257eec58b111` |
| Remote | `origin/platform` updated (`ee3b37e..9567c61`) |
| Force-push / history rewrite | **None** |

### Included (summary)

Hero web + Flutter, telemetry/unified alarms/SSE APIs, migrations 0025–0026, push API/delivery/store, approved Category E bundle, Phase 7/8 tests and docs, post-release: `mqtt_stack`, minimal `hub_relay`/`runtime`/`ingest`/`mqtt_ingest` for shipped APIs.

### Excluded (preserved in working tree)

Category **C** TiTi/ESP32 firmware and hardware docs, `.phase85/`, Phase 6 standalone modules (`test_phase6_mqtt.py`, netsec, spool, etc.) — ~83 paths still modified/untracked locally (2026-12-17).

## CI acceptance

| Workflow | Status | Evidence |
|----------|--------|----------|
| `ci.yml` lint + tests + package + docker | **PASS** | Run [49995631162](https://github.com/IOTHERO/iot-data-hub/actions/runs/49995631162), SHA `9567c61` |
| `ci.yml` loadtest | **FAIL** | Same run; pgserver `initdb` on Windows runner |
| `mobile.yml` | **PASS** | Run [49998499468](https://github.com/IOTHERO/iot-data-hub/actions/runs/49998499468), SHA `9567c61` |

## Security and database

| Topic | Status |
|-------|--------|
| Migration 0025 | **PASS** — shipped in Release A; db tests updated for rollback chain |
| Migration 0026 | **PASS** — shipped in Release B; ordering after 0025 |
| Push token storage | **PASS** — sealed tokens + hash; tests in `test_push_tokens.py` |
| Push authorization | **PASS** — RBAC via platform API; integration tests |
| Push deduplication / `no_provider` | **PASS** — tests assert `no_provider` is not reported as real delivery |
| Secrets in repo | **PASS** — no credentials committed; `.env.example` placeholders only |

## Remaining limitations

| Item | Status |
|------|--------|
| Real FCM delivery | **NOT TESTED** — no provider credentials in CI |
| Web / Flutter UI manual E2E | **NOT TESTED** |
| iOS build | **NOT TESTED** |
| loadtest on GHA Windows | **FAIL** — infrastructure; not blocking hero code matrix |
| Full production readiness | **CONDITIONAL** — code released; ops/FCM/UI SAT still required |

## Phase 8.7 checklist

- [x] Release A commit
- [x] Release B commit
- [x] Push `origin/platform`
- [x] Fresh `ci.yml` and `mobile.yml` on integration HEAD
- [x] Fix release-related CI failures (lint, analyze, tests, deps)
- [x] Documentation updated
- [ ] Phase 9 — **not started** (per stop condition)

Wait for further instructions before production deploy or hardware flashing.