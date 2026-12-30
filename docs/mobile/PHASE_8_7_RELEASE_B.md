# Phase 8.7 — Release B (push notifications)

**Status:** **COMMITTED and pushed** on top of Release A.

## Commits

| Field | Value |
|-------|--------|
| SHA | `0a524bf9e83503d2a663d54f47b9395da6f1608a` |
| Parent | `a86d67f564b3c1d41d038c4b72227637f4d82752` (Release A) |
| Message | `feat(push): add secure push notification registration and delivery` |
| Files | 21 paths (see `git show 0a524bf --stat`) |

## Scope delivered

- Migration **0026** (`push_notifications`) after **0025**
- `backend/api/push.py`, `backend/push_delivery.py`, `hub/storage/push.py`
- Flutter `mobile/lib/core/push.dart`, app state hook, registration test
- `tests/api/test_push_tokens.py` (incl. `no_provider` ≠ successful delivery)
- `.env.example` FCM placeholder (no secrets)
- `scripts/phase83_e2e_api.py` push section

## Ordering

`0025_telemetry_alarms_events` → `0026_push_notifications` (verified in db migration tests after rollback fix in `tests/db/test_versions_store.py`).

## Local test evidence

`tests/api/test_push_tokens.py`: **6 passed** before initial push; behavior unchanged in fix commits except lint/import paths.