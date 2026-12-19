# Phase 9.6 — Controlled Hub startup and initial health acceptance

**Date:** 2026-12-19  
**Authorization:** User-approved — fresh backup, start hub on `.phase85`, automatic migrate, read-only health only.  
**Hub base URL:** `http://127.0.0.1:8010`  
**E2E fixture:** `E2E819-0001` / `dx4laimefmzpbo6vwwvkp`

---

## Verdict: **PASS**

Backup gate, controlled startup, automatic migration behaviour, read-only health, database/fixture preservation, and **control disabled** were all verified. Expected YAML driver warnings (missing env / unreachable lab IPs) do not affect this phase scope.

---

## 1. Pre-start safety checks

| # | Check | Result |
|---|--------|--------|
| 1 | Repository root / CWD | **PASS** — `D:\Peyman Project\1405\Yaser Mahdiyan - IOT\0. OPC Server` |
| 2 | Intended database | **PASS** — `.phase85\db` |
| 3 | PostgreSQL healthy, not in recovery | **PASS** — `pg_is_in_recovery() = false`, `postmaster.pid` status **ready** (port **56280**) |
| 4 | Phase 8.19 E2E device | **PASS** — `dx4laimefmzpbo6vwwvkp`, **enabled=true** |
| 5 | `HUB_CONTROL_ENABLED` | **PASS** — resolves **`false`** (`Settings.from_env(dev=True)` with `e2e.env` only) |
| 6 | Migration state | **PASS** — 25 application migrations applied (0002 optional pending) |
| 7 | `0026_push_notifications` | **PASS** — already applied |
| 8 | Port 8010 | **PASS** — free before start |
| 9 | Existing hub-api on 8010 | **PASS** — none (prior `hub-api.exe` Start-Process exited immediately; see §Startup) |

Evidence: `.phase85/phase96-backup-gate.json` (`pre` block).

---

## 2. Fresh backup gate (mandatory)

| Step | Result |
|------|--------|
| Create dump via `hub.maintenance.backup_database` | **PASS** |
| File | **`.phase85/phase96-backups/hub-20261219-061005.dump`** (**272534** bytes) |
| Archive verify (`check_backup_archive`) | **PASS** — **74** tables |
| Isolated `restore_test` (scratch DB, not primary) | **PASS** — schema **`0026_push_notifications`**, rows: devices **12**, tags **72**, users **2**, write_audit **14**, auth_audit **73** |

**Not used:** `hub-admin backup` (known silent failure on this host, Phase 9.5).

**Primary `.phase85/db`:** not restored over.

---

## 3. Controlled Hub startup

### Command (approved configuration)

Equivalent to Phase 9.4/9.5 approved line; **effective process**:

```text
.venv\Scripts\python.exe -m backend.server --config-dir config --env-file .phase85\e2e.env --dev --embedded-db .phase85\db --port 8010
```

**Note:** A `Start-Process` on **`hub-api.exe`** with the same arguments exited **immediately** (PID 20208, no listener, no stderr). **`python -m backend.server`** with identical flags started successfully. Operators may use either entrypoint once `hub-api.exe` wrapper issue is diagnosed.

| Item | Value |
|------|--------|
| Startup (local log) | **2026-12-19 09:41:24** (+03:30) |
| **HTTP listener PID** | **27480** (`python.exe` uvicorn) |
| Parent shell PID | 17716 (agent terminal; keeps process alive) |
| Embedded PG | Reused existing postmaster **PID 16980**, port **56280** |
| Config dir | `config` |
| Env file | `.phase85\e2e.env` |
| Embedded DB | `.phase85\db` |
| Port | **8010** |

### Migration / startup logs (application only)

| Event | Result |
|-------|--------|
| `migrate()` on start | **No new versions applied** (no `database upgraded` warning) |
| **`0002_timescale`** | **Skipped** — `skipping 0002_timescale (timescaledb not available)` |
| **`0026_push_notifications`** | **Unchanged** — still in `schema_migrations` after start |
| Control | **`control is disabled (HUB_CONTROL_ENABLED=false): writes are refused`** |
| Hub runtime | `hub started: 12 devices, 72 tags` |
| Uvicorn | `Uvicorn running on http://127.0.0.1:8010` |

Captured in agent terminal session (full driver reconnect warnings for lab YAML devices — expected without secrets/hardware).

### Driver warnings (informational)

Missing env vars and unreachable `192.168.10.x` / `mqtt.kish.local` endpoints — **not** acceptance failures for 9.6.

---

## 4. Initial health acceptance (read-only)

### `GET /api/health`

**HTTP 200**, body:

```json
{
  "status": "ok",
  "role": "active",
  "node": "peyman",
  "version": "0.6.0",
  "database": true,
  "devices": { "total": 12, "online": 1, "offline": 10, "error": 0 }
}
```

| Check | Result |
|-------|--------|
| HTTP success | **PASS** |
| `status: ok`, `database: true` | **PASS** |
| Hub process alive on **8010** | **PASS** — PID **27480** |
| PostgreSQL healthy | **PASS** — not in recovery post-start |
| E2E device present/enabled | **PASS** |
| Row counts unchanged vs backup gate | **PASS** — devices **12**, users **2**, tags **72** |
| Push tables | **PASS** — all three relations present |
| No migration/DB errors on start | **PASS** |
| Login / write / device commands | **Not performed** (per phase rules) |

Evidence: `.phase85/phase96-post-health-db.json`

---

## 5. Control and restrictions

| Rule | Compliance |
|------|------------|
| `HUB_CONTROL_ENABLED=false` | **Yes** — log + settings |
| No hardware control / device commands | **Yes** |
| No primary restore / destructive DB ops | **Yes** |
| No FCM / APK / git / deploy | **Yes** |
| E2E fixture files untouched | **Yes** |

---

## 6. Current state after Phase 9.6

| Component | State |
|-----------|--------|
| **Hub API** | **Running** — `http://127.0.0.1:8010` (PID **27480**) |
| **Customer Web** | `http://127.0.0.1:8010/app/` |
| **Embedded PostgreSQL** | **Running** — `.phase85/db`, port **56280** |
| **Latest backup** | `.phase85/phase96-backups/hub-20261219-061005.dump` |

**Left running** per phase instruction (do not stop unless safety requires).

---

## 7. Blockers / follow-ups (not 9.6 scope)

1. **`hub-api.exe` Start-Process** failed silently — prefer `python -m backend.server` or fix wrapper until diagnosed.
2. **Phase 9.7 Chrome/SSE SAT** — **not started** (await separate instruction).
3. Lab YAML drivers remain offline without env/secrets — normal for acceptance workstation.

---

**STOP** — Phase 9.6 complete. Do not begin browser SAT without separate authorization.