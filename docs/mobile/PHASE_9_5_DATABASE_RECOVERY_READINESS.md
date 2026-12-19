# Phase 9.5 — Database integrity, backup and recovery readiness

**Date:** 2026-12-19  
**Scope:** Assessment and preparation only — **`hub-api` was not started**; **primary `.phase85/db` PGDATA was not restored over** and **no migrations were applied** to the primary database in this phase.  
**Acceptance database:** embedded PostgreSQL PGDATA **`.phase85/db`** (listener **127.0.0.1:56280** when pgserver is up)  
**E2E fixture:** `E2E819-0001` / **`dx4laimefmzpbo6vwwvkp`** — `.phase85/phase819-fixture.json`

---

## Executive summary and verdict

| Criterion | Result |
|-----------|--------|
| Database state understood | **PASS** |
| Backup + isolated restore verified | **PASS** (new dump + `restore_test`; historical dumps archive-checked) |
| Migration behaviour understood | **PASS** |
| Phase 8.19 E2E fixture preservation demonstrated | **PASS** (live read + row counts in full restore test) |
| Recovery without blind outdated restore | **PASS** (pre-819/pre-813 scratch restores prove data loss) |

**Phase 9.5 verdict:** **PASS** (readiness). **Live hub startup** remains **BLOCKED** until separate explicit authorization (Phase 9.4 gate).

**Minor note (PARTIAL tooling):** `hub-admin.exe backup` / `verify-backup` returned exit code **1** with no stdout on this host; the same operations via **`hub.maintenance`** Python APIs succeeded. Use Python path or fix CLI invocation before production ops.

---

## Current database condition

### Process and port state (2026-12-19)

| Component | State |
|-----------|--------|
| **`hub-api` / port 8010** | **Not listening** — acceptance API offline |
| **Embedded PostgreSQL** | **Running** (pgserver `postgres.exe`, postmaster PID **16980** in `postmaster.pid`) |
| **PG listen** | **127.0.0.1:56280** (`postmaster.pid` line 4: `56280`, line 7: **`ready`**) |
| **Recovery** | **`pg_is_in_recovery()` = false** — crash recovery from 17 Dec completed 19 Dec |

### Unclean shutdown (17 Dec 2026)

PostgreSQL log (`.phase85/db/log`) shows:

1. **11:49 UTC** — clients disconnected forcibly; **fast shutdown request** on previous postmaster (PID 5808).
2. **19 Dec 05:59 UTC** — new start: *database system was interrupted; last known up at 2026-12-17 11:47:43 GMT*.
3. **~40 s fsync** — Windows sharing violation hint on `./log` (retry succeeded).
4. **Automatic recovery** — redo through `0/23B3668`; checkpoint; *ready to accept connections*.

**Cause:** Laptop/session stop while acceptance hub was running — not schema corruption. **Risk:** future unclean shutdowns; mitigate with **graceful `hub-api` stop** before OS shutdown.

### Primary database identity

| Item | Value |
|------|--------|
| Connection (when PG up) | `postgresql://postgres@127.0.0.1:56280/postgres` (pgserver trust auth) |
| Size | **~12.9 MB** (`pg_database_size`) |
| Server | PostgreSQL **16.2** (pgserver bundle) |
| TimescaleDB extension | **Not installed** (`timescale: false` in restore test) |

### Row counts (live, read-only)

| Table / metric | Count |
|----------------|-------|
| `users` | **2** |
| `devices` | **12** |
| `tags` | **72** |
| `write_audit` | **14** |
| `auth_audit` | **73** |

Evidence: `.phase85/phase95-readonly-probe.json` (read-only SQL probe; no `CREATE TABLE`).

---

## Schema and migrations

### Applied on primary (26 repo migrations)

**25 applied** through platform/hero schema; **0026_push_notifications is already applied** on the live database (supersedes the 8.12 runbook snapshot that listed 0026 as pending).

Last applied application migrations (ordered):

- `0024_holiday_delete`
- `0025_telemetry_alarms_events`
- **`0026_push_notifications`**

**Push tables present:** `push_user_preferences`, `push_device_tokens`, `push_delivery_log`.

### Pending / optional

| Migration | Status |
|-----------|--------|
| **`0002_timescale`** | **Pending** — requires **`timescaledb`** extension (`migrate: requires-extension timescaledb`). Embedded pgserver **does not** ship TimescaleDB; with default **`HUB_DB_TIMESCALE=auto`** the hub **skips** 0002 (same as today). **No automatic schema change** from 0002 on acceptance startup unless Timescale is installed and mode is `on`. |

**Unknown migrations:** none (`unknown: []`).

### Phase 8.19 E2E device preservation

| Check | Live primary |
|-------|----------------|
| `devices` row `dx4laimefmzpbo6vwwvkp` | **Present**, **`enabled = true`** |
| `device_events` for device | **10** rows |
| Fixture JSON | `.phase85/phase819-fixture.json` unchanged on disk |

**Full restore test** of the new backup reported **`devices: 12`** and schema **`0026_push_notifications`**, matching live migration tail and device cardinality (E2E is the incremental device vs pre-819 dump).

---

## Hub startup — automatic database effects

Source: `backend/server.py` → `serve()` → `hub.storage.migrate.migrate()` before `PostgresStore.open()`.

On **authorized** `hub-api` start:

| Action | Modifies DB? | Acceptance expectation |
|--------|----------------|-------------------------|
| **`migrate()`** | Yes, if pending | **Only `0002_timescale` eligible**; **skipped** without Timescale extension |
| **`_applied()`** | Ensures `schema_migrations` table exists | No-op if table already exists |
| **`SchemaTooNew` check** | Read-only | Refuses start if DB newer than code |
| **Upgrade event** | `INSERT` into events | Only if migrations applied in this start |
| **`bootstrap_first_install`** | User/bootstrap rows | **No** — **2 users** already exist |
| **`embedded_database()`** | pgserver start/stop on PGDATA | Starts or attaches to `.phase85/db`; **not** a logical restore |

**Hardware / field control:** `HUB_CONTROL_ENABLED` defaults **`false`**; not set in `.phase85/e2e.env`. Startup logs *control is disabled* — **writes refused** through `ControlService` (`backend/control.py`). **No change in 9.5.**

**Not run on start:** `hub-admin restore-backup`, manual `migrate` CLI, or FCM delivery.

---

## Backup inventory and safety

| File | Size (bytes) | Archive verify | Safe use |
|------|--------------|----------------|----------|
| **`.phase85/phase95-backups/hub-20261219-060650.dump`** | **272534** | **PASS** (74 tables) | **Preferred pre-start baseline** — includes E2E device + 0026 |
| `.phase85/backups-pre-819/hub-20261217-102615.dump` | 261007 | **PASS** (74 tables) | **Pre–Phase 8.19 fixture** — **no E2E device** (see scratch restore) |
| `.phase85/backups-pre-813-20261217-125224/hub-20261217-092226.dump` | 247993 | **PASS** (71 tables) | **Older** — **no 0026**, **no E2E device** |

Scratch restore checks (temporary databases on **same** server, **dropped after** — **primary `postgres` DB untouched**):

| Dump label | `0026` | `devices` count | E2E `dx4laimefmzpbo6vwwvkp` |
|------------|--------|-----------------|----------------------------|
| **live primary** | yes | **12** | **yes** |
| pre-819 | yes | 11 | **no** |
| pre-813 | no | 11 | **no** |

Evidence: `.phase85/phase95-scratch-restore-check.json`.

**Do not** `restore-backup` pre-819 or pre-813 over `.phase85/db` if Phase 8.19+ acceptance data must be kept.

---

## Proposed pre-start backup procedure (operator)

Execute **after authorization to touch the live embedded DB for backup**, **before** first `hub-api` start:

```powershell
cd "d:\Peyman Project\1405\Yaser Mahdiyan - IOT\0. OPC Server"
$env:HUB_DATABASE_URL = "postgresql://postgres@127.0.0.1:<port>/postgres"  # line 4 of .phase85\db\postmaster.pid
# Prefer hub stopped OR pg_dump against a running postgres (read-consistent snapshot).
.venv\Scripts\python.exe -c "from pathlib import Path; from hub.maintenance import backup_database; import os; p=backup_database(os.environ['HUB_DATABASE_URL'], Path('.phase85/phase95-backups')); print(p)"
```

Verify (isolated restore — **does not modify primary**):

```powershell
$env:HUB_DATABASE_URL = "postgresql://postgres@127.0.0.1:<port>/postgres"
.venv\Scripts\python.exe -c "from pathlib import Path; from hub.maintenance import restore_test; import os, json; print(json.dumps(restore_test(os.environ['HUB_DATABASE_URL'], Path('.phase85/phase95-backups/hub-YYYYMMDD-HHMMSS.dump')), indent=2))"
```

Optional: `hub-admin backup --out .phase85\phase95-backups` once CLI failure is understood.

If `HUB_DATA_KEY` is set in the environment, backups may be encrypted (`.dump.enc`); this acceptance tree did **not** use encryption.

---

## Restore-test evidence (Phase 9.5)

**New backup** `hub-20261219-060650.dump`:

```json
{
  "mode": "full",
  "file": "hub-20261219-060650.dump",
  "schema": "0026_push_notifications",
  "rows": {
    "devices": 12,
    "tags": 72,
    "users": 2,
    "write_audit": 14,
    "auth_audit": 73
  },
  "timescale": false
}
```

Audit chain checks in `restore_test` passed (no problems reported).

---

## Recovery procedure (tiered)

### Tier 1 — Normal (no restore)

1. Operator authorizes **`hub-api` start** (single owner of `.phase85/db`).
2. Ensure **fresh logical backup** exists (phase95 dump above or newer).
3. Start:

```powershell
.venv\Scripts\hub-api.exe --config-dir config --env-file .phase85\e2e.env --dev --embedded-db .phase85\db --port 8010
```

4. Confirm `GET http://127.0.0.1:8010/api/health` and `control_enabled: false` in `/api/system` (or health payload per current API).

### Tier 2 — Hub start fails (PG lock / orphan postgres)

1. Stop **only** pgserver `postgres.exe` processes using **`.phase85\db`** (not unrelated Postgres installs).
2. Confirm `postmaster.pid` removed or stale.
3. Retry **one** `hub-api` start (pgserver `cleanup_mode="stop"` in `embedded_database()`).
4. **Do not** delete PGDATA without Tier 3 backup.

### Tier 3 — Logical corruption / need to roll back schema data

1. Stop `hub-api` and embedded postgres.
2. **Choose dump by intent:**
   - **Keep Phase 8.19+ E2E and post-17 Dec work** → restore **`phase95-backups/hub-20261219-060650.dump`** (or newest pre-start dump).
   - **Revert only to pre–8.19 fixture work** → pre-819 dump **drops E2E device** (11 devices) — use only if that loss is acceptable.
   - **Revert push schema** → pre-813 lacks **0026** — breaks push REST tables until `hub-api` migrates again.
3. `hub-admin --embedded-db .phase85\db restore-backup <file> --yes` **only after explicit operator approval** (replaces primary DB contents).
4. Authorized `hub-api` start may then apply any migrations newer than the dump.

**This phase did not run Tier 3 on the primary.**

---

## Exact startup risks (summary)

| Risk | Severity | Mitigation |
|------|----------|------------|
| Unclean PG shutdown | Medium | Graceful hub stop; recovery already completed once |
| Orphan postgres without `hub-api` | Medium | Single owner before SAT; stop stray pgserver if start hangs |
| Blind restore of pre-819/pre-813 | **High** | Use **phase95** (or newer) dump; scratch tests prove E2E loss |
| Auto-`migrate` on start | Low today | Only skipped **0002** pending |
| `HUB_CONTROL_ENABLED` accidentally true | High | Keep unset/false in `e2e.env` |
| Login rate limit after past SAT | Low | In-memory; clears on new `hub-api` process |

---

## Recommended startup command and environment

```powershell
cd "d:\Peyman Project\1405\Yaser Mahdiyan - IOT\0. OPC Server"
.venv\Scripts\hub-api.exe --config-dir config --env-file .phase85\e2e.env --dev --embedded-db .phase85\db --port 8010
```

| Variable | Value |
|----------|--------|
| `HUB_PUBLIC_URL` | `http://127.0.0.1:8010/app` (from `e2e.env`) |
| `HUB_SIGNUP_ENABLED` | `true` |
| `HUB_EMAIL_VERIFICATION` | `off` |
| `HUB_CONTROL_ENABLED` | **unset → `false`** — **hardware control remains disabled** |
| `HUB_DATABASE_URL` | Set by `--embedded-db` |

---

## Unresolved blockers (outside 9.5 DB scope)

1. **`hub-api` not running** — Chrome/SSE/Android live SAT blocked.
2. **`hub-admin.exe` backup/verify** silent failure — use Python `hub.maintenance` until fixed.
3. **`adb` not on PATH** — Android SAT blocked.
4. **FCM staging** — unchanged from Phase 9.3/9.4.

---

## Safety compliance (Phase 9.5)

| Rule | Compliance |
|------|------------|
| No `hub-api` start/restart | **Yes** |
| No modify `.phase85/db` PGDATA files / no primary restore | **Yes** — read-only SQL + `pg_dump` + scratch DBs only |
| No migrations on primary | **Yes** — status via read-only `SELECT` only |
| No `.sim/db` changes | **Yes** |
| Fixture/secrets preserved | **Yes** |
| No `HUB_CONTROL_ENABLED` enable | **Yes** |
| No git operations | **Yes** |

---

## Authorization

Phase 9.5 **does not** authorize hub startup. Proceed to live acceptance only after explicit operator approval (Phase 9.4/9.5 gate) and, recommended, a **fresh backup** using the procedure above immediately before start.

**STOP** — await authorization; do not start `hub-api` from this phase.