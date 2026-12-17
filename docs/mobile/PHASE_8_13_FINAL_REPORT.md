# Phase 8.13 — Controlled Hub database migration and push API recovery

**Date:** 2026-12-17  
**Branch:** `platform` @ `f9284b3` (`origin/platform`)  
**Scope:** Local disposable embedded DB **`.phase85/db`** for dev hub-api on port **8010** — **not** production deployment.  
**Git:** No commit/push in this phase. **~84** unrelated working-tree paths preserved.

---

## 1. Pre-migration audit (Step 1)

| Check | Result |
|-------|--------|
| Database path | **`.phase85/db`** (confirmed in hub command line) |
| Port **8010** (before stop) | **PID 19568** |
| Executable | `C:\Users\Parisa\AppData\Local\Programs\Python\Python312\python.exe` |
| Command line | `python -m backend.server --config-dir config --env-file .phase85\e2e.env --dev --embedded-db .phase85\db --port 8010` |
| Working directory | Repository root |
| DB shared with another hub | **No** — only this hub-api held `.phase85/db` |
| **hub-sim** | **Not stopped** (separate process, `.sim` output) |
| Pre-migration schema | Latest applied **`0025_telemetry_alarms_events`**; **pending:** `0026_push_notifications` |
| PostgreSQL listener | Port **56495** (from `postmaster.pid`) |

**Environment (names only; values not logged):**

| Variable | Source |
|----------|--------|
| `HUB_SIGNUP_ENABLED` | `.phase85/e2e.env` |
| `HUB_EMAIL_VERIFICATION` | `.phase85/e2e.env` |
| `HUB_PUBLIC_URL` | `.phase85/e2e.env` |
| `HUB_JWT_SECRET` / `HUB_DATA_KEY` | Dev auto / defaults (no production secrets in repo) |
| `HUB_FCM_SERVER_KEY` | **Not set** |

---

## 2. Verified backup (Step 2)

**After stopping PID 19568 only** (port 8010 free).

| Item | Value |
|------|--------|
| Mechanism | `hub.maintenance.backup_database` via `embedded_database(.phase85/db)` |
| Backup directory | `.phase85/backups-pre-813-20261217-125224/` |
| Backup file | `hub-20261217-092226.dump` |
| Size | **247,993** bytes |
| Archive check | **PASS** — `pg_restore --list`; **71** table data sections |
| Restore verification | **PASS** — `restore_test()` scratch DB; schema at backup time **`0025_telemetry_alarms_events`**; row counts: devices **11**, tags **63**, users **1**, auth_audit **7** |
| Log | `.phase85/backup-813-20261217-125224.log` |

**Note:** `hub-admin backup` was **not** used because `hub-admin` applies pending migrations before other mutating commands; pre-0026 backup required calling `backup_database` directly.

---

## 3. Migration 0026 (Step 3)

```powershell
.venv\Scripts\python.exe -m backend.admin --embedded-db .phase85\db migrate --dry-run
# applied: 24; pending: 0026_push_notifications

.venv\Scripts\python.exe -m backend.admin --embedded-db .phase85\db migrate
# database is up to date
```

| Post-migrate check | Result |
|--------------------|--------|
| `0026_push_notifications` in `schema_migrations` | **Yes** |
| Pending migrations | **None** (excluding skipped `0002_timescale`) |
| `push_user_preferences` | Present |
| `push_device_tokens` | Present |
| `push_delivery_log` | Present |

Target database **not** recreated or reset; **`.sim/db` untouched**.

---

## 4. Controlled hub restart (Step 4)

| | Value |
|---|--------|
| hub-api before | **PID 19568** (stopped for backup/migrate) |
| hub-api after | **PID 29644** on **8010** |
| Post-restart command line | Same flags: `config`, `.phase85\e2e.env`, `.phase85\db`, port **8010** |
| `GET /api/health` | **PASS** — `status: ok`, `database: true`, `devices.total: 11` |
| Application DB | **`.phase85/db`** (embedded path unchanged) |

Restart log fragments: `.phase85/hub-api-813c.stderr.log` (failed detached start); successful run via background `backend.server` (agent shell).

---

## 5. Post-migration validation (Step 5)

### Live API — `scripts/phase83_e2e_api.py` @ `http://127.0.0.1:8010`

Account: `e2e85@example.com` (pre-existing in `.phase85/db`).

| Check | Result |
|-------|--------|
| Login | **PASS** |
| `/me` | **PASS** |
| Device list | **PASS** |
| Unified alarms | **PASS** |
| Events | **PASS** |
| Push preferences | **PASS** |
| Push token register | **PASS** |
| Push token list | **PASS** |

Exit code **0** — log: `.phase85/phase83-post-813.log`

### Automated regression (pytest, isolated PostgreSQL fixtures)

```powershell
pytest -q tests/api/test_push_tokens.py tests/api/test_platform_stream_hero.py tests/api/test_phase71_unified_alarms.py
```

**8 passed** (~35 s)

### FCM / provider

| Item | Classification |
|------|----------------|
| Real FCM to device | **NOT TESTED** (no `HUB_FCM_SERVER_KEY`) |
| `no_provider` behavior | **PASS** via existing tests when key absent |

---

## 6. Remaining limitations

| Item | Status |
|------|--------|
| Production deployment | **NOT DONE** |
| Manual Customer Web SAT | **NOT TESTED** |
| Manual Flutter SAT | **NOT TESTED** |
| Field devices on `config` | Many **offline** vs plant IPs (expected without `hub-sim` remap); unrelated to push migration |
| Overall production readiness | **CONDITIONAL** (FCM + manual UI still open) |

---

## 7. Phase 8.13 result

| Dimension | Status |
|-----------|--------|
| Backup + verify | **PASS** |
| Migration **0026** on `.phase85/db` | **PASS** |
| Push APIs on **8010** | **PASS** (`phase83` 8/8) |
| Regression pytest subset | **PASS** |
| **Phase 8.13 operational task** | **PASS** |

---

*Phase 8.13 complete. No git commits. hub-api remains running on **8010** (PID **29644**) unless stopped manually.*