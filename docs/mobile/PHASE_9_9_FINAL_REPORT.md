# Phase 9.9 — Mobile security and integration (final)

**Date:** 2026-12-19  
**Scope:** Secure Flutter push token storage, push-settings parity (Web + Flutter), backend verification tests — **no** hub restart, **no** FCM send, **no** Firebase credentials, **no** git mutations.

---

## Verdict: **PASS** (in-repo work complete)

Safe implementation and automated tests **PASS**. **Real-device FCM** and **Android install SAT** remain external (**BLOCKED** until Phase 9.8 prerequisites).

---

## 1. Initial findings (reconnaissance)

| Area | Finding |
|------|---------|
| Phase 9.8 | APK verified; **no device**; `push_token` in **SharedPreferences** (**security gap**); no `firebase_messaging` / `google-services.json` |
| Flutter | `PushRegistration` in `mobile/lib/core/push.dart`; sync on login in `app_state.dart` |
| Backend | `backend/api/push.py` — RBAC `self`, AES-GCM seal, prefs, delivery log; `NullPushProvider` when no `HUB_FCM_SERVER_KEY` |
| Web | No push prefs UI; inbox at `#/notifications` only |
| Tests | `tests/api/test_push_tokens.py` (integration); minimal `mobile/test/push_registration_test.dart` |

---

## 2. Implementation plan (executed)

1. Move FCM token + owner user id to **flutter_secure_storage**; migrate and delete legacy `push_token` pref.  
2. Bind tokens to `user_id` from `/api/auth/me`; **clear on logout** and on account switch before re-register.  
3. Handle **permission denied** and **`push_not_configured`** without logging secrets.  
4. Add **push settings** screens (Web + Flutter) using existing notification-preferences / push-tokens / push-deliveries APIs.  
5. Extend unit/integration tests; sync i18n to `mobile/assets/i18n/`.

---

## 3. Files changed

| File | Change |
|------|--------|
| `mobile/lib/core/push.dart` | Secure storage, migration, owner binding, clearLocal, permission flag |
| `mobile/lib/core/app_state.dart` | `userId` on sync; permission denial; logout uses `clearLocal` |
| `mobile/lib/screens/push_settings.dart` | **New** — prefs, devices, delivery log |
| `mobile/lib/screens/me.dart` | Link to push settings |
| `mobile/test/push_registration_test.dart` | Expanded unit tests (migration, switch, idempotency) |
| `app/js/push_settings.js` | **New** — Web push settings page |
| `app/js/main.js` | Route `#/push-settings` |
| `app/js/views.js` | Me → push settings link |
| `app/sw.js` | Cache v16 + `push_settings.js` |
| `app/i18n/en.json`, `fa.json` | `push_settings.*` keys |
| `mobile/assets/i18n/en.json`, `fa.json` | Synced copies |
| `tests/api/test_push_tokens.py` | Delivery log API redaction test |
| `tests/frontend/test_push_settings.py` | **New** — static API/route checks |

---

## 4. Security decisions

- **FCM tokens** only in secure storage keys `push.fcm_token` / `push.owner_user_id`; legacy plaintext pref removed after migration.  
- **No tokens in logs**; API payloads unchanged (server already omits sealed token in list endpoints).  
- **Account switch:** mismatching `owner_user_id` clears local material without uploading stale token to the new user.  
- **Logout:** `clearLocal` only (server tokens remain until revoke/FCM invalidation — same as before).  
- **Web:** cannot obtain FCM token without Firebase; UI documents mobile registration and manages **categories** only.  
- **Backend:** no authorization or encryption weakening; one additive integration test for delivery-log shape.

---

## 5. API compatibility

| Endpoint | Change |
|----------|--------|
| All `/api/platform/my/push-*` and `notification-preferences` | **Unchanged** |
| Request/response shapes | **Unchanged** |

---

## 6. Web / Flutter parity

| Capability | Web | Flutter |
|------------|-----|---------|
| Notification **categories** (5 keys) | `#/push-settings` | Me → Push notifications |
| Registered **devices** (metadata) | List from API | List from API |
| Recent **delivery log** | Last 10 rows | Last 10 rows |
| FCM **registration** | Hint only (no Firebase in repo) | `PushRegistration` ready for future `firebase_messaging` |

Hero dashboard/alarms/events/commands unchanged; same hub APIs as before.

---

## 7. Tests and results

| Suite | Type | Result | Notes |
|-------|------|--------|-------|
| `tests/api/test_push_tokens.py` | Integration (PostgreSQL) | **7 passed** | Includes new delivery-log redaction test |
| `tests/frontend/test_app.py` | Static i18n/CSP | **PASS** | All `push_settings.*` keys referenced |
| `tests/frontend/test_mobile.py` | i18n parity | **PASS** | mobile assets = app i18n |
| `tests/frontend/test_push_settings.py` | Static | **PASS** | |
| `mobile/test/push_registration_test.dart` | Unit (mock HTTP/store) | **NOT RUN** locally | `flutter` not on PATH this workstation; CI `mobile.yml` runs `flutter test` |

**Not claimed:** real FCM, Android emulator/device, or push delivery on `.phase85` hub (no `HUB_DATA_KEY` / `HUB_FCM_SERVER_KEY`).

---

## 8. Remaining external prerequisites

1. **Flutter SDK** on developer PATH (or CI only) to execute Dart unit tests locally.  
2. **ADB + device** for install/runtime SAT (Phase 9.8).  
3. **Staging Firebase** + `google-services.json` + `firebase_messaging` dependency (future commit when credentials exist).  
4. **`HUB_DATA_KEY`** and **`HUB_FCM_SERVER_KEY`** on hub for real token seal and send (staging).  
5. **Release keystore** in GitHub Actions for production-signed APK.

---

## 9. Risks

| Risk | Mitigation |
|------|------------|
| User upgrades app with legacy pref | One-time migration on first push access |
| Same FCM token, two hub users over time | Owner id check + clear on switch |
| Web users expect mobile push | Copy explains mobile registration |
| Local Dart tests not run on this PC | Rely on CI `mobile.yml` before release |

---

## 10. Recommended next major work package — **Phase 10.0 (device + staging FCM SAT)**

Operator-authorized: `adb install`, hero smoke, wire `firebase_messaging` when staging config is available, single approved test notification, verify delivery log — still no production send.

---

## Restrictions compliance

No hub restart, no DB migration, no FCM send, no real token registration against production, no git operations, no invented Firebase files.