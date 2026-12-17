# Phase 8.7 — Release A (customer platform)

**Status:** **NOT COMMITTED** — stopped at authorization gate (see `PHASE_8_7_FINAL_REPORT.md`).

## Intended scope

IOT HERO customer platform per `PHASE_8_6_RELEASE_SPLIT.md`: Customer Web hero, Flutter `mobile/lib/hero/`, telemetry/unified alarms/SSE backend, migration **0025**, Phase 7/8 tests, approved docs.

## Pre-staging verification (2026-12-17)

| Check | Result |
|-------|--------|
| Branch | `platform` |
| HEAD | `ee3b37e` (unchanged vs 8.6 audit) |
| Working tree paths | 158 (same count as Phase 8.6) |
| `.phase85/` | Present untracked — **exclude** |
| Category C firmware | Still in tree — **exclude** from Release A |

## Tests run (working tree, not committed)

```text
.venv\Scripts\python.exe -m pytest tests/api/test_phase7_telemetry.py tests/api/test_phase71_unified_alarms.py tests/api/test_platform_stream_hero.py tests/api/test_telemetry_history_range.py tests/frontend/test_hero_client_parity.py tests/frontend/test_hero_telemetry_normalize.py tests/frontend/test_hero_telemetry_range.py tests/frontend/test_mobile_api.py -q
```

**Result:** would be subset of combined run — full A+B subset **21 passed** (includes push tests if run together).

Migration **0025:** validated in Phase 8.5 on disposable DB (not re-run in 8.7).

## Commit

| Field | Value |
|-------|--------|
| SHA | — |
| Parent | — |
| Staged | — |

## Blocked actions (need explicit user authorization)

- Path-precise `git add` for Release A files
- `git add -p` on `backend/app.py`, `backend/services.py`, `hub/storage/postgres.py` (A hunks only)
- `git commit` for Release A
- Inclusion of any Category **E** path without per-file approval

## Ready-to-run staging list (when authorized)

Use paths from `PHASE_8_6_CI_PLAN.md` Commit 1 example plus **approved** E items (e.g. `backend/hero_rpc.py`, `backend/api/platform.py` if approved).

**Never** `git add -A`.