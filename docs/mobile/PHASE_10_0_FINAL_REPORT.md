# Phase 10.0 — Android, Firebase and push E2E readiness

**Date:** 2026-12-19  
**Continues from:** Phase 9.9 (secure push storage + push-settings UI)  
**Hub:** PID **27480** on **8010** (not restarted)  
**Restrictions honored:** No APK install, no FCM send, no hub/DB changes, no git mutations, no credential exposure.

---

## Verdict: **BLOCKED** for end-to-end push acceptance

**PASS:** Phase 9.9 code verified locally; Flutter **46** tests **PASS** on `D:\Tools\flutter`; Python push/integration tests **PASS**.  
**BLOCKED:** No Android device; no Firebase client config; hub `HUB_DATA_KEY` / `HUB_FCM_SERVER_KEY` unset; CI green only for **pre–9.9** commit; on-disk APK is **debug-signed** and **predates** 9.9.

Evidence: `.phase85/phase100-evidence/summary.txt`

---

## 1. Phase 9.9 verification

| Check | Status | Notes |
|-------|--------|-------|
| Report vs tree | **PASS** | `PHASE_9_9_FINAL_REPORT.md` matches modified `push.dart`, `app_state.dart`, `push_settings.js`, i18n, tests |
| Secure storage keys | **PASS** | `push.fcm_token`, `push.owner_user_id`; legacy `push_token` pref migrated/removed |
| Account binding | **PASS** | `syncStored(..., userId: me['user_id'])`; owner mismatch clears local |
| Logout | **PASS** | `PushRegistration.clearLocal(store)` |
| Permission denied | **PASS** | `onPermissionDenied` + flag; no register without Notify.ask |
| Untracked/new files | **PASS** | `app/js/push_settings.js`, `mobile/lib/screens/push_settings.dart`, `tests/frontend/test_push_settings.py`, `PHASE_9_9_FINAL_REPORT.md` present locally |

**Local fix (10.0):** `mobile/test/push_registration_test.dart` — `final _token = 'f' * 64` (Dart 3.14 rejected `const` string multiply); required for Flutter test compile.

---

## 2. Flutter SDK, analyze and tests

| Item | Status | Result |
|------|--------|--------|
| SDK path | **PASS** | `D:\Tools\flutter\bin\flutter.bat` — **Flutter 3.50.0**, Dart **3.14.0** |
| `flutter pub get` | **PASS** | |
| `flutter analyze` | **PARTIAL** | **0 errors** after test fix; **58 info** (`material.dart` deprecation on Flutter 3.50 — pre-existing across app) |
| `flutter test test/push_registration_test.dart` | **PASS** | **7/7** (migration, clearLocal, account switch, idempotency, push_not_configured) |
| `flutter test` (full) | **PASS** | **46/46** |
| `flutter build apk --release` | **NOT TESTED** | Not run (phase boundary; prior 9.x noted local AGP pain) |

Log: run on workstation 2026-12-19; full suite ~20 s.

---

## 3. CI workflow (mobile.yml)

| Item | Status | Notes |
|------|--------|-------|
| Latest **successful** run | **PASS** (historical) | **49998499468**, `workflow_dispatch`, **2026-12-17**, conclusion **success** |
| Commit built | | **`9567c611389064c1dadfd87a9185257eec58b111`** |
| Flutter on CI | | **3.47.9** (workflow pin) |
| Includes Phase 9.9 changes | **FAIL** for current tree | Local `platform` branch has **uncommitted** 9.9/10.0 edits; **no** CI run after those changes |
| Claim “CI PASS for 9.9” | **NOT TESTED** | Requires push + new `mobile.yml` run |

---

## 4. Android readiness

| Check | Status | Notes |
|-------|--------|-------|
| `ANDROID_HOME` | **PASS** | `D:\Android\Sdk` |
| ADB | **PASS** | `platform-tools\adb.exe` v1.0.41 |
| `adb devices` | **BLOCKED** | **0** devices |
| Emulator | **BLOCKED** | `emulator.exe` not installed |
| APK on disk | **PASS** | `.phase85/phase92-apk/app-release.apk` |
| APK SHA-256 | **PASS** | `36aaa93a…cc3dc` (unchanged vs 9.2/9.8) |
| Package / version | **PASS** | `ir.titiswitch.titiswitch` **1.0.0** / **1** |
| APK signing | **PARTIAL** | **Android Debug** cert (CI without `ANDROID_KEYSTORE_*`) |
| Release-signed APK producible | **BLOCKED** | No `android/key.properties`; no keystore in repo; CI secrets not available locally |
| APK install SAT | **BLOCKED** | No device; install **not authorized** |
| Package vs Firebase | **N/A** | No `google-services.json` to compare |

---

## 5. Firebase / FCM prerequisites

| Item | Status | Notes |
|------|--------|-------|
| `firebase_messaging` in `pubspec.yaml` | **BLOCKED** | **Not declared** |
| `google-services.json` | **BLOCKED** | **Absent** under `mobile/android/` |
| Firebase Gradle plugin | **BLOCKED** | Not wired |
| Android `POST_NOTIFICATIONS` | **PARTIAL** | Local notifications path exists; FCM path not implemented |
| Client token acquisition | **BLOCKED** | `PushRegistration.registerToken` ready; no FCM SDK hookup |
| `HUB_FCM_SERVER_KEY` (running hub env) | **BLOCKED** | **Unset** on workstation |
| `HUB_DATA_KEY` (running hub env) | **BLOCKED** | **Unset** — registration returns `push_not_configured` |
| Backend provider | **PASS** (code) | `NullPushProvider` when no key; tests cover `no_provider` |
| Staging Firebase project | **BLOCKED** | Not invented; operator must supply |

---

## 6. Backend and client integration (automated)

| Check | Status | Evidence |
|-------|--------|----------|
| Token register / revoke / prefs | **PASS** | `tests/api/test_push_tokens.py` **7 passed** |
| Cross-user revoke 404 | **PASS** | Same suite |
| Delivery log redaction | **PASS** | No `payload`/token in API rows |
| Null provider logging | **PASS** | `no_provider` status |
| Web push settings routes | **PASS** | `tests/frontend/test_push_settings.py` |
| i18n parity mobile/app | **PASS** | `tests/frontend/test_mobile.py` |
| Live hub token register | **NOT TESTED** | No real token; `HUB_DATA_KEY` unset |
| Web/Flutter prefs UI vs 8010 | **NOT TESTED** | Browser/device SAT out of scope this phase |

---

## 7. E2E acceptance sequence (prepared)

| Step | Description | Status |
|------|-------------|--------|
| E1 | Install APK on device | **BLOCKED** — device + operator `adb install` authorization |
| E2 | Login to `.phase85` hub `http://<host>:8010` | **NOT TESTED** |
| E3 | Notification permission | **NOT TESTED** |
| E4 | FCM token → `PUT /api/platform/my/push-tokens` | **BLOCKED** — FCM SDK + `HUB_DATA_KEY` |
| E5 | Verify token `user_id` ownership (API/DB read-only) | **NOT TESTED** |
| E6 | Change prefs (Web or Flutter push settings) | **PARTIAL** — UI exists; live **NOT TESTED** |
| E7 | One staging FCM send | **BLOCKED** — operator + `HUB_FCM_SERVER_KEY` + authorization |
| E8 | Receive and tap notification | **BLOCKED** |
| E9 | Logout; local secure clear; optional server revoke | **PARTIAL** — unit tests **PASS**; device **NOT TESTED** |

**Suggested order when unblocked:** install (auth) → login → grant permission → confirm token row (API) → toggle `telemetry_alarm` off/on → approved staging send → verify delivery log → logout → confirm local keys cleared.

---

## 8. Required authorizations (exact)

1. **USB device or emulator** with Google Play services.  
2. **`adb install -r`** on `.phase85/phase92-apk` or a **new CI APK** built from 9.9+ tree.  
3. **Staging `google-services.json`** + `firebase_messaging` wiring (no repo commit of secrets without policy).  
4. **Hub process env:** `HUB_DATA_KEY` (32-byte) and staging **`HUB_FCM_SERVER_KEY`** on the **running** 8010 instance (requires operator config change — **not** done here per no-restart rule).  
5. **One approved test notification** to a test account only.  
6. **GitHub `workflow_dispatch`** on `mobile` after merge/commit of 9.9 for a **fresh CI PASS** claim.

---

## 9. Risks

| Risk | Note |
|------|------|
| Old APK on disk | Does not include 9.9 secure storage or push settings — rebuild after CI |
| Debug-signed APK | Not suitable for Play in-place updates |
| Flutter 3.50 vs CI 3.47.9 | Minor SDK skew; pin CI when merging |
| Hub without `HUB_DATA_KEY` | Any live token register fails until env set |

---

## 10. Recommended next package — **Phase 10.1 (authorized device + staging FCM SAT)**

Operator-authorized install, login, permission, token register against hub with secrets configured (may require **hub env reload** with operator approval), one staging notification, delivery-log verification. Still no production send.

---

## Restrictions compliance

No hub restart, no migrations, no `.phase85/db` changes, no control enable, no FCM send, no APK install, no real token register, no Firebase project changes, no git operations.