# Phase 8.12 — Operational runbook: migrate `.phase85/db` for push (0026)

**Scope:** Disposable **development** embedded PostgreSQL used by local `hub-api` on port **8010**.  
**Not for:** plant production servers without adapting paths, backup policy, and service names.  
**Prepared:** 2026-12-17 — **do not execute** as part of automated Phase 8.12 (documentation only).

## Current state (verified 8.11)

| Item | Value |
|------|--------|
| hub-api port | **8010** |
| Typical process | `python -m backend.server --config-dir config --env-file .phase85\e2e.env --dev --embedded-db .phase85\db --port 8010` |
| Database directory | **`.phase85\db`** (pgserver PGDATA) |
| Applied migrations | Through **`0025_telemetry_alarms_events`** |
| Pending | **`0026_push_notifications`** |
| Symptom | `GET /api/platform/my/notification-preferences` → HTTP **500** (`push_*` tables missing) |

---

## 1. Identify database directory and owning process

```powershell
Get-NetTCPConnection -LocalPort 8010 | Select-Object OwningProcess
Get-CimInstance Win32_Process -Filter "ProcessId=<PID>" | Select-Object -ExpandProperty CommandLine
```

Confirm `--embedded-db` points to **`.phase85\db`** (not `.sim\db`).

PostgreSQL port (when hub is running): read line 4 of `.phase85\db\postmaster.pid`.

---

## 2. Backup (recoverable)

**Requirement:** Stop **hub-api** before a logical backup so pg_dump sees a consistent snapshot.

1. Note PID from step 1; stop only that hub-api process (not unrelated services).
2. From repo root, with dev venv:

```powershell
.venv\Scripts\hub-admin.exe --embedded-db .phase85\db backup --out .phase85\backups --keep 7
```

Alternatively copy the entire PGDATA directory while PostgreSQL is **stopped**:

```powershell
# After hub-api stopped and pg_ctl stop (pgserver cleanup), or use hub-admin backup only.
Copy-Item -Recurse .phase85\db .phase85\db.backup-YYYYMMDD-HHMM
```

3. Verify backup file exists under `.phase85\backups\` or confirm copy size.

If `HUB_DATA_KEY` is set for this environment, backups may be encrypted (`.dump.enc`); keep the key with the backup.

---

## 3. Confirm migration status

With hub-api **stopped** (single owner of embedded PG), obtain URL:

```powershell
.venv\Scripts\python.exe -c "from pathlib import Path; from backend.server import embedded_database; print(embedded_database(Path('.phase85/db')))"
```

Then:

```powershell
.venv\Scripts\python.exe -m hub.storage.migrate --database-url "<URL>" --dry-run
```

Expected before migrate: pending includes **`0026_push_notifications`**.

Or:

```powershell
.venv\Scripts\hub-admin.exe --embedded-db .phase85\db migrate --dry-run
```

---

## 4. Apply migration 0026

**Supported mechanism:** `hub.storage.migrate` (same as hub-api startup).

With hub-api **stopped**:

```powershell
.venv\Scripts\hub-admin.exe --embedded-db .phase85\db migrate
```

Or:

```powershell
.venv\Scripts\python.exe -m hub.storage.migrate --database-url "<URL>"
```

Expected output: applied list includes **`0026_push_notifications`**.

**Do not** edit SQL in `db/migrations/` or patch `schema_migrations` by hand.

---

## 5. Verify push tables

```powershell
.venv\Scripts\python.exe -c @"
import psycopg, sys
url = sys.argv[1]
with psycopg.connect(url, autocommit=True) as c:
    for t in ('push_user_preferences','push_device_tokens','push_delivery_log'):
        print(t, c.execute('SELECT to_regclass(%s)', (f'public.{t}',)).fetchone()[0])
"@ "<URL>"
```

All three should return table names, not `None`.

Re-run `python -m hub.storage.migrate --dry-run` → pending **none** (except skipped `0002_timescale` if no TimescaleDB).

---

## 6. Restart hub-api safely

```powershell
# Same flags as before, e.g.:
$env:HUB_SIGNUP_ENABLED='true'   # if used in .phase85\e2e.env
.venv\Scripts\hub-api.exe --config-dir config --env-file .phase85\e2e.env --dev --embedded-db .phase85\db --port 8010
```

hub-api runs pending migrations on startup; after step 4 this should apply **nothing** new.

---

## 7. Verify health and push APIs

```powershell
Invoke-RestMethod http://127.0.0.1:8010/api/health
```

With a test account (e.g. `e2e85@example.com`):

```powershell
$env:HUB_URL='http://127.0.0.1:8010'
$env:HUB_USER='...'
$env:HUB_PASSWORD='...'
.venv\Scripts\python.exe scripts\phase83_e2e_api.py
```

All **8** rows should **PASS**. This validates HTTP/API + storage only; **`HUB_FCM_SERVER_KEY`** is still required for real FCM (**NOT TESTED** without credentials).

---

## 8. Rollback and recovery

| Situation | Action |
|-----------|--------|
| Migration fails mid-way | Do not start hub-api; restore from **§2** backup (`hub-admin restore-backup <file> --yes` with hub stopped) or restore PGDATA copy |
| Rollback 0026 only | Forward migrations are preferred; down script exists at `db/migrations/down/0026_push_notifications.sql` — use only via documented `hub.storage.migrate --rollback 0026_push_notifications` on a **disposable** clone first |
| Hub refuses start (`SchemaTooNew`) | Database was migrated by a **newer** hub binary; install matching hub version or restore pre-upgrade backup (see `docs/backend.md` §24) |

---

*Operational execution is outside Phase 8.12 automation boundaries.*