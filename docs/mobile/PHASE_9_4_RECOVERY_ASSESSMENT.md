# Phase 9.4 — Hub recovery preparation and acceptance environment restoration

**Date:** 2026-12-19  
**Scope:** Assessment and preparation only — **hub-api was not started** in this phase (safety).  
**Acceptance hub (target):** `http://127.0.0.1:8010`  
**Database (embedded):** `.phase85/db` (not `.sim/db`)  
**E2E fixture:** `E2E819-0001` / `dx4laimefmzpbo6vwwvkp` — metadata `.phase85/phase819-fixture.json`

---

## Executive summary

| Work package | Result |
|--------------|--------|
| WP-1 Hub recovery assessment | **COMPLETE** (read-only + non-hub diagnostics) |
| WP-2 Chrome SAT preparation | **READY** (sequence documented; **no live Chrome**) |
| WP-3 Android preparation | **READY** (APK verified; **adb not on PATH**; no device) |
| WP-4 FCM readiness | **STOPPED** (prerequisites missing; no sends) |

**Phase 9.4 verdict (this document):** **PREPARED** — live acceptance remains **BLOCKED** until the operator **explicitly authorizes** hub startup (and resolves embedded-PostgreSQL state if startup fails).

---

## Authorization gate (mandatory)

Do **not** execute the proposed startup command or live Phase 9.4 SAT until Peyman (or designated operator) replies with **explicit authorization** to:

1. **Start `hub-api`** on port **8010** with `.phase85` embedded database.
2. Accept that **`hub-api` runs forward migrations on startup** (`backend/server.py` → `migrate()`). If **`0026_push_notifications`** is still pending on `.phase85/db`, startup **will apply it** unless the database is restored from a pre-migration backup. Phase 9.4 **did not** run migrations manually; **authorized startup may change schema**.
3. Optionally **stop orphan embedded PostgreSQL** processes (see §Risks) so only one owner uses `.phase85/db`.

Until authorization: **no** hub start/restart, **no** change to `HUB_CONTROL_ENABLED`, **no** FCM send, **no** live device control, **no** modification of `.sim/db` or E2E fixture files.

---

## WP-1 — Hub recovery assessment

### Why port 8010 is unavailable

| Observation | Detail |
|-------------|--------|
| TCP **8010** | **No listener** (2026-12-19) |
| `hub-api` / `backend.server` process | **Not running** |
| Last documented hub | Phase 8.19: PID **29644**, same CLI flags; machine was shut down after **2026-12-17** |

**Root cause:** Acceptance **`hub-api` is not running**. Port 8010 is free; “unavailable” means **no service bound**, not a port conflict.

### Previous hub process configuration (from runbooks / reports)

Canonical command (repo root, Windows venv):

```powershell
cd "d:\Peyman Project\1405\Yaser Mahdiyan - IOT\0. OPC Server"
.venv\Scripts\hub-api.exe --config-dir config --env-file .phase85\e2e.env --dev --embedded-db .phase85\db --port 8010
```

Equivalent:

```powershell
.venv\Scripts\python.exe -m backend.server --config-dir config --env-file .phase85\e2e.env --dev --embedded-db .phase85\db --port 8010
```

| Item | Value |
|------|--------|
| Config | `config/` (plant YAML; not `.sim/config`) |
| Env file | `.phase85\e2e.env` |
| Embedded PGDATA | **`.phase85\db`** |
| Listen | **127.0.0.1:8010** (default host) |
| Dev mode | `--dev` (JWT secret per run if unset; allows embedded DB) |

### Database path verification

| Check | Status |
|-------|--------|
| Directory `.phase85\db` | **Present** (pgserver PGDATA) |
| `.sim\db` | **Not used** for acceptance (unchanged per safety) |
| Logical backups | `.phase85\backups-pre-819\hub-20261217-102615.dump`; `.phase85\backups-pre-813-20261217-125224\hub-20261217-092226.dump` |

### E2E fixture verification

| Artifact | Status |
|----------|--------|
| `.phase85\phase819-fixture.json` | **Present** — device `dx4laimefmzpbo6vwwvkp`, claim/enabled, prior API e2e mostly **PASS** |
| `.phase85\phase819-device-secret.json` | **Present** (gitignored — do not commit) |

### Environment configuration

**`.phase85\e2e.env`** (committed keys only):

```ini
HUB_SIGNUP_ENABLED=true
HUB_EMAIL_VERIFICATION=off
HUB_PUBLIC_URL=http://127.0.0.1:8010/app
```

| Variable | Expected for acceptance SAT |
|----------|-----------------------------|
| `HUB_CONTROL_ENABLED` | **Not set in `e2e.env`** → default **`false`** (`.env.example`) — **do not enable** without separate approval |
| `HUB_JWT_SECRET` | Optional in `.env`; `--dev` can generate per run if unset (sessions invalidate on restart if secret rotates) |
| `HUB_DATABASE_URL` | **Unset** — supplied by `--embedded-db` at runtime |
| Customer credentials | Operator secure store only (not in repo); use **once** for Chrome SAT |

Workspace **`.env`**: not relied on for acceptance; no `HUB_FCM_SERVER_KEY` validated.

### Embedded PostgreSQL state (critical for recovery)

**2026-12-17 shutdown:** PostgreSQL log shows **fast shutdown request** at 11:49 UTC after laptop/session teardown (connections forcibly closed).

**2026-12-19 assessment:**

- A **read-only probe** (`embedded_database(Path('.phase85/db'))`) started pgserver recovery; embedded PostgreSQL may be **partially up** without `hub-api`.
- Example state observed: **`postgres.exe` PID 16980**, listening **127.0.0.1:56280**, `postmaster.pid` status **`starting`** (internal port changes per start).
- Recovery log line: `database system was interrupted; last known up at 2026-12-17 11:47:43 GMT` — pgserver must complete **crash recovery** before `hub-api` is healthy.

**Migrations (pending vs applied):**

| Source | Claim |
|--------|--------|
| `PHASE_8_12_PHASE85_MIGRATION_RUNBOOK.md` (2026-12-17) | Applied through **0025**; **0026** pending |
| `PHASE_8_11_FINAL_REPORT.md` | Push HTTP **500** without **0026** |
| Later phases (8.19–9.2) | Hub ran successfully for hero/SSE/API work — **0026 may have been applied on a prior hub start**; **not confirmed** while PG is in recovery without `hub-api` |

**Phase 9.4 did not run** `hub-admin migrate --dry-run` successfully (embedded PG not in a clean stopped/owned state; probe timed out during recovery).

**On authorized `hub-api` start:** `migrate()` runs automatically and applies any pending migrations (see authorization gate).

### Health check (after authorized start)

```powershell
Invoke-RestMethod http://127.0.0.1:8010/api/health
```

Expected: JSON with **`status: ok`** (`backend/api/system.py`). Health is exempt from API rate limiting (`backend/app.py`).

Customer Web entry: `http://127.0.0.1:8010/app/` (`HUB_PUBLIC_URL`).

### Proposed startup procedure (execute only after authorization)

1. **Optional but recommended:** Ensure **only one** owner of `.phase85\db`:
   - If an orphan `postgres.exe` from pgserver is running but **8010 is down**, stop that process **or** let `hub-api --embedded-db` reuse pgserver `cleanup_mode="stop"` (see `backend/server.py`). If start fails with timeout/PID lock, stop orphan postgres and retry **once**.
2. From repo root, run the **exact startup command** above in a dedicated terminal (foreground for SAT).
3. Wait until `GET /api/health` succeeds.
4. Confirm log line: `control is disabled (HUB_CONTROL_ENABLED=false)` if control must stay off.
5. If log shows `database upgraded to …`, note applied migration IDs (especially **0026**) in the next acceptance report.

### Risks and rollback

| Risk | Mitigation |
|------|------------|
| Interrupted PGDATA (unclean shutdown) | First start may take longer (recovery); retry once after clearing orphan process |
| Stale / duplicate embedded postgres | Stop orphan pgserver postgres before restart; never delete PGDATA without backup |
| Auto-migration on startup | Backup first if you must preserve pre-0026 schema; otherwise accept 0026 for push API tests |
| Login **HTTP 429** after past SAT | In-memory throttle clears on **hub process restart** (documented in Phase 9.3) — use **single login** during Chrome SAT |
| `HUB_CONTROL_ENABLED=false` | Command write SAT stays **rejected_disabled** (expected); do not enable for routine Web SAT |
| JWT secret rotation in `--dev` | Refresh may log user out if secret regenerated |

**Rollback (database):** With **hub-api stopped**:

```powershell
.venv\Scripts\hub-admin.exe --embedded-db .phase85\db restore-backup .phase85\backups-pre-819\hub-20261217-102615.dump --yes
```

Per Phase 8.19 — restores pre–Phase 8.19 fixture work; use only if recovery corrupts data.

**Rollback (stop hub):** Terminate the `hub-api`/`python` process bound to 8010 only (do not delete `.phase85\db`).

---

## WP-2 — Chrome SAT preparation (not executed live)

**References:** `docs/mobile/PHASE_8_15_WEB_MANUAL_SAT.md`, Phase 9.3 §429.

### Minimal sequence (W1, W4, W5, W10, W11)

**Principles:** One browser profile; **one** successful login; no scripted login loops; respect `retry_after_s` if 429 appears.

| Order | Row | Steps | Notes |
|-------|-----|-------|-------|
| 0 | — | `GET /api/health` → ok | Gate before UI |
| 1 | **W1** | Open `http://127.0.0.1:8010/app/#/login` → sign in → hard refresh | Session/cookies must survive refresh |
| 2 | **W4** | Navigate to hero telemetry chart → choose **preset** range (e.g. 24 h) | Confirm network: history API 200, chart renders |
| 3 | **W5** | Enter invalid range or **>31 days** | Expect localized `hero.range_*` (no extra login) |
| 4 | **W10** | Keep hero open; trigger alarm/state change | Options: (a) operator MQTT/sim if configured, (b) API/threshold path used in Phase 8.x, (c) after login: `scripts/phase820_sse_sat.py` / ingest helpers **without** repeated login |
| 5 | **W11** | DevTools → Network **Offline** (or OS airplane mode briefly) → restore | Expect offline banner/shell or i18n error; recover without stale secrets |

**Do not** run automated SAT scripts that call `POST /api/auth/login` in a loop (Phase 9.2/9.3).

**Supporting API smoke (after hub up, optional):**

- `scripts/phase92_sat_api.py` — platform API rows (use existing session token if script supports env; avoid login spam).
- `scripts/phase820_sse_sat.py` — SSE reliability.
- `scripts/phase822_hero_api_smoke.py` — hero API.

---

## WP-3 — Android acceptance preparation

| Check | Result (2026-12-19) |
|-------|---------------------|
| CI APK on disk | `.phase85\phase92-apk\app-release.apk` — **present** |
| SHA-256 | **`36aaa93ab899cb8ada643e0e4dec7d68d435c4d157b8afb281cfe443870cc3dc`** (**PASS**, matches Phase 9.2) |
| Package / version | `ir.titiswitch.titiswitch` **1.0.0** (code **1**) |
| `adb` on PATH | **Not found** on this workstation |
| Connected device/emulator | **Not checked** (adb unavailable) |

**When adb is available and a device is attached (authorized SAT only):**

```powershell
adb devices
adb install -r ".phase85\phase92-apk\app-release.apk"
adb shell am start -n ir.titiswitch.titiswitch/.MainActivity
```

Point app base URL to `http://127.0.0.1:8010` per mobile build/docs. **Do not** install until device present; **no** firmware flash or security setting changes.

---

## WP-4 — FCM readiness (recheck)

Inspection only — **no** notifications sent; **no** invented credentials.

| Prerequisite | Status |
|--------------|--------|
| Staging Firebase project | **Not configured** on workstation |
| `HUB_FCM_SERVER_KEY` | **Not set** (`.env.example` placeholder only) |
| `HUB_DATA_KEY` | Not validated (hub down) |
| DB **0026** (`push_*` tables) | **Unknown** until hub starts / migration status queried |
| `firebase_messaging` in `mobile/pubspec.yaml` | **Absent** — stub `mobile/lib/core/push.dart` |
| `google-services.json` (staging) | **Not in repo** |
| Test handset + Play services | **None** |

Resume FCM SAT only after operator supplies staging secrets and Flutter FCM wiring (Phase 9.0 roadmap).

---

## Safety constraints compliance (Phase 9.4)

| Constraint | Compliance |
|------------|------------|
| No hub start/restart without authorization | **Yes** — `hub-api` not started |
| No `HUB_CONTROL_ENABLED` change | **Yes** |
| No real device control commands | **Yes** |
| No `.sim/db` changes | **Yes** |
| No manual migrations | **Yes** — note automatic migrate on future authorized start |
| E2E fixture preserved | **Yes** |
| No FCM production / send | **Yes** |
| No deploy / git commit push reset clean stash | **Yes** |

---

## Next steps (operator)

1. **Authorize** hub startup per §Authorization gate.
2. Run proposed startup command; confirm `/api/health`.
3. Execute Chrome minimal SAT (§WP-2); record in next phase report.
4. Install Android CI APK when `adb` + device available.
5. Optionally supply FCM staging env for push E2E (out of scope until wired).

**STOP:** Phase 9.4 ends with this assessment. Live SAT is **Phase 9.4 execution** (or 9.5) after explicit go-ahead.