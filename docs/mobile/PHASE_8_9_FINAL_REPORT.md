# Phase 8.9 — Acceptance documentation release and Windows load-test CI remediation

**Date:** 2026-12-17  
**Branch:** `platform`  
**Final pushed HEAD:** `dd3563b97d5b71ce8b4d4fefa9d9de0ba262ce63`

---

## 1. Commits

| Commit | SHA | Purpose |
|--------|-----|---------|
| Phase 8.8 acceptance docs | `23f568a3d103081c3012ea6093de6bc748a70ee9` | `docs(hero): record phase 8.8 acceptance results` |
| Windows loadtest CI fix | `dd3563b97d5b71ce8b4d4fefa9d9de0ba262ce63` | `fix(ci): use Windows PostgreSQL service for loadtest job` |

---

## 2. Repository safety

| Check | Result |
|-------|--------|
| Branch / upstream | `platform` → `origin/platform` @ `dd3563b` |
| Unrelated paths staged | **None** (only authorized doc files, then `ci.yml`) |
| Excluded local work | **83** modified/untracked paths **preserved** (Category C firmware/hardware, `.phase85/`, Phase 6 WIP) |
| Destructive git | **None** |

---

## 3. Windows loadtest — root cause and fix

### Root cause

The **loadtest** job called `simulators.loadtest` with default `--embedded-db .load/db`, which uses **pgserver `initdb`** on the GitHub **windows-latest** runner. CI log (run **49995631162** @ `9567c61`):

```text
initdb: error: could not change permissions of directory ".../.load/db": Permission denied
```

The **pytest** job on the same runner avoids this by starting the image’s **PostgreSQL Windows service** and setting `HUB_TEST_DATABASE_URL` (documented in `ci.yml`).

### Fix ( `dd3563b` )

In `.github/workflows/ci.yml` **loadtest** job:

1. Start the PostgreSQL service (same pattern as the **test** job).
2. `CREATE DATABASE hub_loadtest` (drop first with `FORCE`) for isolation.
3. Set `HUB_LOADTEST_DATABASE_URL=postgresql://postgres:root@localhost:5432/hub_loadtest` (read by `simulators.loadtest --database-url` default).
4. Run unchanged `200×20` / 120s load test.
5. `DROP DATABASE hub_loadtest` in an `always()` cleanup step.

Scenarios, thresholds, and pass/fail criteria in `simulators/loadtest.py` are **unchanged**.

### Misleading CI run

Workflow dispatch **50007814627** was queued on **`71c10ad`** (before the CI fix landed). **loadtest** still failed with embedded pgserver. **Do not** use that run as verification evidence.

---

## 4. Test evidence

### Local (developer Windows, PostgreSQL via pgserver in pytest)

| Command | Result |
|---------|--------|
| `python -m pytest -q tests/e2e/test_loadtest.py -p no:cacheprovider` | **3 passed** (30.7 s) |

Includes `test_small_run_passes` with real migrated PostgreSQL (`database_url` fixture).

### GitHub Actions @ `dd3563b`

| Run | URL | SHA | Result |
|-----|-----|-----|--------|
| **ci.yml** **50011255058** | https://github.com/IOTHERO/iot-data-hub/actions/runs/50011255058 | `dd3563b` | **success** |

| Job | Conclusion |
|-----|------------|
| lint | success |
| test (ubuntu-latest) | success |
| test (windows-latest) | success |
| **loadtest** | **success** — log: `result: PASS` (200 devices, 4000 tags, 120 s measured) |
| package | success |
| docker | success |

---

## 5. Phase 8.8 acceptance items (unchanged)

| Item | Status |
|------|--------|
| Live FCM delivery | **NOT TESTED** |
| Manual Web / Flutter UI SAT | **NOT TESTED** |
| Production deploy | **NOT DONE** |
| Phase 9 | **NOT STARTED** |

---

## 6. Production readiness (updated)

| Area | Status |
|------|--------|
| Release A/B on `origin/platform` | **PASS** |
| Hero + push automated pytest (prior evidence @ `9567c61`) | **PASS** |
| Full `ci.yml` on `dd3563b` including **Windows loadtest** | **PASS** |
| FCM / manual UI / production ops | **NOT TESTED** / **NOT DONE** |

**Overall Phase 8.9:** **PASS** (documentation published, loadtest CI remediated and verified on GHA).

**Overall production readiness:** **CONDITIONAL** — backend CI and load path are green; operator SAT and FCM configuration remain before production.

---

Phase 8.9 complete. Do not begin Phase 9 without explicit instruction.