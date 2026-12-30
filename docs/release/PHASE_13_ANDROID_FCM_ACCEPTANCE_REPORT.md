# Phase 13 — Android / FCM Acceptance Report

**Date:** 2026-12-20  
**Baseline SHA:** `22ca775514304b836ef3cad6e78c8e40d954d803` (code); HEAD docs `15c114e` (clean tree)  
**Verdict:** **BLOCKED** — software verified; **G1–G4** need Firebase JSON, staging secrets, hub restart, device; **G5 DONE** on `22ca775`.

---

## 1. Source verification (current tree)

| Item | Status | Evidence |
|------|--------|----------|
| Package ID | `ir.titiswitch.titiswitch` | `mobile/android/app/build.gradle.kts` |
| Version | `1.0.0+1` | `mobile/pubspec.yaml` |
| FCM entry | `FcmPush.bootstrap()` / `startSession` | `mobile/lib/main.dart`, `app_state.dart` |
| Token API | `PushRegistration` + secure store | `push.dart`, `test/push_registration_test.dart` |
| PushRouter → PushDelivery | Live bus + plant alarms | `backend/push_router.py`, `test_push_router.py` |
| Gradle release sign | `key.properties` or **debug** fallback | `build.gradle.kts` L55–58 |
| Google Services plugin | **Off** until JSON present | `settings.gradle.kts` comment; conditional apply in `build.gradle.kts` |

Historical Phase 10–12 reports aligned with source; not used as sole proof.

---

## 2. Build and signing

### 2.1 Phase 12 CI artifact (reproducible path)

| Field | Value |
|-------|--------|
| Workflow | `mobile.yml` run [50508829450](https://github.com/IOTHERO/iot-data-hub/actions/runs/50508829450) |
| Source SHA | `22ca775514304b836ef3cad6e78c8e40d954d803` |
| Flutter (CI) | **3.47.9** |
| Result | analyze + test + `flutter build apk --release` **success** |
| SHA-256 | `ded9978f1360086ce8b5ff19f3b50394f8448b51f4d6f55f888c162c78fc9ab5` |
| Signing | **Debug** (no `ANDROID_KEYSTORE_*` Actions secrets) |

**Not a production release.** Stale `.phase85/phase92-apk` (**INVALID**) must not be used.

### 2.2 Local G-build (2026-12-20)

| Attempt | Result |
|---------|--------|
| `flutter build apk --release` | Started on host; prior blocker was Flutter engine CDN **403/522** — **CI supersedes** for fresh APK |

### 2.3 Production release signing (procedure only)

1. Create release keystore **offline** (operator); never commit `.jks` / `key.properties`.  
2. Local: `mobile/android/key.properties` per `mobile/README.md`.  
3. CI: GitHub Actions secrets `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD` per `mobile.yml`.  
4. Record certificate fingerprint + APK SHA-256 in tracker after first signed build.

**Status:** **BLOCKED** — no credentials supplied in Phase 13.

---

## 3. Firebase configuration

| Check | Result |
|-------|--------|
| `google-services.json` on disk | **Absent** |
| Example template | Present (`google-services.json.example`) |
| Gradle plugin enabled | **No** |
| Runtime without Firebase | `FcmPush` degrades gracefully (tests cover registration path) |

**G2:** **BLOCKED** — operator steps in `docs/mobile/FIREBASE_STAGING.md`.

---

## 4. Notification routing (code trace)

```
Live bus / plant alarm → PushRouter._on_bus / on_plant_alarm
  → user_ids_for_platform_device / scope permission
  → PushDelivery.enqueue (category, title, body, data, dedupe_key)
  → FCM provider (requires HUB_FCM_SERVER_KEY)
  → delivery row → status sent/failed
  → device: FcmPush → local notification / route (push_navigation whitelist)
```

| Source | PushRouter handler | Category |
|--------|-------------------|----------|
| Security alerts | `_security_alert` | `security` |
| Telemetry alarms | `_telemetry_alarm` | `telemetry_alarm` |
| Platform events | `_platform_event` | `platform_event` |
| Applied command | `_command_write` | `command` |
| Plant alarms | `on_plant_alarm` | `plant_alarm` |

Tenant isolation: recipient lists from **store.accounts** per device/scope only.

**Regression (local):** `pytest` push_router + push_tokens — **25 passed** (2026-12-20).  
**Flutter:** **49/49** passed.

---

## 5. Gates G1–G5

| Gate | Status | Evidence / blocker |
|------|--------|-------------------|
| **G-build** | **PARTIAL** | CI APK @ `22ca775` SHA above; local CDN historically blocked |
| **G1** | **BLOCKED** | `adb devices` **empty** (2026-12-20) |
| **G2** | **BLOCKED** | No `google-services.json` |
| **G3** | **BLOCKED** | No `.phase85/staging-push.env`; **hub restart not authorized** |
| **G4** | **BLOCKED** | No send authorized; requires G2+G3+G1 |
| **G5** | **DONE** | Mobile CI **success** @ `22ca775` (run 50508829450) |

Foreground/background/terminated SAT: **NOT TESTED** (no device + no live FCM).

---

## 6. Phase 13 automated tests

| Command | Exit | Result |
|---------|------|--------|
| `flutter test` | 0 | **49** passed |
| `pytest` push_router, push_tokens, ACL sample | 0 | **25** passed |

---

## 7. Operator actions to unblock

1. Place staging `google-services.json` + enable Gradle plugin (G2).  
2. Create `.phase85/staging-push.env` with `HUB_DATA_KEY`, `HUB_FCM_SERVER_KEY`; backup DB; **authorize hub restart** (G3).  
3. Connect Android device; install CI APK or fresh G-build (G1).  
4. **Authorize** one staging alarm → verify delivery **`sent`** + notification (G4).

---

## 8. Conclusion

Android/FCM **implementation ACCEPTED at code/CI level**; **device and live push BLOCKED**. Product remains **NOT ACCEPTED**.

**Phase 15:** P15 re-ran `flutter test` **49/49**; gates G1–G4 unchanged **BLOCKED**. Consolidated in `PHASE_15_MASTER_FINAL_ACCEPTANCE_REPORT.md` §7.

**Phase 16:** Software **IMPLEMENTATION READY**; G1–G4 reclassified **DEFERRED EXEC** (`PHASE_16_DEFERRED_EXECUTION_REGISTER.md`). Not physically accepted.