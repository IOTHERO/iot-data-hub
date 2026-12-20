# Phase 8.7 — Release A (customer platform)

**Status:** **COMMITTED and pushed** to `origin/platform`.

## Commits

| Field | Value |
|-------|--------|
| SHA | `a86d67f564b3c1d41d038c4b72227637f4d82752` |
| Parent | `ee3b37e` |
| Message | `feat(hero): release customer platform web and flutter` |
| Files | 130 paths (see `git show a86d67f --stat`) |

Post-release fix commits on `platform` (CI / missing deps, not part of the original two-release split):

| SHA | Purpose |
|-----|---------|
| `239249b` | Ruff + Flutter analyze |
| `fb9295e` | EOF newline in stream hero test |
| `bfe5592` | `tests/api/mqtt_stack.py` (decouple from excluded Phase 6 test module) |
| `e64561c` | `registry_bundle` + `_pending_outcomes` for shipped platform/telemetry APIs |
| `9567c61` | Hero MQTT attributes ingest + pentest route placeholders |

**Integration HEAD for CI evidence:** `9567c611389064c1dadfd87a9185257eec58b111`

## Scope delivered

- Customer Web IOT HERO (`app/js/hero*.js`, i18n, styles)
- Flutter suite (`mobile/lib/hero/`, tests, i18n)
- Backend: telemetry hub, unified alarms, SSE stream, platform extensions
- Migration **0025** (`telemetry_alarms_events`)
- Approved Category **E**: `backend/hero_rpc.py`, `backend/api/platform.py`, `hub/history.py`, `hub/maintenance.py`, `hub/models.py`, `tests/fixtures/telemetry_history_points.json`, `requirements.lock`
- Phase 7/8 tests and docs under `docs/mobile/` and `docs/backend/`

## Local test evidence (pre-push, working tree)

Release A+B subset: **25 passed** (hero + push API tests).

After `mqtt_stack` extraction and ingest wiring: Phase 7 telemetry + pentest spot checks **passed** locally before push.

## Exclusions (unchanged in working tree)

Category **C** firmware/hardware, `.phase85/`, Phase 6 standalone test modules, unrelated simulators — see `PHASE_8_7_FINAL_REPORT.md`.