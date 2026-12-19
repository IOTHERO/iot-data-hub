# Phase 8.15 — Flutter dependency recovery and customer UI acceptance preparation

**Date:** 2026-12-17  
**Branch:** `platform` @ `f9284b349b831875de4fe9aa19dbf361b5412531`  
**Hub:** `http://127.0.0.1:8010` — **not** restarted; health **ok**  
**Database:** `.phase85/db` — **not** modified  
**Git:** No commit/push; **88** unrelated porcelain entries preserved.

---

## 1. Safety audit (Step 1)

| Check | Result |
|-------|--------|
| Hub health | **PASS** |
| Hub / DB touched | **No** |

---

## 2. Flutter environment (Step 2)

Explicit SDK paths used (global PATH not required).

| Item | Value |
|------|--------|
| `flutter.bat` | `D:\Tools\flutter\bin\flutter.bat` |
| Flutter | **3.50.0** (stable) |
| Dart | **3.14.0** |
| Android SDK | `D:\Android\Sdk` (36.0.0); licenses **accepted** |
| JDK | `D:\Tools\jdk-17` (OpenJDK **17.0.13**) |
| `flutter doctor` | **PASS** Android/Chrome; Visual Studio missing (Windows desktop only) |
| Proxy env (`HTTP_PROXY`, `HTTPS_PROXY`, `PUB_HOSTED_URL`, …) | **All unset** |
| Pub cache | `D:\Tools\pub-cache` (contains `hosted/pub.dev` and `hosted/pub.flutter-io.cn` artifacts) |

---

## 3. pub.dev diagnosis (Step 3)

### Symptoms (Phase 8.14 / 8.15)

`dart pub get` reported `meta doesn't exist (authorization failed)` and “Insufficient permissions to the resource at https://pub.dev”.

### Root cause classification

| Hypothesis | Result |
|------------|--------|
| HTTP **401/403** from pub.dev | **YES** — primary |
| Proxy authentication | **No** — proxy vars unset |
| DNS failure | **No** — host resolves; TLS completes |
| TLS / cert failure | **No** |
| Flutter misconfiguration | **No** — `PUB_HOSTED_URL` unset; doctor network **ok** for google/flutter hosts |
| Package-cache permissions | **No** — offline get succeeded |
| Dart pub token mis-set | **No** — no `AppData\Roaming\dart` credentials path |

**Evidence:**

```text
Invoke-WebRequest https://pub.dev/api/packages/meta → HTTP 403 Forbidden
pub_log: HTTP response 403 Forbidden for GET https://pub.dev/api/packages/meta (and others)
```

Pub maps **403** on package metadata to solver text **“authorization failed”** — this is **not** proof of a bad `dart pub token`; it is **blocked HTTP access to pub.dev** from this network.

### Resolution (within phase boundaries)

| Command | Result |
|---------|--------|
| `dart pub get` (online) | **FAIL** — exit **69**, 403 on pub.dev |
| `dart pub get --offline` | **PASS** — resolved from existing cache (`meta` 1.19.0, etc.) |

**Not done (per boundaries):** unknown mirrors, TLS disable, cache delete, version bumps to bypass errors.

**Ops note:** Restoring online `pub get` requires network access to **pub.dev** (VPN/policy) or an **organization-approved** `PUB_HOSTED_URL` mirror — not configured here.

---

## 4. Flutter validation (Step 4)

Working directory: `mobile/`

```powershell
cd mobile
& "D:\Tools\flutter\bin\dart.bat" pub get --offline
& "D:\Tools\flutter\bin\flutter.bat" analyze
& "D:\Tools\flutter\bin\flutter.bat" test
& "D:\Tools\flutter\bin\flutter.bat" build apk --debug
```

| Step | Classification | Result |
|------|----------------|--------|
| `pub get --offline` | **PASS** | Dependencies resolved |
| `flutter analyze` | **FAIL** (info-only) | **57** `deprecated_member_use` (Flutter **3.50** `material.dart` → `material_ui`); exit **1**, no errors |
| `flutter test` | **PASS** | **All tests passed!** (**40** tests, ~64 s) |
| `build apk --debug` | **FAIL** | Gradle: `com.android.application` **9.1.0** plugin not resolved from Google/Maven (network/repository access) |

### Comparison to CI (`mobile.yml` @ `9567c61`)

| | GHA | This workstation |
|---|-----|------------------|
| Flutter | **3.47.9** (workflow pin) | **3.50.0** |
| pub.dev | Reachable | **403** online / **offline** workaround |
| analyze + test + APK | **PASS** | test **PASS**; analyze info drift; APK **FAIL** |

---

## 5. Customer Web acceptance (Step 5)

| Item | Classification |
|------|----------------|
| Cursor browser MCP on `#/login` | **BLOCKED** — document title only; **0** interactive refs |
| Manual SAT checklist | **PASS** (prep) — `PHASE_8_15_WEB_MANUAL_SAT.md` |
| Interactive UI SAT executed | **NOT TESTED** |

Use Chrome/Edge at `http://127.0.0.1:8010/app/` with authorized disposable account.

---

## 6. Android readiness (Step 6)

| Check | Result |
|-------|--------|
| `adb.exe` | `D:\Android\Sdk\platform-tools\adb.exe` **1.0.41** |
| `adb devices` | **Empty** — **NOT TESTED** on device/emulator |
| Debug APK artifact | **Not produced** (Gradle failure) |

`PHASE_8_14_FLUTTER_ANDROID_SAT.md` remains valid once APK build works and a device is attached.

---

## 7. FCM and production blockers

| Blocker | Status |
|---------|--------|
| Real FCM delivery | **NOT TESTED** |
| Manual Customer Web SAT | **NOT TESTED** |
| Online pub.dev + Google Maven for fresh deps/APK | **BLOCKED** (HTTP 403 / plugin resolve) |
| Production deployment | **NOT DONE** |

---

## 8. Phase 8.15 summary

| Dimension | Status |
|-----------|--------|
| pub.dev root cause identified | **PASS** (HTTP **403**, not app bug) |
| Offline dependency resolution | **PASS** |
| `flutter test` | **PASS** (40) |
| `flutter analyze` | **CONDITIONAL** (info deprecations on 3.50) |
| Debug APK | **FAIL** (Gradle plugin download) |
| Web UI SAT | **NOT TESTED** (manual checklist ready) |
| Device SAT | **NOT TESTED** |
| **Overall** | **CONDITIONAL** |

---

*Phase 8.15 complete. No git commits.*