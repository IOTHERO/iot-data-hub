# Phase 8.6 — Dependency and migration audit

## Committed baseline

- **HEAD:** `ee3b37e` on branch `platform`
- **Migrations on origin at HEAD:** through **0024** (0025/0026 exist only in working tree / untracked)

## Migration ordering

| Migration | Package | Purpose | Depends on |
|-----------|---------|---------|------------|
| `0025_telemetry_alarms_events` | **A** | Telemetry config, thresholds, alarms, events, dedup, state history | 0024 and prior |
| `0026_push_notifications` | **B** | `push_*` tables | 0025 (sequential apply only; no cross-FK) |

**Apply order:** `0001` → … → `0025` → `0026`.

**Rollback order:** `0026` down first, then `0025` (as in `tests/db/test_*_store.py`).

**Idempotency:** `hub.storage.migrate.migrate()` skips applied versions; not re-run on same DB after rollback without re-apply.

## Release A — runtime dependencies

```
Customer Web (hero.js, hero_telemetry.js)
    → /api/alarms/unified, /api/platform/my/*, telemetry history, SSE /api/platform/my/stream

Flutter Hero (mobile/lib/hero/*)
    → same APIs + HeroLiveBus SSE

backend/api/unified_alarms.py → hub unified alarm aggregation
backend/api/telemetry_hub.py  → Phase 7 telemetry history/thresholds
backend/telemetry_hub.py      → sample/status hooks → DB via hub/storage/telemetry_hub.py
backend/platform_live.py      → in-process bus for SSE (home.py)
backend/api/home.py           → SSE event types telemetry_alarm, platform_event, plant_alarm, command

Migration 0025                → telemetry_hub store tables
hub/storage/postgres.py       → .telemetry_hub store attachment
backend/services.py             → TelemetryHubService registration
backend/app.py                  → routers telemetry_hub, unified_alarms
```

**API compatibility:** Additive routes and SSE event types; legacy consumer APIs unchanged per Phase 8.1 contract docs.

## Release B — runtime dependencies

```
backend/api/push.py
    → hub/storage/push.py (0026 tables)
    → backend/push_delivery.py (PushDelivery worker)
    → HUB_DATA_KEY via backend.crypto.seal (purpose push_token)

Flutter push.dart → PUT /api/platform/my/push-tokens (authenticated)

Migration 0026 only for DB schema of B; no reference to telemetry_alarm rows.
```

**Deploy B without A:** hub-api starts if `app.py` includes push router and migrate reaches 0026; Hero endpoints absent if A code omitted.

**Deploy A without B:** omit push router + PushDelivery + `store.push`; skip migration 0026; Flutter/web ignore push.

## Shared files (category D) — both packages

| File | A needs | B needs | Split strategy |
|------|---------|---------|----------------|
| `backend/app.py` | telemetry_hub, unified_alarms routers | push router | Two hunks or combined commit |
| `backend/services.py` | telemetry_hub hooks | push start/stop | Two hunks or combined commit |
| `hub/storage/postgres.py` | `self.telemetry_hub` | `self.push` | Two hunks or combined commit |
| `tests/db/test_*_store.py` | 0025 in version list | 0026 in list + rollback | Update list per shipped migrations |
| `.env.example` | optional retention vars | `HUB_FCM_SERVER_KEY` | Safe combined |
| `mobile/lib/core/app_state.dart` | HeroLiveBus | PushRegistration sync | Review hunks |
| `mobile/assets/i18n/*.json` | `hero.*` keys | none extra | Ship with A (cmp gate in CI) |
| `requirements.lock` | if new deps for A/B | same | Run `lock.py` after install |

## Independent deployment verdict

| Scenario | Verdict |
|----------|---------|
| Single plant upgrade, one hub-api image | **Combined A+B recommended** (LOW risk) |
| Push delayed | **A-only** with selective revert of B hunks in shared files |
| Push-only hotfix on already-hero deploy | **B-only** commit on top of A |
| Split PRs for review | **Safe** with path-precise staging; **unsafe** with `git add -A` |

## Hub-api ↔ clients

| Client | A | B |
|--------|---|---|
| Customer Web | Hero routes, charts, SSE | Optional future Web Push (not in tree) |
| Flutter | `lib/hero/*` | `push.dart` registration only |
| Engineer `frontend/` | No hero requirement | No change |

No second backend; no new auth system.