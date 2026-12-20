# Phase 8.16 — Customer Web SAT and offline Android build assessment

**Date:** 2026-12-17  
**Branch:** `platform` @ `f9284b349b831875de4fe9aa19dbf361b5412531`  
**Hub:** `http://127.0.0.1:8010` — **not** restarted; `/api/health` → **ok**  
**Database:** `.phase85/db` (0026) — **not** modified  
**Git:** No commit/push; **91** unrelated porcelain paths preserved.

---

## Evidence categories (kept separate)

| # | Category | Phase 8.16 result |
|---|----------|-------------------|
| 1 | Automated unit tests (Flutter) | **PASS** — 40 tests |
| 2 | Static analysis (Flutter) | **PASS** (errors) / **info** (57 deprecations) |
| 3 | API integration (live 8010) | **PASS** — `phase83` 8/8 |
| 4 | Static frontend tests | **PASS** — hero/app subset 9 tests |
| 5 | Browser UI SAT | **NOT TESTED** (automation blocked; manual not executed) |
| 6 | Android debug APK build | **BLOCKED** — missing AGP **9.1.0** offline |
| 7 | Physical Android device SAT | **NOT TESTED** — no `adb` devices |
| 8 | Real FCM delivery | **NOT TESTED** |

---

## A. Customer Web SAT

### Infrastructure reviewed

| Item | Finding |
|------|---------|
| Manual checklist | `PHASE_8_15_WEB_MANUAL_SAT.md` |
| Routes | Hash router in `app/js/main.js`; hero in `app/js/hero.js` |
| Login | `app/js/views.js` — `POST /api/auth/login` on submit |
| Playwright / Cypress | **Not** in repo (optional note only in `PHASE_8_1_CROSS_PLATFORM_TESTS.md`) |
| `tests/frontend/` | Static/parity only — **not** browser E2E |

### Browser automation (Cursor MCP + CDP)

| Check | Result |
|-------|--------|
| URL | `http://127.0.0.1:8010/app/#/login` — title **TiTiSwitch** |
| Accessibility snapshot | **0** interactive refs |
| CDP after 5 s wait | `#app` innerHTML length **0**; **0** inputs (module script listed but UI did not mount) |
| CDP `fetch` | `/app/js/main.js` **200**; `/api/health` **ok** |

**Conclusion:** Embedded automation browser **does not execute** the customer SPA sufficiently for login or hero flows. This is an **environment/tooling blocker**, not proof the app is broken in Chrome/Edge.

### Scenario matrix (browser interaction)

| ID | Scenario | Classification | Notes |
|----|----------|----------------|-------|
| W1 | Login + session refresh | **NOT TESTED** | No DOM/login automation |
| W2 | Hero dashboard | **NOT TESTED** | |
| W3 | Device list UI | **NOT TESTED** | API list **PASS** (0 devices for test account) |
| W4 | Telemetry chart | **NOT TESTED** | |
| W5 | Date range validation | **PASS** (static) | `test_hero_telemetry_range.py` |
| W6 | Alarms UI | **NOT TESTED** | API **PASS** |
| W7 | Events UI | **NOT TESTED** | API **PASS** |
| W8 | Command center | **NOT TESTED** | No platform devices on test account |
| W9 | Push prefs UI | **NOT TESTED** | API **PASS** |
| W10 | SSE-driven UI refresh | **NOT TESTED** | |
| W11 | Offline / error UI | **PASS** (static) | `test_app.py` offline shell |

**Manual SAT:** Execute `PHASE_8_15_WEB_MANUAL_SAT.md` in **Chrome or Edge** on this machine (supported by `flutter doctor`). **Not run** in 8.16 (no credential recording in report).

---

## B. Offline Android debug APK

### Environment

- Flutter: `D:\Tools\flutter\bin\flutter.bat` — **3.50.0** / Dart **3.14.0**
- Android SDK: `D:\Android\Sdk`
- `GRADLE_USER_HOME` used for assessment: **`D:\Tools\gradle`** (exists)

### Cache inspection

| Artifact | In `D:\Tools\gradle\caches` |
|----------|-------------------------------|
| `com.android.application.gradle.plugin` **9.1.0** (required by `settings.gradle.kts`) | **Missing** (no files under `.../9.1.0/`) |
| `com.android.application.gradle.plugin` **9.1.1** | **Partial** — `.pom` only (no complete plugin bundle for offline resolve) |

Project pins:

```kotlin
id("com.android.application") version "9.1.0" apply false  // mobile/android/settings.gradle.kts
```

### Commands executed

```powershell
cd mobile\android
$env:GRADLE_USER_HOME = "D:\Tools\gradle"
.\gradlew.bat assembleDebug --offline
```

**Result:** **FAIL** — plugin **9.1.0** not found offline; repositories would need network (Google / Maven Central / Gradle Plugin Portal).

```powershell
flutter build apk --debug --offline
```

**Result:** **FAIL** — Flutter has **no** `--offline` flag for this command.

**Stopped without:** changing AGP version, unofficial mirrors, TLS changes, or proxy edits.

**Required network (when online build allowed):** resolve `com.android.application:com.android.application.gradle.plugin:9.1.0` and transitive Android build dependencies from **Google** Maven.

---

## C. Flutter validation

Prerequisite: `dart pub get --offline` (from Phase 8.15; online pub.dev still **403**).

```powershell
cd mobile
& "D:\Tools\flutter\bin\flutter.bat" test
& "D:\Tools\flutter\bin\flutter.bat" analyze
```

| Command | Result |
|---------|--------|
| `flutter test` | **PASS** — **40** tests, ~29 s |
| `flutter analyze` | Exit **1**; **0** `error -` lines; **57** `info - deprecated_member_use` (`flutter/material.dart` → `material_ui` on Flutter **3.50.0**) |

**Classification:** No analyze **errors**. Deprecations are **informational**; broad migration **not** done (out of scope).

---

## D. API integration (live hub, not UI)

```powershell
set HUB_URL=http://127.0.0.1:8010
set HUB_USER=<disposable account>
set HUB_PASSWORD=<from secure store>
.venv\Scripts\python.exe scripts\phase83_e2e_api.py
```

**PASS** — 8/8 checks, exit **0**.

This does **not** prove Customer Web UI behavior.

---

## E. FCM

| Item | Status |
|------|--------|
| `HUB_FCM_SERVER_KEY` | **Not set** |
| Real device delivery | **NOT TESTED** |
| API + null provider | Covered by prior `test_push_tokens` / `phase83` |

---

## F. Remaining blockers

| Blocker | Owner / dependency |
|---------|-------------------|
| Customer Web UI SAT | **Manual** in Chrome/Edge, or add **approved** Playwright job in CI with reachable hub |
| Cursor/browser MCP SPA mount | **Tooling** — embedded webview does not render `#app` |
| Online **pub.dev** | Network (**403**) |
| AGP **9.1.0** + Google Maven | Network for Gradle plugin resolve |
| Android device | Hardware/emulator + `adb devices` |
| FCM | Ops credentials + authorized handset |

---

## G. Overall verdict

| | |
|---|---|
| **Verdict** | **CONDITIONAL** |
| **Interpretation** | Flutter **unit** tests and **live API** acceptance on migrated hub are **green**. **Browser UI SAT**, **debug APK**, **device SAT**, and **FCM** remain **blocked or not tested**. |

### Recommended next step (do not start without approval)

1. **Customer Web:** Peyman runs `PHASE_8_15_WEB_MANUAL_SAT.md` once in **Chrome** against `http://127.0.0.1:8010/app/` and records PASS/FAIL per row; **or** authorize a small **Playwright** harness in repo targeting `127.0.0.1` (no architecture change to the app).
2. **Android APK:** Use artifact from **GitHub `mobile.yml`** for device SAT, **or** enable outbound **Google Maven** + **pub.dev** (VPN/policy) and re-run `flutter build apk --debug` without version changes.
3. **FCM:** Configure `HUB_FCM_SERVER_KEY` and test handset when ops ready.

---

*Phase 8.16 complete. No git commits.*