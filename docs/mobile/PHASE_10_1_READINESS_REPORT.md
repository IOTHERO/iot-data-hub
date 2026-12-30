# Phase 10.1 — Android and staging FCM acceptance preparation

**Date:** 2026-12-19  
**Continues from:** Phase 10.0  
**Hub:** PID **27480** on **8010** (not restarted or reconfigured)  
**Restrictions honored:** No APK install, no FCM send, no hub env change, no git mutations, no secrets printed.

---

## Verdict: **BLOCKED** at installation and FCM send gates

Safe preparation **PASS**. E2E acceptance remains **BLOCKED** until: physical device, Firebase client artifacts, hub `HUB_FCM_SERVER_KEY` (requires **authorized hub restart** with new env), and separate install/send approvals.

Evidence: `.phase85/phase101-evidence/prep-summary.txt`

---

## 1. Repository and code verification

### Phase 9.9 / 10.0 in-scope changes (push acceptance)

| Area | Files |
|------|--------|
| Flutter secure push | `mobile/lib/core/push.dart`, `mobile/lib/core/app_state.dart` |
| Flutter push UI | `mobile/lib/screens/push_settings.dart` (untracked), `mobile/lib/screens/me.dart` |
| Flutter tests | `mobile/test/push_registration_test.dart` |
| Customer Web push UI | `app/js/push_settings.js` (untracked), `app/js/main.js`, `app/js/views.js`, `app/sw.js` |
| i18n | `app/i18n/en.json`, `fa.json` + `mobile/assets/i18n/` copies |
| Backend tests | `tests/api/test_push_tokens.py`, `tests/frontend/test_push_settings.py` (untracked) |
| Docs | `docs/mobile/PHASE_9_9_FINAL_REPORT.md`, `PHASE_10_0_FINAL_REPORT.md`, phase status |

### Unrelated working-tree modifications (preserve; **not** part of 10.1 push scope)

Large dirty tree includes **firmware** (TiTiInput8/Relay8, esp32-hub), **hub/** simulators/tests, **docs/hardware**, platform JSON, drivers, etc. **Do not mix** these with push SAT commits without explicit review.

**Git:** No commit/push/stash/reset/clean performed (per instructions). Branch `platform` tracks `origin/platform` with local modifications only.

### Flutter verification (2026-12-19, `D:\Tools\flutter`)

| Check | Status | Result |
|-------|--------|--------|
| SDK | **PASS** | Flutter **3.50.0**, Dart **3.14.0** |
| `flutter test` | **PASS** | **46/46** |
| `push_registration_test.dart` | **PASS** | **7/7** (migration, account switch, idempotency, permission flag) |
| `flutter analyze` | **PARTIAL** | **0 errors**; **58 info** (Material deprecation on 3.50, project-wide) |

---

## 2. Android device readiness

| Check | Status | Notes |
|-------|--------|-------|
| SDK | **PASS** | `D:\Android\Sdk` (`ANDROID_HOME`) |
| ADB | **PASS** | `D:\Android\Sdk\platform-tools\adb.exe` v1.0.41 |
| Physical devices | **BLOCKED** | `adb devices` → **empty** |
| Emulators | **BLOCKED** | `emulator.exe` not present under SDK |
| **Operator setup** | **Required** | Enable **USB debugging** on a test phone **or** install Android Emulator + system image with **Google Play**; run `adb devices` until one device shows `device` |

### APK verification (existing artifact — predates 9.9)

| Property | Value |
|----------|--------|
| Path | `.phase85/phase92-apk/app-release.apk` |
| Size | 79,050,198 bytes |
| Package | `ir.titiswitch.titiswitch` |
| versionName / versionCode | **1.0.0** / **1** |
| minSdk / targetSdk | **24** / **36** |
| Signing | **Android Debug** (staging/lab only) |
| `android/key.properties` | **Absent** — release keystore not configured locally |

### Prepared install command (do **not** run without explicit approval)

```text
D:\Android\Sdk\platform-tools\adb.exe install -r "d:\Peyman Project\1405\Yaser Mahdiyan - IOT\0. OPC Server\.phase85\phase92-apk\app-release.apk"
```

**Authorization gate G1:** Operator approves `adb install` on a connected device.

**Note:** CI/local APK built from commit `9567c61` does **not** include Phase 9.9 secure storage or push settings. For SAT, prefer a **new APK** from current tree after CI build (separate authorization).

---

## 3. Firebase staging preparation

### Current repo state

| Requirement | Status | Expected location / action |
|-------------|--------|----------------------------|
| `firebase_messaging` dependency | **BLOCKED** | Add to `mobile/pubspec.yaml` when staging project exists |
| `google-services.json` | **BLOCKED** | **`mobile/android/app/google-services.json`** — from Firebase Console (staging app `ir.titiswitch.titiswitch`); **gitignore**; do not commit production file |
| Google Services Gradle plugin | **BLOCKED** | `mobile/android/settings.gradle.kts` — add `com.google.gms.google-services` + apply in `app/build.gradle.kts` |
| Firebase project identity | **BLOCKED** | Must match `package_name` in `google-services.json` ↔ `applicationId` |
| `POST_NOTIFICATIONS` | **PARTIAL** | Not in checked-in `AndroidManifest.xml`; `flutter_local_notifications` + FCM typically merge permission; verify after adding `firebase_messaging` |
| Notification channels | **PARTIAL** | Local security channel in `mobile/lib/core/notify.dart`; FCM may need default/high-priority channel when implemented |
| Token → hub | **PASS** (code path) | `PushRegistration.registerToken()` → `PUT /api/platform/my/push-tokens` (awaits FCM token source) |
| Token rotation | **PARTIAL** | Re-call `registerToken` on FCM refresh; idempotent upsert on server |

**Do not** generate fake `google-services.json` or alter production Firebase.

**Authorization gate G2:** Operator supplies staging Firebase project + downloads official `google-services.json` + staging server key for hub.

---

## 4. Hub staging configuration (inspection only)

### How secrets are loaded

| Secret | Mechanism |
|--------|-----------|
| `HUB_DATA_KEY` | `backend/settings.py` → `Settings.data_key`; env + `--env-file`; in **`--dev`**, falls back to JWT secret if unset |
| `HUB_FCM_SERVER_KEY` | Read at runtime in `backend/push_delivery.py` → `build_push_provider()` from **`os.environ`** (not persisted in Settings model) |

### Running hub (Phase 9.6)

| Item | Value |
|------|--------|
| Command pattern | `python -m backend.server --config-dir config --env-file .phase85\e2e.env --dev --embedded-db .phase85\db --port 8010` |
| Current `.phase85/e2e.env` | **Only** signup/public URL flags — **no** `HUB_DATA_KEY` or `HUB_FCM_SERVER_KEY` lines |
| Effect | **Dev** mode may still seal push tokens using **dev JWT secret**; **FCM send** uses `NullPushProvider` until `HUB_FCM_SERVER_KEY` is in the **process environment** |

### Secure staging procedure (operator — **not executed** in 10.1)

1. Create **gitignored** file e.g. `.phase85/staging-push.env` (never commit) with:
   - `HUB_DATA_KEY=` — **≥ 32** random characters (dedicated staging key; store in password safe).
   - `HUB_FCM_SERVER_KEY=` — **staging** Firebase **legacy** server key (or plan HTTP v1 migration separately).
2. **Merge** with existing vars: copy non-secret lines from `.phase85/e2e.env`; keep `HUB_CONTROL_ENABLED=false`.
3. **Stop / start** hub with **additional** `--env-file .phase85/staging-push.env` on **same** `.phase85/db` (requires **explicit authorization** — violates 10.1 “no restart” if done now).
4. Verify (no secrets logged): `PUT /api/platform/my/push-tokens` returns **200** with test token in pytest/isolated account; delivery log shows `no_provider` until FCM key present, then `sent` only after **G4**.

**Authorization gate G3:** Operator approves hub **restart** with new env file(s).

**Shell note:** Interactive shell may show `HUB_DATA_KEY` unset while the **running** process was started with `--dev` (in-memory JWT fallback).

---

## 5. E2E acceptance matrix (10 steps)

| # | Step | Readiness | Blocker / gate |
|---|------|-----------|----------------|
| 1 | APK installation | **BLOCKED** | No device; **G1** |
| 2 | App login | **PARTIAL** | Hub up; disposable account on `.phase85/db`; APK may lack 9.9 UX until rebuild |
| 3 | Notification permission | **BLOCKED** | Needs device + app install |
| 4 | FCM token generation | **BLOCKED** | No `firebase_messaging` / `google-services.json`; **G2** |
| 5 | Secure token storage | **PASS** (code) | 9.9 Keystore keys; **NOT TESTED** on device |
| 6 | Backend token registration | **PARTIAL** | API + tests **PASS**; live register **NOT TESTED** (no real token); dev `data_key` likely OK |
| 7 | Push preference changes | **PARTIAL** | Web/Flutter UI **PASS** in code; live **NOT TESTED** |
| 8 | One staging notification | **BLOCKED** | No `HUB_FCM_SERVER_KEY` in process; **G3** + **G4** |
| 9 | Reception / interaction | **BLOCKED** | Depends on 4, 8 |
| 10 | Logout / token cleanup | **PARTIAL** | Unit tests **PASS**; device **NOT TESTED** |

---

## 6. Authorization gates (summary)

| Gate | Action | Who |
|------|--------|-----|
| **G1** | `adb install -r` … `app-release.apk` (or newer CI APK) | Operator |
| **G2** | Provide staging `google-services.json` + implement `firebase_messaging` wiring (future commit) | Operator / dev |
| **G3** | Hub restart with `.phase85/staging-push.env` (`HUB_DATA_KEY`, `HUB_FCM_SERVER_KEY`) | Operator |
| **G4** | Send **one** staging FCM to test account | Operator |
| **G5** | `workflow_dispatch` mobile CI after merging 9.9+ for auditable green build | Operator |

---

## 7. Recommended controlled sequence (when gates open)

1. Connect device → **G1** install (prefer APK from post-9.9 CI build).  
2. Open app → hub URL `http://<PC-LAN-IP>:8010` (USB `adb reverse tcp:8010 tcp:8010` optional).  
3. Login test user (avoid login spam / 429).  
4. Grant notifications.  
5. After **G2** code+config: confirm FCM token registered via push settings → device list (metadata only).  
6. Toggle `telemetry_alarm` off in push settings; confirm API.  
7. After **G3–G4**: trigger one staging alarm or admin test enqueue; confirm delivery log row `sent`.  
8. Logout → confirm local secure keys cleared (device inspection / re-login behavior).

---

## 8. Operator actions checklist

- [ ] Attach Android 8+ device with USB debugging **or** create emulator with Play Store.  
- [ ] Confirm `adb devices` shows one `device`.  
- [ ] Approve **G1** install command above (or newer APK path).  
- [ ] Create **staging** Firebase Android app (`ir.titiswitch.titiswitch`); download `google-services.json`.  
- [ ] Store staging FCM server key; prepare `.phase85/staging-push.env`.  
- [ ] Approve **G3** hub restart with merged env files (same `.phase85/db`).  
- [ ] Approve **G4** single test notification.  
- [ ] Optional: trigger CI **mobile** workflow on branch containing 9.9.

---

## Restrictions compliance

No hub restart, install, FCM send, real token register, Firebase console changes, DB changes, control enable, or git mutations.