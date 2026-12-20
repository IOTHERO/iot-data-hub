# Phase 8.5 — Release audit

**Audit date:** 2026-12-17  
**Git base commit (last committed):** `ee3b37e` — *Show the hub version under each panel…*  
**Working tree:** large uncommitted delta (Phase 8 + platform/firmware work). **No commit or push performed** (awaiting explicit authorization).

## 1. Phase 8.4 push delta (intended release slice)

| Path | Role |
|------|------|
| `db/migrations/0026_push_notifications.sql` | Push tables |
| `db/migrations/down/0026_push_notifications.sql` | Rollback |
| `hub/storage/push.py` | Store |
| `backend/api/push.py` | REST API |
| `backend/push_delivery.py` | Provider + queue (dedupe race fix in 8.5) |
| `backend/app.py`, `backend/services.py` | Router + `PushDelivery` lifecycle |
| `hub/storage/postgres.py` | `store.push` |
| `.env.example` | `HUB_FCM_SERVER_KEY` placeholder |
| `mobile/lib/core/push.dart` | Client registration |
| `mobile/lib/core/app_state.dart` | Sync on login / clear on logout |
| `mobile/lib/screens/add_device.dart` | `context.mounted` analyze fix |
| `mobile/test/push_registration_test.dart` | Deep-link parse unit test |
| `tests/api/test_push_tokens.py` | API + delivery tests (6 cases) |
| `tests/db/test_*_store.py` | Migration list / rollback includes `0026` |
| `scripts/phase83_e2e_api.py` | Push preferences + token `PUT` |
| `docs/mobile/PHASE_8_4_*.md`, `PHASE_8_STATUS.md` | Phase 8.4 docs |

## 2. Broader IOT HERO Phase 8.0–8.3 (same working tree, not yet on `origin`)

Untracked or modified hero-related assets include:

- **Customer web:** `app/js/hero.js`, `app/js/hero_telemetry.js`, hero routes in `main.js` / `views.js`, `app/i18n/*`, `app/css/app.css`
- **Flutter hero:** `mobile/lib/hero/*`, `me.dart`, `main.dart`, hero tests under `mobile/test/hero_*`
- **Backend:** `backend/platform_live.py`, `telemetry_hub.py`, `unified_alarms.py`, `api/telemetry_hub.py`, `api/unified_alarms.py`, SSE extensions in `api/home.py`, migrations `0025_*`
- **Tests:** `tests/api/test_platform_stream_hero.py`, `test_telemetry_history_range.py`, `test_phase7*.py`, `tests/frontend/test_hero_*.py`, `tests/frontend/test_mobile_api.py`
- **Docs:** `docs/mobile/PHASE_8_*` (8.0–8.4)

## 3. Unrelated changes in the same working tree (review before any single “release” commit)

These are **not** required for IOT HERO push/hero closure but appear modified/untracked:

- `firmware/TiTiInput8/**`, `firmware/TiTiRelay8/**`, `firmware/esp32-hub/**`
- `simulators/factory_board.py`, `native_device.py`, `titi_relay8.py`, `esp_hub.py`
- `hub/spool.py`, `hub/firmware_sign.py`, `hub/provision.py`, large `hub/models.py` / driver edits
- `docs/hardware/**`, `docs/fa/platform/**`, product JSON templates
- Various platform/MQTT/phase6 tests under `tests/hub/`, `tests/api/test_phase6_*`

**Recommendation:** split into at least two commits/PRs: (A) IOT HERO Phase 8 customer stack, (B) firmware/platform deltas — unless product intent is one combined release.

## 4. Proposed release commit contents (when authorized)

**Minimum Phase 8.4 + 8.5 push closure:** section 1 files + Phase 8.5 docs + dedupe fix in `push_delivery.py`.

**Full IOT HERO Phase 8 customer experience:** section 1 + section 2 (exclude section 3 unless explicitly included).

## 5. Commands after authorization

```text
git add <paths from chosen scope>
git status
git commit -m "Phase 8: IOT HERO push backend, hero clients, and validation"
git push -u origin <branch>
gh workflow run mobile.yml
gh run list --workflow=mobile.yml --limit 1
```

Record the **new** workflow run URL and SHA in `PHASE_8_5_CI_RESULTS.md`. Do **not** treat run [49983964274](https://github.com/IOTHERO/iot-data-hub/actions/runs/49983964274) (`56f6a467`) as evidence for this working tree.

## 6. Local-only artifacts (do not commit)

- `.phase85/db` — disposable embedded PostgreSQL used for live API E2E (migration `0026` applied, rollback verified)
- `.phase85/e2e.env` — dev flags (no secrets)