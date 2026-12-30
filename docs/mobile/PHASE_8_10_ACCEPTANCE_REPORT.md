# Phase 8.10 — Final customer acceptance and operational validation

**Date:** 2026-12-17  
**Branch:** `platform` @ `e4a43e2a073c776a5ccf7ce7b617989ba365c875` (in sync with `origin/platform`)  
**Hero integration CI evidence:** `9567c611389064c1dadfd87a9185257eec58b111`  
**Loadtest CI evidence:** `dd3563b97d5b71ce8b4d4fefa9d9de0ba262ce63`  
**Phase 8.9 docs tip:** `e4a43e2` (`docs(hero): Phase 8.9 loadtest CI remediation report`)

**Scope:** Customer Web (`app/`) + Flutter hero (`mobile/`) against existing hub-api contracts. No production deploy, no firmware changes, no git commit/push in this phase unless separately authorized. Phase 9 **not** started.

**Environment (acceptance workstation):** Windows 10 (`win32 10.0.26300`), Python 3.12 via `.venv`, PostgreSQL via pgserver in pytest/loadtest. `flutter` **not** on PATH. No `.env` with `HUB_FCM_SERVER_KEY`. **~83+** modified/untracked paths (Category C firmware/hardware, `.phase85/`, Phase 6 WIP) **preserved** — not staged.

**Evidence types used in this report:**

| Label | Meaning in Phase 8.10 |
|-------|------------------------|
| Automated pytest | Real PostgreSQL (pgserver) in CI/local test fixtures |
| Real DB integration | `phase83_e2e_api.py` against a running hub-api (8.10: partial fail) |
| Local simulation | `hub-sim` field devices |
| Mocked / null provider | Push delivery without `HUB_FCM_SERVER_KEY` |
| BLOCKED / NOT TESTED | Missing SDK, credentials, or manual SAT not executed |

**Production deployment:** **NOT DONE.**

---

## 1. Release and CI evidence

| Check | Classification | Evidence |
|-------|----------------|----------|
| Branch / remote | **PASS** | `platform...origin/platform` @ `e4a43e2` |
| Release A in history | **PASS** | `a86d67f564b3c1d41d038c4b72227637f4d82752` |
| Release B in history | **PASS** | `0a524bf9e83503d2a663d54f47b9395da6f1608a` |
| Post-release integration fixes | **PASS** | `239249b` … `9567c61` |
| Phase 8.8/8.9 docs on remote | **PASS** | `23f568a`, `dd3563b`, `e4a43e2` |
| `ci.yml` full matrix @ `dd3563b` | **PASS** | Run [50011255058](https://github.com/IOTHERO/iot-data-hub/actions/runs/50011255058): lint, test (ubuntu + windows), **loadtest**, docker, package — all **success**; loadtest log `result: PASS` (200×20, 120 s) |
| `mobile.yml` @ `9567c61` | **PASS** | Run [49998499468](https://github.com/IOTHERO/iot-data-hub/actions/runs/49998499468): `flutter analyze`, `flutter test`, release APK |
| `ci.yml` @ `e4a43e2` | **NOT TESTED** | Docs-only commit; no new workflow run required for functional delta |
| PR CI in flight | **NOT TESTED** | Run [50014933558](https://github.com/IOTHERO/iot-data-hub/actions/runs/50014933558) **in_progress** at validation time — excluded from acceptance sign-off |

---

## 2. Automated test matrix (executed locally @ `e4a43e2`)

| ID | Area | Command | Classification | Result |
|----|------|---------|----------------|--------|
| A1 | Hero API + push + SSE + telemetry | `pytest -q tests/api/test_push_tokens.py tests/api/test_platform_stream_hero.py tests/api/test_phase7_telemetry.py tests/api/test_phase71_unified_alarms.py tests/api/test_telemetry_history_range.py tests/frontend/test_hero_*.py tests/frontend/ -p no:cacheprovider` | **PASS** | **68 passed** in ~61 s (2026-12-17) |
| A2 | Loadtest pytest | `pytest -q tests/e2e/test_loadtest.py -p no:cacheprovider` | **PASS** | **3 passed** in ~29 s |
| A3 | Customer Web static / offline shell | Included in A1 (`tests/frontend/test_app.py` etc.) | **PASS** | `test_offline_shell_and_manifest` and parity tests green |
| A4 | Flutter on workstation | `flutter` not on PATH | **BLOCKED** | No local `flutter test` / emulator |
| A5 | Flutter CI (remote) | GHA `mobile.yml` | **PASS** | See §1 — analyze + unit + APK @ `9567c61` |

**Interpretation:** Backend integration, push token API (mocked/null provider), SSE bus forwarding, unified alarms, telemetry history/range, and customer Web static/hero parity are **accepted on automated evidence**. This does **not** replace operator UI SAT.

---

## 3. Live disposable stack (hub-sim + hub-api)

### Setup executed

```powershell
.venv\Scripts\python.exe -m simulators.run --config-dir config --out .sim
# simulators: 11 devices; MQTT 127.0.0.1:11883; config in .sim\config

$env:HUB_SIGNUP_ENABLED='true'
$env:HUB_EMAIL_VERIFICATION='off'
$env:HUB_PUBLIC_URL='http://127.0.0.1:8010/app'
# (8.10 later inspection showed :8010 was actually `.phase85\db` — see 8.11 addendum.)
.venv\Scripts\hub-api.exe --config-dir config --env-file .phase85\e2e.env --dev --embedded-db .phase85\db --port 8010
```

| Check | Classification | Evidence |
|-------|----------------|----------|
| `GET /api/health` | **PASS** | `status: ok`, `database: true`, `devices.total: 11`, `online: 1` (2026-12-17) |
| Customer Web shell HTTP | **PASS** | `GET /app/` → **200**, `<title>TiTiSwitch</title>`, RTL `fa` index served |
| `scripts/phase83_e2e_api.py` | **FAIL** (partial) | Login, `/me`, devices, unified alarms, events → **PASS**; then **HTTP 500** on push/notification path; exit **1** |
| SSE `/api/platform/my/stream` | **PASS** (connect only) | Authorized GET opens chunked stream; read timed out after 5 s (expected for long-lived SSE) — no event payload verified in this run |
| Push preferences / token register (live) | **FAIL** | `GET /api/platform/my/notification-preferences` → `{"error":"internal"}` with existing `e2e85@example.com` account |
| Fresh embedded DB + migrations 0025/0026 at time of 8.10 | **BLOCKED** | Live hub on **:8010** used **`.phase85\db`** (not `.sim/db`); DB had **0025** only — see **Phase 8.11 addendum** |

**Note:** Push behavior on a correctly migrated hub is covered by **A1** (`test_push_tokens.py`). The live **FAIL** was **missing migration 0026** on an old disposable database, not a pytest/CI regression.

---

## Phase 8.11 addendum (integration recovery)

**Date:** 2026-12-17  

| Item | Result |
|------|--------|
| Root cause of HTTP 500 | **`.phase85\db`**: `0026_push_notifications` **not applied**; `push_user_preferences` table **absent** |
| Fresh disposable DB | **`.phase811/db`** — migrations **0025** + **0026** applied via `hub.storage.migrate` |
| `phase83_e2e_api.py` @ `http://127.0.0.1:8011` | **PASS** (all rows including push prefs/register/list) |
| Code fix required | **None** |
| Full write-up | `PHASE_8_11_FINAL_REPORT.md` |

**Updated live push classification:** Phase 8.10 live push row → superseded by 8.11 **PASS** on migrated disposable DB; phase 8.10 run remains historical evidence on unmigrated `.phase85/db`.

---

## 4. Push notifications

| Test | Classification | Evidence |
|------|----------------|----------|
| Token register/list/revoke/dedupe (integration) | **PASS** | `test_push_tokens.py` in A1 |
| `NullPushProvider` when no `HUB_FCM_SERVER_KEY` | **PASS** | Code + tests; no server key in environment |
| User notification preferences API (integration DB) | **PASS** | Covered in pytest store/API paths in A1 |
| Live hub push prefs + register (`phase83`) | **FAIL** (8.10) → **PASS** (8.11) | 8.10: `.phase85/db` without 0026; 8.11: `.phase811/db` — see addendum |
| Real FCM to physical device | **NOT TESTED** | No `HUB_FCM_SERVER_KEY`, no authorized test handset |
| Flutter `firebase_messaging` on device | **NOT TESTED** | GHA unit tests only |

---

## 5. Customer Web acceptance (IOT HERO)

| # | Scenario | Classification | Evidence |
|---|----------|----------------|----------|
| W1 | Login / session persistence | **NOT TESTED** | No manual browser SAT; automation browser showed dark shell only |
| W2 | Hero dashboard | **NOT TESTED** | |
| W3 | Device list / detail UI | **NOT TESTED** | API list **PASS** via phase83 (partial) |
| W4 | Telemetry chart | **NOT TESTED** | API/range logic **PASS** (A1) |
| W5 | Custom date range errors | **PASS** | `test_hero_telemetry_range.py` |
| W6 | Unified alarms UI | **NOT TESTED** | API **PASS** (phase83 + A1) |
| W7 | Events UI | **NOT TESTED** | API list **PASS** (phase83) |
| W8 | Command lifecycle UI | **NOT TESTED** | Full command SAT in untracked Phase 6 tests — out of release scope |
| W9 | Push preferences UI | **NOT TESTED** | |
| W10 | SSE live update | **MOCKED** / partial | `test_platform_stream_hero.py` **PASS**; browser interrupt **NOT TESTED** |
| W11 | SSE reconnect | **NOT TESTED** | |
| W12 | Empty / error / loading states | **NOT TESTED** | |
| W13 | Offline PWA shell | **PASS** | `test_offline_shell_and_manifest` (A1) |
| W14 | i18n parity fa/en | **PASS** | Frontend test suite (A1) |

---

## 6. Flutter Android acceptance

| # | Scenario | Classification | Evidence |
|---|----------|----------------|----------|
| F1 | Onboarding gate | **NOT TESTED** | No emulator |
| F2 | Dashboard / alarms / events / commands | **NOT TESTED** | GHA **PASS** static analysis + unit tests |
| F3 | Telemetry chart + range | **PASS** | GHA `flutter test` @ `9567c61` |
| F4 | Push registration (`PushRegistration`) | **NOT TESTED** | Unit coverage on GHA; no device |
| F5 | Preferences UI | **NOT TESTED** | |
| F6 | Live bus / SSE hints | **PASS** | Hero live bus unit tests on GHA; live device **NOT TESTED** |
| F7 | APK artifact build | **PASS** | `mobile.yml` @ `9567c61` |

---

## 7. SSE, telemetry, alarms, events, commands

| Capability | Classification | Evidence |
|------------|----------------|----------|
| Telemetry history / custom range API | **PASS** | A1 |
| Unified alarms read API | **PASS** | phase83 + A1 |
| Events list API | **PASS** | phase83 |
| SSE hero bus (`telemetry_alarm`, etc.) | **PASS** | `test_platform_stream_hero.py` |
| SSE live connection | **PASS** (connect) | §3 — stream opens |
| SSE reconnect / refetch after drop | **NOT TESTED** | |
| Command lifecycle end-to-end | **NOT TESTED** | Release tests only; Phase 6 reliability tests not in tree for release |

---

## 8. Offline and error states

| Case | Classification | Evidence |
|------|----------------|----------|
| PWA offline file manifest | **PASS** | `test_offline_shell_and_manifest` |
| API 401 / session handling (Web) | **NOT TESTED** | Manual |
| Flutter offline mode | **NOT TESTED** | See `docs/mobile/PHASE_8_OFFLINE_MODE.md`; no device run |
| Hub API 500 on mis-migrated disposable DB | **PASS** (observed) | Documented §3 — ops should use fresh migrate or production URL |

---

## 9. Security and operations (read-only)

| Topic | Status |
|-------|--------|
| Push tokens sealed with `HUB_DATA_KEY` | **PASS** in code + A1 |
| FCM key server-only | **PASS** — not in repo |
| RBAC on `/api/platform/my/*` | **PASS** in A1 |
| No secrets logged or committed in this phase | **PASS** |
| Production deployment | **NOT DONE** |
| Production migrations | **NOT RUN** on plant/production DB |
| Local hub **:8010** (`.phase85/db`) | **Not migrated to 0026** as of 8.10/8.11/8.12 (see 8.11 addendum; runbook 8.12) |

---

## 10. Production blockers (remaining)

| Blocker | Severity | Notes |
|---------|----------|-------|
| Real FCM delivery SAT | **High** | Configure `HUB_FCM_SERVER_KEY`, Firebase project, test handset |
| Manual Customer Web SAT (W1–W12) | **Medium** | Checklist in Phase 8.8 §4; not executed here |
| Manual Flutter SAT on device/emulator | **Medium** | Install GHA APK or local Flutter SDK |
| Command / relay operator flows | **Medium** | Require `HUB_CONTROL_ENABLED` + RBAC; UI not verified |
| Disposable dev DB hygiene | **Low** | Reset `.sim/db` or use dedicated e2e env with migrations **0025** + **0026** before live push API checks |
| iOS hero app | **N/A** | Not in CI |
| Category C WIP in working tree | **Process** | 83 paths — do not mix into hero releases without audit |

---

## 11. Final assessment

| Dimension | Result |
|-----------|--------|
| Git / release integrity | **PASS** |
| GitHub CI (pytest + loadtest + package) @ `dd3563b` | **PASS** |
| GitHub Flutter CI @ `9567c61` | **PASS** |
| Local automated hero + frontend | **PASS** (68 + 3 tests) |
| Live API SAT (`phase83`) | **FAIL** (partial — `.phase85/db` without migration **0026**; recovered in 8.11) |
| Real FCM | **NOT TESTED** |
| Manual Web / Android UI | **NOT TESTED** |
| **Overall Phase 8.10 customer acceptance** | **CONDITIONAL** (push live E2E recovered in **8.11** — see addendum) |

**Verdict:** **CONDITIONAL PASS** for **code and pipeline readiness** ahead of Phase 9 planning. The hero platform is **not** **FULL PASS** for **production customer operations** until FCM, migrated non-stale hub environment, and manual Web/Android SAT are completed.

---

*Phase 8.10 complete. Deliverables: this report + `PHASE_8_STATUS.md` update. No commits or pushes performed unless explicitly authorized.*