# Phase 8.11 — Integration test recovery and final acceptance evidence

**Date:** 2026-12-17  
**Branch:** `platform` @ `e4a43e2a073c776a5ccf7ce7b617989ba365c875` (`origin/platform`)  
**Prior status:** Phase 8.10 **CONDITIONAL** (live `phase83` partial fail on push APIs)  
**Phase 9:** not started. No commit/push/staging in this phase.

**Production deployment:** **NOT DONE.** The hub-api instance on port **8010** (embedded **`.phase85/db`**) was **not** migrated or restarted during 8.11 — push APIs on that instance remain broken until ops run the Phase **8.12** runbook.

| Evidence | Classification |
|----------|----------------|
| `phase83_e2e_api.py` (8 checks) | **PASS** — real DB-backed integration on **`.phase811/db`** |
| `test_push_tokens.py` (6 tests) | **PASS** — automated pytest with real PostgreSQL |
| FCM delivery | **NOT TESTED** |
| Manual Web / Flutter SAT | **NOT TESTED** |

---

## 1. Safety and process inspection (Step 1)

| Item | Finding |
|------|---------|
| Git | `platform` @ `e4a43e2`, tracks `origin/platform` |
| Unrelated local work | Preserved (**83** dirty/untracked paths; docs under `docs/mobile/` remain local) |
| Port **8010** (pre-existing) | **PID 19568** — `python -m backend.server --config-dir config --env-file .phase85\e2e.env --dev --embedded-db .phase85\db --port 8010` |
| **hub-sim** (pre-existing) | **PID 2324** — `python -m simulators.run --config-dir config --out .sim` (listeners **11883**, **15020**, …) |
| `.sim/db` | **Not modified** (per instructions) |
| Phase 8.11 hub-api | **PID 19176** on **8011** with **`.phase811/db`** — **started and stopped in this phase only** |

---

## 2. Root cause of Phase 8.10 HTTP 500 (Step 2–3)

**Established cause (not an application logic defect):** the live hub on port **8010** uses embedded PostgreSQL at **`.phase85\db`**. That database was migrated only through **`0025_telemetry_alarms_events`** and **never received `0026_push_notifications`**.

Evidence (read-only query against the **running** phase85 PostgreSQL listener, port from `.phase85/db/postmaster.pid`):

| Check | Result |
|-------|--------|
| `0026_push_notifications` in `schema_migrations` | **No** |
| `to_regclass('public.push_user_preferences')` | **`None`** |
| Latest applied migration | **`0025_telemetry_alarms_events`** |

Push REST handlers (`GET /api/platform/my/notification-preferences`, token upsert) query/insert into tables created in **0026**. With those relations missing, the hub returns **HTTP 500** (`internal`) — consistent with Phase 8.10 `phase83` stopping after alarms/events.

**Remediation (ops / disposable env):** run hub-api against a database that applies pending migrations (new embedded PGDATA, or `python -m hub.storage.migrate` on a disposable URL). **No code change required.**

---

## 3. Fresh disposable database (Step 2)

| Requirement | Implementation |
|-------------|----------------|
| Isolated path | **`.phase811/db`** (new; does not reuse `.sim/db` or `.phase85/db`) |
| Single PG owner | Bootstrap script started pgserver once; hub-api **19176** was the only app holder during E2E |
| Migrations via hub mechanism | `hub.storage.migrate.migrate()` on embedded URL from `backend.server.embedded_database` |
| Evidence files | `.phase811/migrate_bootstrap.log`, `.phase811/migrate_status_while_hub.log` |

**Migration evidence** (`python -m hub.storage.migrate.status`):

- **Applied:** includes **`0025_telemetry_alarms_events`** and **`0026_push_notifications`**
- **Pending:** `[]`
- **Skipped:** `0002_timescale` (no TimescaleDB on workstation — expected)
- **Tables:** `push_user_preferences`, `push_device_tokens`, `push_delivery_log` all present

---

## 4. Phase 8.3 API E2E (Step 3)

**Stack:** existing **hub-sim** (PID 2324) + new hub-api on **8011** with `.sim\config`, `.sim\sim.env`, `.phase811\db`, `.phase811\e2e.env`.

**Account:** `e2e811@example.com` / `Correct-Horse-42` via `POST /api/account/signup` → `status: active`.

**Command:**

```powershell
set HUB_URL=http://127.0.0.1:8011
set HUB_USER=e2e811@example.com
set HUB_PASSWORD=Correct-Horse-42
.venv\Scripts\python.exe scripts\phase83_e2e_api.py
```

**Result:** **PASS** — exit **0** (log: `.phase811/phase83_e2e.log`)

| Check | Status |
|-------|--------|
| Login API | **PASS** |
| Shared account `/me` | **PASS** |
| Device list API | **PASS** |
| Alarm unified read | **PASS** |
| Events list | **PASS** |
| Push preferences | **PASS** |
| Push token register | **PASS** |
| Push token list | **PASS** |

**Provider note:** no `HUB_FCM_SERVER_KEY` — real FCM delivery is **`no_provider`** / not attempted; this run validates **HTTP/API and storage only**, not device notification delivery.

**Regression pytest:**

```powershell
.venv\Scripts\python.exe -m pytest -q tests/api/test_push_tokens.py -p no:cacheprovider
```

**6 passed** (~42 s).

---

## 5. Web and Flutter environment (Step 4)

| Capability | Classification | Detail |
|------------|----------------|--------|
| Flutter SDK | **BLOCKED** | `flutter` not on `PATH`; no SDK path discovered in quick search |
| Android SDK | **PARTIAL** | `ANDROID_HOME=D:\Android\Sdk` (platform-tools present); **`adb` not on PATH** |
| Emulator / device | **NOT TESTED** | No `adb devices` run (adb not on PATH) |
| Browser automation | **AVAILABLE** | Cursor browser MCP used in 8.10; not re-run for hero UI SAT in 8.11 |
| Customer Web manual SAT | **NOT TESTED** | |
| Flutter on-device SAT | **NOT TESTED** | |

No toolchains installed (per boundary).

---

## 6. FCM status (Step 5)

| Item | Classification |
|------|----------------|
| `HUB_FCM_SERVER_KEY` in repo `.env` | **NOT SET** (only `.env.example` placeholder) |
| Real FCM to handset | **NOT TESTED** |
| Mocked delivery claimed as real | **N/A** — not performed |

---

## 7. Cleanup (Step 6)

| Action | Result |
|--------|--------|
| Stop phase 8.11 hub-api (**19176**) | **Done** — port **8011** no longer responds |
| Pre-existing **8010** / **hub-sim** | **Left running** (not started by 8.11) |
| `.phase811/` artifacts | **Retained** for audit (`migrate_*.log`, `phase83_e2e.log`, `hub-api.*.log`, disposable `db/`) |
| `.sim/db` | **Unchanged** |

---

## 8. Remaining production blockers

| Blocker | Severity |
|---------|----------|
| Manual Customer Web SAT | Medium |
| Flutter device/emulator SAT | Medium |
| Real FCM + authorized test device | High |
| **Ops:** migrate or replace **old disposable DBs** (e.g. `.phase85/db`) before push features — **Medium** (process, not code) |

---

## 9. Final status (Phase 8.11)

| Dimension | Status |
|-----------|--------|
| Push HTTP 500 root cause | **PASS** (identified — missing migration **0026** on `.phase85/db`) |
| Fresh DB migrations **0025** + **0026** | **PASS** |
| `phase83_e2e_api.py` on fresh DB | **PASS** |
| Push API regression pytest | **PASS** |
| Application code fix | **N/A** (no defect found) |
| Real FCM / manual UI | **NOT TESTED** |
| **Phase 8.11 integration recovery** | **PASS** |
| **Overall customer production readiness** | **CONDITIONAL** (unchanged for FCM + UI SAT) |

---

*Phase 8.11 complete. Updates: `PHASE_8_10_ACCEPTANCE_REPORT.md` (addendum), `PHASE_8_STATUS.md`.*