# Phase 8.14 — Customer Web acceptance and Flutter/Android test environment readiness

**Date:** 2026-12-17  
**Branch:** `platform` @ `f9284b349b831875de4fe9aa19dbf361b5412531` (`origin/platform`)  
**Active hub:** `http://127.0.0.1:8010` — **not** stopped or restarted (PID **29644** per prior phase; health verified this session)  
**Database:** `.phase85/db` (migrated through **0026**) — **not modified**  
**Git:** No commit/push. **86** unrelated `git status --porcelain` entries preserved.

---

## 1. Safety and release audit (Step 1)

| Check | Result |
|-------|--------|
| `GET /api/health` | **PASS** — `status: ok`, `database: true`, `version: 0.6.0` |
| Hub process policy | **PASS** — no stop/restart performed |
| Credentials in report | **None** (test account used only in local commands; not recorded) |

---

## 2. Environment and tool versions

| Tool | Result |
|------|--------|
| Python / `.venv` | Used for API scripts and pytest |
| `where.exe flutter` | **Not on PATH** |
| `D:\Tools\flutter\bin\flutter.bat` | **Found** — Flutter **3.50.0**, Dart **3.14.0** (`mobile/android/local.properties`) |
| `where.exe dart` | **Not on PATH** (Dart via Flutter SDK above) |
| `ANDROID_HOME` / `ANDROID_SDK_ROOT` | `D:\Android\Sdk` |
| `adb` | **1.0.41** at `D:\Android\Sdk\platform-tools\adb.exe` |
| `adb devices` | **Empty** — no emulator or USB device |
| Cursor browser MCP | Loads `/app/` / `#/login` (**TiTiSwitch** title); **0 interactive refs** in snapshot |
| pub.dev | **BLOCKED** — `flutter pub get` fails with authorization / insufficient permissions |

---

## 3. Customer Web acceptance matrix (Step 2)

**Automation limits:** Browser tool reaches the app shell but exposes **no** accessible controls (SPA; snapshot only `role: document`). Screenshot session showed a blank/dark frame — **not** sufficient for UI PASS. Static/parity coverage is from `tests/frontend/` (**54 passed**).

Disposable account: pre-existing **`e2e85@example.com`** on `.phase85/db` (password not documented here).

| ID | Scenario | Classification | Evidence |
|----|----------|----------------|----------|
| W1 | Login / session persistence | **NOT TESTED** | Browser automation BLOCKED (no interactive refs); not executed manually |
| W2 | Customer dashboard | **NOT TESTED** | Same |
| W3 | Device list / detail UI | **NOT TESTED** | API device list **PASS** (0 platform devices for this account) — see §5 |
| W4 | Telemetry history / chart | **NOT TESTED** | API/history logic **PASS** in pytest (`test_phase7_telemetry`, `test_telemetry_history_range`) |
| W5 | Custom date range errors | **PASS** | Automated — `test_hero_telemetry_range.py` (in frontend suite) |
| W6 | Unified alarms UI | **NOT TESTED** | API **PASS** — `phase83` + pytest |
| W7 | Events UI | **NOT TESTED** | API list **PASS** — `phase83` |
| W8 | Command center UI | **NOT TESTED** | No platform devices on test account; no UI automation |
| W9 | Push prefs / register UI | **NOT TESTED** | API **PASS** — `phase83` push rows |
| W10 | SSE live update in browser | **NOT TESTED** | Live stream **connect** only (§5); no UI observation |
| W11 | SSE reconnect / refetch | **NOT TESTED** | |
| W12 | Loading / empty / error / offline | **PARTIAL** | **PASS** static — `test_offline_shell_and_manifest`, `test_app.py` (54 frontend tests) |
| W13 | HTTP shell | **PASS** | Browser URL `http://127.0.0.1:8010/app/#/login`, title **TiTiSwitch** |

**Web acceptance overall:** **NOT TESTED** for operator UI flows; **PASS** for static/parity automation only.

---

## 4. Flutter / Android readiness (Step 3)

| Step | Classification | Detail |
|------|----------------|--------|
| SDK discovery | **PASS** | `D:\Tools\flutter` + `local.properties` |
| `flutter pub get` | **FAIL** | pub.dev authorization failed |
| `flutter analyze` | **BLOCKED** | Depends on pub get (also tried `--no-pub`; hung / inconclusive) |
| `flutter test` | **BLOCKED** | Same |
| `flutter build apk --debug` | **BLOCKED** | Started with `--no-pub`; no `app-debug.apk` artifact observed |
| Emulator / device SAT | **NOT TESTED** | No `adb` devices |
| Manual SAT playbook | **PASS** (prep) | `PHASE_8_14_FLUTTER_ANDROID_SAT.md` |

**Remote CI reference (unchanged):** GHA `mobile.yml` @ `9567c61` — analyze, test, APK (**PASS** historically).

---

## 5. Customer API regression @ :8010 (Step 4)

### Live integration — `scripts/phase83_e2e_api.py`

```powershell
set HUB_URL=http://127.0.0.1:8010
set HUB_USER=e2e85@example.com
set HUB_PASSWORD=<from secure store>
.venv\Scripts\python.exe scripts\phase83_e2e_api.py
```

| Check | Result |
|-------|--------|
| Login, `/me`, devices, alarms, events | **PASS** |
| Push preferences, token register, token list | **PASS** |
| Exit code | **0** |

### Live read-only extras

| Check | Classification | Evidence |
|-------|----------------|----------|
| Platform devices for `e2e85` | **PASS** (empty list) | **0** devices — command list API **NOT TESTED** (no `device_id`) |
| SSE `GET /api/platform/my/stream` | **PASS** (connect) | Authorized stream opens; read timed out at 8 s (long-lived SSE) |
| Control write lifecycle | **NOT TESTED** | `HUB_CONTROL_ENABLED=false` on dev hub; no authorized writable tag exercised |

### Automated pytest (fixtures; not the live 8010 process)

```powershell
.venv\Scripts\python.exe -m pytest -q tests/api/test_push_tokens.py tests/api/test_phase7_telemetry.py tests/api/test_phase71_unified_alarms.py tests/api/test_telemetry_history_range.py tests/api/test_platform_stream_hero.py tests/frontend/test_hero_client_parity.py tests/frontend/test_hero_telemetry_range.py -p no:cacheprovider
```

**18 passed** (~132 s)

```powershell
.venv\Scripts\python.exe -m pytest -q tests/frontend/ -p no:cacheprovider
```

**54 passed** (~3.5 s)

---

## 6. FCM readiness (Step 5)

| Layer | Classification |
|-------|----------------|
| `HUB_FCM_SERVER_KEY` in environment | **NOT SET** (`.env` absent; `.env.example` placeholder only) |
| Provider init (`NullPushProvider`) | **PASS** (code + `test_push_tokens`) |
| Push REST + sealed storage on migrated DB | **PASS** (`phase83` on **8010**) |
| Real device FCM delivery | **NOT TESTED** |
| Mocked delivery claimed as real | **N/A** |

---

## 7. Remaining production blockers

| Blocker | Severity |
|---------|----------|
| Manual Customer Web SAT | High for ops sign-off |
| pub.dev access for local Flutter | Blocks local `analyze` / `test` / APK |
| Authorized Android device + FCM project | High for push UX |
| Platform devices on disposable test account | Medium — limits command/telemetry UI on **8010** |

---

## 8. Phase 8.14 summary

| Dimension | Status |
|-----------|--------|
| Migrated hub API (`phase83` + pytest) | **PASS** |
| Customer Web interactive SAT | **NOT TESTED** |
| Flutter local toolchain | **PARTIAL** (SDK present; pub **BLOCKED**) |
| Android device/emulator | **NOT TESTED** |
| FCM real delivery | **NOT TESTED** |
| **Overall customer acceptance** | **CONDITIONAL** |

---

*Phase 8.14 complete. No git commits. See `PHASE_8_STATUS.md` and `PHASE_8_14_FLUTTER_ANDROID_SAT.md`.*