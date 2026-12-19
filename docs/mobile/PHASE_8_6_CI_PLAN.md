# Phase 8.6 — CI preparation plan

**Do not run** remote workflows until commits are **authorized**, **pushed**, and SHA recorded.

Previous runs (e.g. `49983964274` on `56f6a467`) are **invalid** for the current working tree.

## Workflows in repository

| Workflow | Trigger | Purpose |
|----------|---------|---------|
| `.github/workflows/ci.yml` | PR/push `main`/`master`, `workflow_dispatch` | Ruff, bandit, pip-audit, `pytest` (Windows + Ubuntu), optional loadtest |
| `.github/workflows/mobile.yml` | push `main`/`master`/`platform`, paths `mobile/**`, `app/i18n/**`, `workflow_dispatch` | Flutter **3.47.9**: i18n `cmp`, analyze, test, APK |
| `.github/workflows/android.yml` | (WebView shell) | Separate from Flutter `mobile/` |

**Note:** Hero CI for Flutter is **`mobile.yml`**, not full-repo `ci.yml` alone.

## After authorized push — record

1. Commit SHA(s)
2. `gh run list --workflow=ci.yml --limit 3`
3. `gh run list --workflow=mobile.yml --limit 3`
4. URLs + conclusions → `PHASE_8_6_CI_RESULTS` appendix (user may add post-push)

## Plan — Release A (customer platform)

### Backend / DB

```text
python -m pip install -e ".[dev]"
python scripts/lock.py --check
python -m hub.validate_config --config-dir config
python -m pytest -q tests/api/test_phase7_telemetry.py tests/api/test_phase71_unified_alarms.py tests/api/test_platform_stream_hero.py tests/api/test_telemetry_history_range.py
python -m pytest -q tests/db/test_accounts_store.py tests/db/test_phase71_retention.py
python -m pytest -q tests/frontend/test_hero_client_parity.py tests/frontend/test_hero_telemetry_range.py tests/frontend/test_hero_telemetry_normalize.py tests/frontend/test_mobile_api.py
```

Optional full gate (includes unrelated tests if whole tree pushed):

```text
python scripts/check.py
```

### Customer Web (static)

Covered indirectly by `tests/frontend/*`; no separate npm build.

### Migrations

Confirm `0025` in migrate output on empty DB; rollback `0025` on disposable DB only (see Phase 8.5 procedure).

## Plan — Release B (push)

```text
python -m pytest -q tests/api/test_push_tokens.py
python -m pytest -q tests/db/test_accounts_store.py
```

Live script (dev hub, not production):

```text
python -m backend.server --config-dir config --env-file <dev.env> --dev --embedded-db <dir> --port 8010
set HUB_URL=...
set HUB_USER=...
set HUB_PASSWORD=...
python scripts/phase83_e2e_api.py
```

Use `hub.runtime.run()` for Windows async DB utilities (not bare `asyncio.run`).

## Plan — Flutter + APK

Workflow commands (mirror `mobile.yml`):

```text
cd mobile
cmp ../app/i18n/fa.json assets/i18n/fa.json && cmp ../app/i18n/en.json assets/i18n/en.json
flutter pub get
flutter analyze
flutter test
flutter build apk --release
```

Local Windows: requires Flutter **3.47.9** on PATH; audit host had **NOT TESTED**.

## Plan — Combined A+B (recommended)

1. `ci.yml` full `pytest` on PR to `platform` or `master`
2. `mobile.yml` on push (paths must include `mobile/**` and `app/i18n/**`)
3. Manual: embedded-db migrate log shows `0026_push_notifications`

## Suggested commit commands (user runs when authorized)

**Do not execute in Phase 8.6.**

### Commit 1 — Release A only (example paths)

```text
git add app/js/hero.js app/js/hero_telemetry.js app/js/main.js app/js/views.js app/css/app.css app/i18n/ mobile/lib/hero/ mobile/test/hero_*.dart mobile/lib/core/api.dart mobile/lib/core/app_state.dart mobile/lib/screens/me.dart mobile/lib/main.dart db/migrations/0025_* db/migrations/down/0025_* backend/api/telemetry_hub.py backend/api/unified_alarms.py backend/api/home.py backend/telemetry_hub.py backend/unified_alarms.py backend/platform_live.py hub/storage/telemetry_hub.py hub/telemetry_outcomes.py hub/legacy_threshold.py hub/hero_params.py tests/api/test_phase7_telemetry.py tests/api/test_phase71_unified_alarms.py tests/api/test_platform_stream_hero.py tests/api/test_telemetry_history_range.py tests/frontend/test_hero_*.py tests/db/test_phase71_retention.py docs/mobile/PHASE_8*.md docs/backend/
git add -p backend/app.py backend/services.py hub/storage/postgres.py backend/settings.py hub/history.py hub/maintenance.py
git status
git commit -m "IOT HERO Phase 8: customer web, Flutter hero, telemetry and alarms"
```

(`git add -p` for shared files — **manual** hunk review.)

### Commit 2 — Release B only (example paths)

```text
git add db/migrations/0026_* backend/api/push.py backend/push_delivery.py hub/storage/push.py tests/api/test_push_tokens.py mobile/lib/core/push.dart mobile/test/push_registration_test.dart mobile/lib/screens/add_device.dart scripts/phase83_e2e_api.py .env.example docs/mobile/PHASE_8_4_* docs/mobile/PHASE_8_5_*
git add -p backend/app.py backend/services.py hub/storage/postgres.py mobile/lib/core/app_state.dart tests/db/test_*_store.py
git commit -m "Push notifications: migration 0026, API, and Flutter registration"
```

### Push + CI

```text
git push -u origin platform
gh workflow run ci.yml
gh workflow run mobile.yml
gh run watch <run-id> --exit-status
```