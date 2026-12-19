# Phase 10.2 — Firebase & Android push integration

**Date:** 2026-12-19  
**Scope:** In-repository FCM wiring for TiTiSwitch / IOT HERO Flutter app  
**Overall push acceptance:** **NOT PASS** (no real device FCM receipt; hub send not authorized)

Evidence: `.phase85/phase102-evidence/summary.txt`

---

## Verdict

| Layer | Status |
|--------|--------|
| Flutter FCM integration (code) | **PASS** |
| Phase 9.9 secure token path preserved | **PASS** |
| Hub push APIs / contracts | **PASS** (unchanged; pytest **9/9**) |
| Flutter **49** unit/widget tests | **PASS** |
| `flutter analyze` | **PARTIAL** — **0 errors**, 62 info (Material deprecation on Flutter 3.50) |
| Release APK build (local) | **BLOCKED** — Gradle could not download Android Gradle Plugin **9.1.0** (network) |
| Runtime FCM / device SAT | **NOT TESTED** — requires `google-services.json`, device, hub secrets, authorized send |

---

## Toolchain versions (verified)

| Component | Version |
|-----------|---------|
| Flutter (local) | **3.50.0** / Dart **3.14.0** (`D:\Tools\flutter`) |
| Android Gradle Plugin | **9.1.0** (`mobile/android/settings.gradle.kts`) |
| Kotlin | **2.4.0** |
| Java | **17** |
| Google Services Gradle plugin | **4.4.2** (conditional) |
| `firebase_core` (resolved) | **3.15.2** |
| `firebase_messaging` (resolved) | **15.2.10** |
| `applicationId` | `ir.titiswitch.titiswitch` |

`mobile/pubspec.lock` updated after `flutter pub get` (local mirror `pub.flutter-io.cn` when `pub.dev` is unreachable).

---

## Implementation summary

### Dependencies (`mobile/pubspec.yaml`)

- Added `firebase_core: ^3.13.0`, `firebase_messaging: ^15.2.4` (resolved to 3.15.2 / 15.2.10).

### New / updated Dart modules

| File | Role |
|------|------|
| `lib/core/fcm.dart` | Firebase init, token get/refresh → `PushRegistration.registerToken`, foreground/background/opened handlers, logout `deleteToken`, dedupe by `messageId` / `dedupe_key` |
| `lib/core/fcm_message.dart` | Pure payload helpers (tested) |
| `lib/core/push_navigation.dart` | `rootNavKey` + `openPushRoute` for `/hero/*`, alarms, push settings |
| `lib/core/notify.dart` | `hubPush()` channel `hub_push` for foreground FCM |
| `lib/core/app_state.dart` | Permission → `FcmPush.afterPermission` / `startSession`; logout → `FcmPush.onLogout` |
| `lib/main.dart` | `FcmPush.bootstrap()`, `navigatorKey` |

**Preserved:** `PushRegistration` secure storage (`push.fcm_token`, `push.owner_user_id`), legacy migration, `push_not_configured`, preference APIs — **no second registration system**.

### Android

| File | Change |
|------|--------|
| `android/settings.gradle.kts` | `com.google.gms.google-services` **4.4.2** |
| `android/app/build.gradle.kts` | Apply Google Services **only if** `google-services.json` exists |
| `AndroidManifest.xml` | `POST_NOTIFICATIONS` |
| `google-services.json.example` | Operator template (placeholders only) |
| `android/.gitignore` | Ignore `app/google-services.json` |

### Backend

**No API or schema changes.** `FcmLegacyPushProvider` payload (`notification` + `data` + `route` in data) matches client handling.

### Docs

- `docs/mobile/FIREBASE_STAGING.md` — staging procedure  
- `mobile/README.md` — Firebase section  

---

## Changed files (10.2 push scope)

```
mobile/pubspec.yaml
mobile/pubspec.lock
mobile/lib/core/fcm.dart
mobile/lib/core/fcm_message.dart
mobile/lib/core/push_navigation.dart
mobile/lib/core/push.dart
mobile/lib/core/notify.dart
mobile/lib/core/app_state.dart
mobile/lib/main.dart
mobile/android/settings.gradle.kts
mobile/android/app/build.gradle.kts
mobile/android/app/src/main/AndroidManifest.xml
mobile/android/app/google-services.json.example
mobile/android/.gitignore
mobile/test/fcm_message_test.dart
mobile/README.md
docs/mobile/FIREBASE_STAGING.md
docs/mobile/PHASE_10_2_FINAL_REPORT.md
docs/mobile/PHASE_9_STATUS.md
```

Unrelated working-tree edits elsewhere were **not** touched.

---

## Automated verification

| Check | Status | Notes |
|-------|--------|-------|
| `flutter test` | **PASS** | **49/49** (+3 `fcm_message_test.dart`) |
| `push_registration_test.dart` | **PASS** | **7/7** |
| `flutter analyze` | **PARTIAL** | 0 errors |
| `pytest tests/api/test_push_tokens.py` | **PASS** | 7 tests |
| `pytest tests/frontend/test_push_settings.py` + `test_mobile.py` | **PASS** | 9 total |
| `flutter build apk --release` (no `google-services.json`) | **BLOCKED** | AGP download failure (local network) |
| Real FCM token on device | **NOT TESTED** | |
| Notification tap / deep link on device | **NOT TESTED** | |
| Hub `HUB_FCM_SERVER_KEY` send | **NOT TESTED** | Not authorized |

---

## Operator checklist (next acceptance)

1. **Staging Firebase** — Register Android app `ir.titiswitch.titiswitch`; download Console `google-services.json` → `mobile/android/app/google-services.json` (see `google-services.json.example`, `FIREBASE_STAGING.md`). **Do not** commit the real file.
2. **Build** — `flutter pub get` && `flutter build apk --release` (CI **mobile** workflow on GitHub when network allows).
3. **Device** — USB debugging; `adb devices`; authorized **`adb install -r`** of new APK (not the pre-10.2 `.phase85/phase92-apk` artifact).
4. **Hub staging** — Gitignored env (e.g. `.phase85/staging-push.env`) with `HUB_DATA_KEY` + `HUB_FCM_SERVER_KEY`; **authorized hub restart** on same `.phase85/db`; `HUB_CONTROL_ENABLED=false`.
5. **One staging notification** — Explicit approval only; confirm delivery log `sent` and notification open on device.

### Authorization gates (unchanged)

| Gate | Action |
|------|--------|
| **G1** | `adb install` |
| **G2** | Real `google-services.json` on build machine / CI secret |
| **G3** | Hub restart with FCM server key |
| **G4** | Send one staging push |
| **G5** | Git commit/push + green **mobile** CI for auditable APK |

---

## Restrictions compliance

No `adb install`, hub restart/env change, FCM send, Firebase console changes, secret print/generation, DB migration, control enable, git mutations, or production deploy.

**Overall push SAT remains blocked until G1–G4 complete on a physical device with a real staging notification.**