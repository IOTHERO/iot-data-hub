# Package C1 — Android Release Build & FCM Staging Readiness

**Date:** 2026-12-19  
**Verdict:** **BLOCKED** (fresh APK + FCM SAT); **CONDITIONAL** (code, tests, procedures)  
**IOT HERO:** **NOT COMPLETE**

---

## Managerial summary

Release **APK cannot be built on this Windows host** today: Gradle must download Flutter engine Maven artifacts (`io.flutter:*_release:1.0.0-371f77202a…`) from `download.flutter.io`. **Google APIs return 403**; the China mirror **522**. That is an **environment/CDN** blocker, not missing app logic. **Firebase client code, push registration, and backend PushRouter are implemented and covered by automated tests** on the current tree.

**Staging FCM** remains **BLOCKED** on operator gates: no `google-services.json`, no `HUB_DATA_KEY` / `HUB_FCM_SERVER_KEY` env file, no hub restart (out of scope here), no USB device, no authorized install or live send.

**Recommended recovery for G-build:** use **GitHub Actions** workflow `mobile` (reachable Google/CDN) after an **authorized commit/push** of current `mobile/` Gradle fixes (**G5**), download artifact `titiswitch-flutter-apk`, verify SHA-256. **Local alternative:** HTTP proxy/VPN so `storage.googleapis.com/download.flutter.io` returns the engine POM/AAR.

---

## 1. Android release build recovery

### Toolchain (verified 2026-12-19)

| Component | Value |
|-----------|--------|
| Flutter | **3.50.0** stable (`D:\Tools\flutter`), Engine **371f77202a** |
| Dart | **3.14.0** |
| Android Gradle Plugin | **9.1.1** (`mobile/android/settings.gradle.kts`) |
| Kotlin (plugin) | **2.4.0** |
| Java (app) | **17** |
| `applicationId` | `ir.titiswitch.titiswitch` |
| App version (`pubspec.yaml`) | **1.0.0+1** |
| Release signing (`key.properties`) | **Absent** → release builds use **debug** signing |
| `google-services.json` | **Absent** (FCM native config not embedded in APK until **G2**) |

### Previous failure analysis

| Attempt | Symptom | Classification |
|---------|---------|----------------|
| AGP 9.1.0 | Flutter requires **≥ 9.1.1** | **Fixed** in tree |
| Plugin evaluation (`geolocator_android`) | Kotlin/Android plugin order | **Fixed** (Gradle Kotlin DSL defaults, `buildscript` mirrors, removed `evaluationDependsOn`) |
| `mergeReleaseArtProfile` | `Could not resolve io.flutter:armeabi_v7a_release:1.0.0-371f77202a…` | **Network/CDN** |
| Mirror `storage.flutter-io.cn` | HTTP **522** on engine POM | **Network/CDN** |
| `storage.googleapis.com` | HTTP **403** on engine POM | **Network/policy** |

`flutter precache --android` provides `flutter.jar` under `bin/cache/artifacts/engine/` but **does not** substitute Maven `io.flutter:*_release` artifacts Gradle resolves at build time. **`flutter build apk --offline`** is not available in Flutter 3.50.

### Build attempts this session

| Command | Exit | Notes |
|---------|------|--------|
| `FLUTTER_STORAGE_BASE_URL=storage.flutter-io.cn` + `flutter build apk --release` | **1** | **522** on engine POM (~71 s) |
| Default storage (googleapis) + same | **1** | **403** on `arm64_v8a_release` POM (~25 s) |

### Stale artifact (do not use as current)

| Field | Value |
|-------|--------|
| Path | `mobile/build/app/outputs/flutter-apk/app-release.apk` |
| Timestamp | **2026-12-15** 12:29 (local) |
| Size | **76,250,750** bytes |
| SHA-256 | `c1d3a3e486765f22c0803ba518fe4d05cc43853ea01785388634d40d632ff6e1` |
| Signing | **Debug** (no `key.properties`) — **not production** |
| Tree alignment | **Predates** Phase 10.2+ FCM / Gradle 9.1.1 fixes |

### Recovery paths (in priority order)

| # | Path | When to use | Operator action |
|---|------|-------------|-----------------|
| **1** | **CI — `.github/workflows/mobile.yml`** | Primary when local CDN blocked | Authorized **commit + push** to `platform` (or `workflow_dispatch`); download **titiswitch-flutter-apk**; record SHA-256, size, date (**G5**) |
| **2** | **Local VPN/proxy** | Dev machine with open `download.flutter.io` | Set system/Gradle proxy; `flutter build apk --release` with `PUB_HOSTED_URL` mirror if needed for **pub** only |
| **3** | **Aliyun mirrors** | AGP/plugins only (already in repo) | Insufficient alone for Flutter engine (**522**) |

**CI caveat:** workflow pins Flutter **3.47.9**; local is **3.50.0** with **AGP 9.1.1**. Before relying on CI, confirm the workflow still passes with unpushed `mobile/android/*` changes (may require bumping `flutter-version` in `mobile.yml` in a future authorized commit).

### Fresh APK status

**Not produced** in Package C1 on this machine. **G-build: BLOCKED** (external network).

---

## 2. Firebase staging readiness (code vs config)

### Client (`mobile/`)

| Item | Status | Evidence |
|------|--------|----------|
| `firebase_core` / `firebase_messaging` | **CODE** | `pubspec.yaml`; resolved in lockfile |
| `FcmPush`, token lifecycle, logout | **CODE** | `lib/core/fcm.dart`, `push.dart`, `app_state.dart` |
| Foreground / background / tap routing | **CODE** | `fcm_message.dart`, `push_navigation.dart` |
| Secure token storage | **CODE** | Keystore via existing push registration path |
| `POST_NOTIFICATIONS` | **CODE** | `AndroidManifest.xml` |
| Google Services Gradle plugin | **OFF** | Intentional until **G2** (`FIREBASE_STAGING.md`) |
| `google-services.json` | **BLOCKED** | File not present; example template only |

### Hub / backend

| Item | Status | Evidence |
|------|--------|----------|
| Push token + settings APIs | **PASS** | pytest (below) |
| `PushRouter` bus + plant alarms → enqueue | **CODE** | `backend/push_router.py`; needs **G3** restart on staging hub |
| Token sealing / per-user dedupe | **CODE** | `push_delivery.py`, `hub/storage/push.py` |
| `HUB_DATA_KEY` / `HUB_FCM_SERVER_KEY` | **BLOCKED** | No `.phase85/staging-push.env`; not set in repo env files |
| Real FCM HTTP to Google | **NOT TESTED** | No server key in environment |

---

## 3. G1–G5 staging acceptance checklist

| Gate | Criterion | Status | Evidence / action |
|------|-----------|--------|-------------------|
| **G-build** | Fresh `flutter build apk --release` exit **0** + SHA-256 recorded | **BLOCKED** | CDN 403/522; use CI or VPN (above) |
| **G1** | USB device + authorized install | **BLOCKED** | `adb devices`: **empty** (`D:\Android\Sdk\platform-tools\adb.exe` works; not on default PATH) |
| **G2** | Valid `mobile/android/app/google-services.json` + enable Google Services plugin per `FIREBASE_STAGING.md` | **BLOCKED** | File missing |
| **G3** | `.phase85/staging-push.env` with `HUB_DATA_KEY`, `HUB_FCM_SERVER_KEY`; DB backup; **authorized hub restart** | **BLOCKED** | Env file missing; restart not executed (mission boundary) |
| **G4** | One **authorized** staging notification; device receipt + delivery log **`sent`** | **BLOCKED** | Requires G1–G3 + operator approval |
| **G5** | CI **mobile** workflow success on current tree after authorized push | **NOT RUN** | Local changes not pushed (git boundary); workflow Flutter **3.47.9** vs local **3.50.0** |

### Executable sequence (operator)

1. **G-build** — CI artifact or local build after network fix; verify:
   ```powershell
   Get-FileHash mobile\build\app\outputs\flutter-apk\app-release.apk -Algorithm SHA256
   ```
2. **G2** — Place staging JSON; uncomment/add plugin lines in `settings.gradle.kts` and `app/build.gradle.kts`; rebuild.
3. **G1** — `adb install -r app-release.apk` (explicit approval).
4. **G3** — Create `.phase85/staging-push.env` (secrets outside git); backup `.phase85/db`; restart hub with env file.
5. **G4** — Trigger one alarm/push path; confirm Me → push settings + API delivery history `sent`.
6. **G5** — Confirm GitHub Actions `mobile` job green; store run URL + artifact hash in tracker.

---

## 4. Regression evidence (Package C1 scope)

| Check | Command | Result | When |
|-------|---------|--------|------|
| Flutter FCM unit tests | `flutter test test/push_registration_test.dart test/fcm_message_test.dart` | **10/10 PASS** | 2026-12-19 |
| Backend push + settings | `pytest tests/api/test_push_router.py tests/api/test_push_tokens.py tests/frontend/test_push_settings.py -q` | **13/13 PASS** | 2026-12-19 |
| Full quick gate | `scripts/check.py --quick --offline` | **PASS** (Package D0) | Not re-run (no backend changes in C1) |

**In progress (do not interfere):** full `pytest -m integration` and full `pytest -x` runs started earlier — see `.phase85/regression-integration.log` / terminal output when complete.

---

## 5. Reproducible build commands (local)

```powershell
$env:PUB_HOSTED_URL='https://pub.flutter-io.cn'
# Use ONLY if mirror serves engine; else omit and use VPN:
# $env:FLUTTER_STORAGE_BASE_URL='https://storage.flutter-io.cn'
Set-Location "d:\Peyman Project\1405\Yaser Mahdiyan - IOT\0. OPC Server\mobile"
D:\Tools\flutter\bin\flutter.bat pub get
D:\Tools\flutter\bin\flutter.bat build apk --release
```

---

## 6. Recommended next package

After **G-build** via CI or VPN: execute **G2 → G1 → G3 → G4** as a single staging SAT window, then update `PHASE_9_STATUS.md` and acceptance report with device + `sent` evidence. Until then, continue **Package C** customer web/SSE gaps (alarm ack browser SAT) in parallel with operator-gated mobile work.

**Do not declare IOT HERO complete.**

---

## 7. Phase 16 — Software implementation readiness (2026-12-20)

**Policy:** Device install and live FCM **deferred** to execution stage.

| Item | P16 status |
|------|------------|
| FCM client source | **IMPLEMENTED AND VERIFIED** (`flutter test` 49/49) |
| PushRouter / API | **IMPLEMENTED AND VERIFIED** (pytest) |
| G1–G4 / G-build | **DEFERRED** → `PHASE_16_DEFERRED_EXECUTION_REGISTER.md` EXEC-07–11 |
| Implementation verdict | **READY** for later EXEC — not physical acceptance |