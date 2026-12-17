# Phase 8.8 — Release acceptance and production readiness validation

**Date:** 2026-12-17  
**Branch:** `platform` @ `71c10ad` (tracks `origin/platform`)  
**CI evidence commit:** `9567c611389064c1dadfd87a9185257eec58b111`  
**Validation only** — Phase 9 not started; no production deploy; no git commits in this phase.

---

## 1. Repository and release integrity

| Check | Result | Evidence |
|-------|--------|----------|
| Current branch | **PASS** | `platform` → `origin/platform` @ `71c10ad` |
| Release A in history | **PASS** | `a86d67f564b3c1d41d038c4b72227637f4d82752` (ancestor of HEAD) |
| Release B in history | **PASS** | `0a524bf9e83503d2a663d54f47b9395da6f1608a` (parent: A) |
| Post-release fixes | **PASS** | `239249b` … `9567c61` between B and docs tip |
| Documentation commit | **PASS** | `71c10ad` docs(mobile): Phase 8.7 release and CI evidence |
| Working tree preserved | **PASS** | **83** modified/untracked paths (Category C firmware/hardware, `.phase85/`, Phase 6 WIP); **not** staged or discarded |
| Destructive git ops | **PASS** | None performed |

---

## 2. Windows load-test investigation (CI run 49995631162)

### Symptom

Job **loadtest** on `windows-latest` failed before the hub measurement loop:

```text
initdb: error: could not change permissions of directory ".../.load/db": Permission denied
```

Stack: `simulators.loadtest` → `backend.server.embedded_database(.load/db)` → `pgserver` → `initdb`.

### Analysis

| Question | Finding |
|----------|---------|
| Runner / environment? | **Yes — primary.** Initdb failed on **GitHub-hosted Windows** (`D:\a\...`) when fixing permissions on an **existing** PGDATA directory. The same **embedded_database** flow on this **developer Windows** machine **succeeds** (see local evidence below). |
| Test setup / cleanup? | **Contributing.** Defaults tie `--out` and `--embedded-db` to `.load` / `.load/db`. `embedded_database()` calls `path.mkdir(parents=True, exist_ok=True)` before `pgserver.get_server()`, so initdb always sees a pre-created directory (normal on Linux/macOS; fragile on GHA Windows ACLs). The **pytest** job on Windows does **not** use embedded pg for the matrix — it starts a **Windows PostgreSQL service** (`HUB_TEST_DATABASE_URL`) — and **passed**. The **loadtest** job has **no** PostgreSQL service step and relies solely on embedded pgserver. |
| Hub load logic defective? | **No evidence.** Failure occurred **before** `measure()`; simulators had already started. |
| Weakening the test? | **Not required** to explain this failure; the job never reached throughput thresholds. |

### Local reproduction (same repo, Windows)

**Fresh embedded DB:**

```powershell
.venv\Scripts\python.exe -c "from pathlib import Path; from backend.server import embedded_database; import shutil; p=Path('.load/phase88_embed_fresh'); shutil.rmtree(p, ignore_errors=True); print(embedded_database(p))"
# postgresql://postgres:@127.0.0.1:.../...
```

**Mini load test (isolated paths, not default `.load/db`):**

```powershell
.venv\Scripts\python.exe -m simulators.loadtest --devices 5 --tags 3 --seconds 8 --warmup 3 `
  --out .load/phase88_lt --embedded-db .load/phase88_lt/db --json .load/phase88_lt.json
```

**Result:** `result: PASS` (5/5 devices online, no losses, limits PASS). Report: `.load/phase88_lt.json`.

### Conclusion

| Classification | Status |
|----------------|--------|
| Failure resolved? | **No** — GHA Windows loadtest job remains **unverified PASS** on GitHub. |
| Loadtest capability on a supported env | **PASS** (local Windows + isolated PGDATA path) |
| Recommended fix (needs **separate commit authorization**) | (1) Add the same PostgreSQL service bootstrap to the **loadtest** job as the **test** job and set `HUB_LOADTEST_DATABASE_URL`, **or** (2) use a per-run unique `--embedded-db` (e.g. under `%TEMP%` or `.load/ci-$GITHUB_RUN_ID/db`) without reusing a fixed `.load/db` on the runner. |

**Production readiness impact:** **CONDITIONAL** — core pytest/load logic is sound; **scheduled/workflow_dispatch loadtest on GHA Windows is an open CI infra item**, not a release A/B functional blocker.

---

## 3. Push notification acceptance

### Code and configuration review

| Area | Assessment |
|------|------------|
| Provider init | `build_push_provider()` uses `HUB_FCM_SERVER_KEY` only; otherwise `NullPushProvider` (`backend/push_delivery.py`). |
| Token registration | `PUT /api/platform/my/push-tokens` — sealed with `HUB_DATA_KEY`, hash stored (`backend/api/push.py`, `hub/storage/push.py`). |
| Revocation | `DELETE .../push-tokens/{token_id}` — user-scoped. |
| Authorization | Signed principal only; cross-user revoke → **404** (tested). |
| Deduplication | `delivery_already_sent(dedupe_key)`; second enqueue does not double-send (tested). |
| `no_provider` vs `sent` | Explicit mapping: failed with `no_provider` logs **`no_provider`**, not `sent`; early return without retry loops pretending success. |
| Retries | `RETRY_DELAYS_S = (2.0, 8.0)` for transient FCM HTTP failures; not for `no_provider`. |
| Delivery log | `GET /api/platform/my/push-deliveries` — no provider secrets in API. |
| Client secrets | Flutter `push.dart` only calls hub-api; no FCM keys in app. |
| `.env.example` | `HUB_FCM_SERVER_KEY=` placeholder only. |

### Automated test evidence (local, commit `71c10ad`)

```powershell
.venv\Scripts\python.exe -m pytest -q tests/api/test_push_tokens.py -p no:cacheprovider
```

| Tests | Result |
|-------|--------|
| `test_push_tokens.py` (6 tests) | **6 passed** (included in broader run below) |

Combined hero/push API subset:

```powershell
.venv\Scripts\python.exe -m pytest -q tests/api/test_push_tokens.py `
  tests/api/test_phase7_telemetry.py tests/api/test_phase71_unified_alarms.py `
  tests/frontend/test_hero_*.py -p no:cacheprovider
```

**18 passed** in 87.3 s (2026-12-17).

### Real FCM delivery

| Item | Status |
|------|--------|
| `HUB_FCM_SERVER_KEY` in environment | **Not set** (audit env) |
| Test device + Firebase project | **Not available** |
| End-to-end FCM to device | **NOT TESTED** |

---

## 4. Customer Web and Flutter acceptance

### Automated evidence (executed)

| Layer | Command | Result |
|-------|---------|--------|
| Frontend static / parity | `python -m pytest -q tests/frontend/` | **54 passed** (6.6 s) |
| Hero API integration | see §3 | **18 passed** |
| GitHub **mobile** workflow @ `9567c61` | Run [49998499468](https://github.com/IOTHERO/iot-data-hub/actions/runs/49998499468) | **PASS** — analyze, unit tests, release APK |
| Flutter on this workstation | `flutter` not on PATH | **NOT TESTED** locally |

### Manual acceptance checklist (reproducible SAT)

Use against a **non-production** hub-api with migrations **0025** and **0026**, `HUB_DATA_KEY` set, and at least one platform device (simulator or MQTT test device).

**Prerequisites**

- [ ] `hub-sim` or plant config; `hub-api` with `HUB_DATA_KEY` (32+ chars)
- [ ] Customer account with device access
- [ ] Optional: `HUB_FCM_SERVER_KEY` for real push

**Web (`app/` — IOT HERO via Me / hero routes)**

| # | Scenario | Steps | Expected | Executed |
|---|----------|-------|----------|----------|
| W1 | Login / session | Sign in; refresh page | Session persists; 401 redirects to login | **NOT TESTED** (manual) |
| W2 | Hero dashboard | Open IOT HERO | Device summary, connectivity, active alarm count | **NOT TESTED** |
| W3 | Device list / detail | Navigate devices | Matches `/api/platform/my/devices` | **NOT TESTED** |
| W4 | Telemetry chart | Pick device, parameter, preset range | History loads; chart renders | **NOT TESTED** |
| W5 | Custom date range | Select invalid / >31-day range | Localized error (`hero.range_*`) | Logic **PASS** via `test_hero_telemetry_range.py` |
| W6 | Unified alarms | Open alarms | Active list; parity with API `active_only` | Partial **PASS** API tests; UI **NOT TESTED** |
| W7 | Events | Open events stream/list | Events load | **NOT TESTED** |
| W8 | Command center | Issue allowed command | Status lifecycle visible | **NOT TESTED** |
| W9 | Push prefs | `notification-preferences` via UI if exposed | Toggles persist | API **PASS** in push tests; UI **NOT TESTED** |
| W10 | SSE | Keep dashboard open; trigger telemetry alarm | SSE or refetch updates counts | API stream test **PASS** (`test_platform_stream_hero.py`); browser **NOT TESTED** |
| W11 | SSE reconnect | Kill network briefly | Reconnect + refetch without stale secrets | **NOT TESTED** |
| W12 | Empty / error / loading | No devices; bad range; offline API | Clear empty and error states (i18n) | **NOT TESTED** |

**Flutter (`mobile/lib/hero/`)**

| # | Scenario | Expected | Executed |
|---|----------|----------|----------|
| F1 | Onboarding gate | First visit shows onboarding; then dashboard | **NOT TESTED** on device |
| F2 | Dashboard / alarms / events / commands | Same contract as web hero API | GHA **analyze + unit tests PASS**; UI **NOT TESTED** |
| F3 | Telemetry chart + range | Same validation as web | Unit tests **PASS** (`hero_telemetry_*_test.dart` on GHA) |
| F4 | Push registration | After login, `PushRegistration.syncStored` | Code path present; **firebase_messaging not wired**; device **NOT TESTED** |
| F5 | Preferences | Toggle categories | API tested; Flutter UI **NOT TESTED** |
| F6 | Live bus / SSE hints | `HeroLiveBus` updates | Unit test on GHA; live **NOT TESTED** |

**Distinction**

- **Automated (API/frontend static):** executed locally — **PASS** (see tables).
- **Automated (Flutter CI):** GHA @ `9567c61` — **PASS**.
- **Manual UI E2E:** checklist only — **NOT EXECUTED** in Phase 8.8.

---

## 5. Security observations

| Topic | Status |
|-------|--------|
| Push tokens at rest | AES-GCM seal with `HUB_DATA_KEY`; register fails without key |
| RBAC on push routes | Platform “my/*” scope; cross-user revoke denied |
| FCM key handling | Server env only; not in repo or mobile binary |
| Delivery audit | Status per attempt; no raw tokens in delivery log API |
| Pentest route IDs | Placeholders for `threshold_id`, `alarm_id`, `token_id` in `test_platform_pentest.py` (Release + fix commits) |

---

## 6. Open blockers and risks

| Risk | Severity | Notes |
|------|----------|-------|
| No real FCM SAT | **High** for mobile push UX | Backend ready; ops must configure Firebase + key |
| No manual Web/Flutter SAT | **Medium** | Automated coverage strong; operator flows unverified |
| GHA Windows loadtest | **Low** for hero release | Infra/ACL; local loadtest PASS |
| Category C WIP in working tree | **Process** | 83 paths; must not mix into next release without audit |
| iOS | **N/A** until Mac build | Not in `mobile.yml` |

---

## 7. CI summary (reference)

| Workflow | Run | SHA | Result |
|----------|-----|-----|--------|
| `ci.yml` | [49995631162](https://github.com/IOTHERO/iot-data-hub/actions/runs/49995631162) | `9567c61` | **CONDITIONAL** — lint + pytest (ubuntu/windows) + package + docker **PASS**; loadtest **FAIL** |
| `mobile.yml` | [49998499468](https://github.com/IOTHERO/iot-data-hub/actions/runs/49998499468) | `9567c61` | **PASS** |

---

## 8. Final acceptance status

| Dimension | Status |
|-----------|--------|
| Git release integrity | **PASS** |
| Backend + push automated tests (local) | **PASS** |
| Frontend static / hero parity tests | **PASS** |
| GitHub pytest matrix @ `9567c61` | **PASS** |
| GitHub mobile @ `9567c61` | **PASS** |
| Windows GHA loadtest | **FAIL** (environment/setup; not hub regression) |
| Local loadtest (mini) | **PASS** |
| Real FCM | **NOT TESTED** |
| Manual Web/Flutter SAT | **NOT TESTED** |
| **Overall Phase 8.8 production readiness** | **CONDITIONAL** |

**Interpretation:** The **Phase 8 customer platform and push backend are accepted for code release** with strong automated evidence. **Production push and operator UI** require FCM configuration, manual SAT, and (optionally) fixing the Windows loadtest CI job before treating full pipeline green as production-ready.

---

*Phase 8.8 complete. No commits pushed in this phase. Proposed loadtest CI fix documented in §2 — requires separate authorization to commit.*