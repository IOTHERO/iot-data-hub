# Phase 8.5 — Push E2E (API + provider)

**Code revision tested:** uncommitted working tree atop `ee3b37e`  
**Environment:** pytest + PostgreSQL test harness (not production)

## Automated tests (`tests/api/test_push_tokens.py`)

| Case | Status | Evidence |
|------|--------|----------|
| Register / refresh / revoke | **PASS** | `test_push_register_refresh_revoke` |
| Cross-account DELETE → 404 | **PASS** | `test_push_preferences_and_cross_user` |
| Preferences GET/PUT | **PASS** | same |
| Mock provider delivery + `sent` log | **PASS** | `test_push_delivery_with_mock_provider` |
| Null provider → `no_provider`, never `sent` | **PASS** | `test_null_provider_logs_no_provider_not_sent` |
| Dedupe key → single send | **PASS** | `test_delivery_dedupe_skips_second_send` (after worker dedupe guard) |
| Register without `HUB_DATA_KEY` | **PASS** | `test_register_requires_data_key` → error, no token stored |

Command:

```text
.venv\Scripts\python.exe -m pytest tests/api/test_push_tokens.py -q
```

**Result:** 6 passed (2026-12-17).

## Provider honesty

- `RecordingPushProvider` — test double only; used in tests.
- `NullPushProvider` — delivery log status `no_provider`; **never** `sent`.
- `FcmLegacyPushProvider` — only when `HUB_FCM_SERVER_KEY` is set in hub-api environment.

## Real FCM delivery

**NOT TESTED** — no approved `HUB_FCM_SERVER_KEY` or Firebase project in this audit environment.

## Flutter client (code review + unit)

| Item | Status | Evidence |
|------|--------|----------|
| No FCM server keys in app | **PASS** | `pubspec.yaml` unchanged for Firebase; `push.dart` only calls hub-api |
| Token upload uses bearer session | **PASS** | `api.call` with existing auth |
| Logout clears stored token | **PASS** | `app_state.dart` |
| Deep-link route parse | **PASS** | `mobile/test/push_registration_test.dart` |
| Permission / FCM token obtain | **NOT TESTED** | No `firebase_messaging`; emulator/device not run |
| Foreground/background/tap navigation | **NOT TESTED** | Requires FCM + device |

## Live hub-api (see `PHASE_8_5_LIVE_E2E.md`)

Push preferences + token `PUT`/`GET` via `scripts/phase83_e2e_api.py` against `http://127.0.0.1:8010` — **PASS**.