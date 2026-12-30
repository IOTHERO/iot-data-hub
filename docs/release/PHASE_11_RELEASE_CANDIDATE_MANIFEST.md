# Phase 11 — Release Candidate Manifest

**Candidate ID:** `RC-11-2026-12-19-platform-dirty`  
**Base SHA:** `a4f380022519e3895035f943a873fc0e9c659d3c`  
**Target branch:** `platform` (then merge policy per team)  
**Status:** **LOCAL ONLY** — not CI-verified; not tagged; not released.

---

## 1. Identity

| Field | Value |
|-------|--------|
| Product | IOT HERO on Industrial IoT Data Hub |
| RC purpose | Traceable source for R2–R6 acceptance (Android, FCM, HIL, pentest, prod) |
| Build host (local evidence) | Windows 10, Python **3.12**, Flutter **3.50.0** |
| Lockfile | `requirements.lock` (check PASS 2026-12-19) |
| Android namespace | `ir.titiswitch.titiswitch` |
| CI Flutter pin (remote) | **3.47.9** (`mobile.yml`) — minor drift vs local 3.50.0 |

---

## 2. Source delta summary

- **111** tracked files modified vs `a4f3800`
- **~47** untracked paths required for product completeness (list §4)
- **Phase 11 meta:** `.gitignore`, `.github/workflows/ci.yml` (platform branch trigger)

**Post-commit expected SHA:** *TBD* — operator records after authorized commit.

---

## 3. Dependency and build metadata

| Component | Version / note |
|-----------|----------------|
| Python | 3.12 (CI + local) |
| Hub package | `pip install -e ".[dev]"` + `requirements.lock` |
| ESP32 hub firmware | PlatformIO env `hub` (A2: flash ~86.3%) |
| Android Gradle Plugin | **≥ 9.1.1** (`mobile/android/settings.gradle.kts`) |
| PostgreSQL tests | pgserver (ubuntu CI / local); Windows service on CI |
| Migrations | `db/migrations/0001` … `0026_push_notifications.sql` (no new files in dirty delta) |

---

## 4. Include in authorized commit (product)

### 4.1 Must include

- All **111** modified tracked paths (firmware, hub, backend, mobile, app, tests, simulators, …)
- Untracked **product** paths from stabilization report §2.3
- Entire **`docs/release/`** (18 markdown reports)
- Phase 11: `.gitignore`, `.github/workflows/ci.yml`

### 4.2 Commit separately or squash per policy

- `docs/mobile/PHASE_*.md` (historical SAT — large but valuable)
- `scripts/phase*.py` (operator SAT helpers)

### 4.3 Must NOT include

| Pattern | Reason |
|---------|--------|
| `.phase85/**`, `.phase811/**` | Local DB, env, APK evidence |
| `**/*.apk`, `**/*.jks`, `**/.env` | Artifacts / secrets |
| `mobile/android/app/google-services.json` | Firebase config |
| `/release/*.zip` | Built bundles |
| `deploy/ca/`, `deploy/.env` | Production secrets |

### 4.4 Separate human review recommended

- Large `firmware/*` diffs (hardware docs coupling)
- `pyproject.toml` dependency changes (if any)
- Customer `app/` + `mobile/` i18n parity

---

## 5. Proposed commit grouping (operator)

| Commit (suggested) | Paths | Message theme |
|--------------------|-------|---------------|
| 1 | `firmware/`, `hub/firmware_cmd_queue.py`, related tests/sim | A1 command recovery + sim |
| 2 | `backend/push_router.py`, push mobile, `app/push*` | PushRouter + FCM client |
| 3 | `tests/` untracked + modified, `simulators/` | Regression |
| 4 | `docs/release/`, `docs/firmware/`, `docs/mobile/` reports | Completion + evidence |
| 5 | `.gitignore`, `.github/workflows/ci.yml` | Phase 11 traceability |

*Single squash commit acceptable if review burden is managed via this manifest.*

---

## 6. Test evidence bound to this RC

| Gate | Result | SHA scope |
|------|--------|-----------|
| `check.py --quick --offline` | **871** pass | dirty @ `a4f3800` |
| Frontend | **59** pass | same |
| Flutter unit | **49** pass | same |
| Integration sample | **21** pass | pentest + push_router + recovery |
| Full `pytest` (integration) | **NOT RUN** locally end-to-end | Await CI |
| `pio run -e hub` | **PASS** per A2 report | re-run optional before tag |

**Browser SAT (C2b)** binds to **pre-dirty** Chrome runs — re-SAT after commit recommended, not blocking RC creation.

---

## 7. Artifact hashes

| Artifact | Hash | Valid for acceptance? |
|----------|------|----------------------|
| `.phase85/phase92-apk/app-release.apk` | SHA-256 `36aaa93ab899cb8ada643e0e4dec7d68d435c4d157b8afb281cfe443870cc3dc` | **NO** — stale |
| CI `titiswitch-flutter-apk` | *none* | Pending G5 push |
| Windows bundle zip | *none* | Tags / dispatch only |

---

## 8. Known limitations on this RC

- PushRouter not active until **G3** hub restart with FCM env.
- FCM Gradle plugin disabled until **G2** JSON.
- Firmware OTA / rollback **CODE COMPLETE** only.
- Rate limits **per-process** (S1-018).
- `docs/release/` was never on remote until commit after gitignore fix.

---

## 9. External gates (post-commit)

1. **Push** to `origin/platform` → `ci` green **ubuntu** + **windows**.  
2. **`mobile` workflow** → artifact SHA (G5).  
3. Operator SAT gates G1–G4, HIL, pentest, prod per remaining work plan.

---

## 10. CI readiness

| Workflow | Trigger (after P11) | Jobs |
|----------|---------------------|------|
| `ci.yml` | push `platform`, PR, tags, schedule | lint, test matrix, loadtest*, package*, docker* |
| `mobile.yml` | push `platform` + `mobile/**` | analyze, test, APK artifact |
| `android.yml` | push `platform` | (legacy app/ path — verify if still used) |

\* loadtest/package/docker: tags or `workflow_dispatch` only.

**Gap closed P11:** `ci.yml` now includes **`platform`** branch (was `main`/`master` only).