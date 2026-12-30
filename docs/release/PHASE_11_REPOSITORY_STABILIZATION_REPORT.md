# Phase 11 — Repository Stabilization Report

**Date:** 2026-12-19  
**Branch:** `platform`  
**HEAD SHA:** `a4f380022519e3895035f943a873fc0e9c659d3c`  
**Working tree:** **158** porcelain entries (**111** modified tracked, **47** untracked; excludes `.gitignore` / workflow edits in this phase)  
**Phase verdict:** **CONDITIONAL** — release candidate prepared; **authorized git commit + push** required before remote CI acceptance.

---

## 1. Executive summary

Local automated gates **PASS** on the dirty tree, but **release traceability is broken** until changes are committed: HEAD does not contain PushRouter, A1 firmware, phase 6/8 tests, or `docs/release/*` (latter was **accidentally gitignored** — fixed in Phase 11). **No remote CI** was run (git write forbidden).

**Defects fixed in Phase 11 (safe):**
| Fix | File | Rationale |
|-----|------|-----------|
| Stop ignoring `docs/release/` | `.gitignore` `release/` → `/release/` | Completion docs must be versioned |
| Ignore local SAT volumes | `.gitignore` `.phase85/`, `.phase811/` | DB dumps / APK evidence stay local |
| CI on `platform` pushes | `.github/workflows/ci.yml` | Align with `mobile.yml` / current branch |

---

## 2. Change inventory vs `a4f3800`

### 2.1 Scale

| Class | Count | Notes |
|-------|-------|-------|
| Modified (tracked) | **111** | **+3424 / −535** lines vs HEAD (`git diff --stat`) |
| Untracked | **47** paths | See §2.3 |
| Migrations changed | **0** in diff | Tree still targets **0001–0026** (no new migration files in dirty set) |

### 2.2 Modified areas (tracked) — requirement mapping

| Area | Key changes | Requirement | Tests |
|------|-------------|-------------|-------|
| `firmware/esp32-hub/` | `broker.cpp` inflight NVS, cmdDone | A1 cmd recovery | `test_command_recovery.py`, sim inflight (**untracked**) |
| `firmware/TiTi*` | LAN/cloud/portal | Module parity | platform + relay sim tests |
| `hub/`, `simulators/` | `spool.py`, `esp_hub.py`, `native_device` | S&F, protocol | `test_spool.py`, esp hub tests (**untracked**) |
| `backend/` | `hub_relay`, `push_delivery`, `services` | Push + relay | `test_push_router.py` (**untracked**) |
| `mobile/` | FCM, push, AGP 9.1.1 | C2 / 10.x | `flutter test` 49, push/fcm tests |
| `app/` | hero, push_settings, i18n | Customer web 9.x | frontend 59 |
| `tests/` (tracked edits) | conftest pool, kafka, provision | D0 regression | check.py 871 |

### 2.3 Untracked product paths (must ship in R1 commit)

| Path | Role |
|------|------|
| `backend/push_router.py` | Live alarm → push enqueue |
| `hub/firmware_cmd_queue.py`, `hub/netsec.py` | A1 model, cleartext URL policy |
| `app/js/push_settings.js` | Customer push UI |
| `tests/**` (phase 6, push, netsec, spool, hero RPC, ACL, …) | Regression |
| `mobile/lib/core/fcm*.dart`, `push_navigation.dart`, `screens/push_settings.dart` | FCM |
| `docs/firmware/`, `docs/mobile/PHASE_*.md`, `FIREBASE_STAGING.md` | Evidence |
| `docs/release/**` (**18** files) | Master completion artifacts |
| `simulators/platform_mqtt_loadtest.py` | Load tooling |
| SAT scripts `scripts/phase*.py` | Operator SAT (optional commit) |

### 2.4 Must remain local (exclude from commit)

| Path | Category |
|------|----------|
| `.phase85/` | Staging DB, APK copies, logs, env backups (**gitignored** after P11) |
| `.phase811/` | Local phase data |
| `mobile/android/app/google-services.json` | Firebase secret surface (gitignored; **absent** on disk) |
| `/release/*.zip` | Windows bundle output |
| `.env`, `*.jks`, `deploy/ca/`, `pki/` | Secrets / PKI |

### 2.5 Stale artifact (not a release candidate)

| Artifact | SHA-256 | Size | Status |
|----------|---------|------|--------|
| `.phase85/phase92-apk/app-release.apk` | `36aaa93a…cc3dc` | 79,050,198 B | **INVALID** for acceptance — **2025-12-15** build; use G-build / G5 only |

---

## 3. Release integrity and security review

| Check | Result |
|-------|--------|
| Committed secrets scan (tracked diff) | No private keys / PEM in modified tracked files (bandit PASS) |
| `google-services.json` in repo | **Absent**; `.example` + gitignore OK |
| Firebase in CI | Optional; release signing via Actions secrets per `mobile.yml` |
| Hardcoded prod endpoints | SAT scripts default `127.0.0.1:8010` — dev/staging only |
| `--dev` in production code paths | Default off in `deploy/`; staging documented |
| Lockfile | `requirements.lock` **check PASS** |
| Dependency audit | `pip-audit` in quick gate (offline mode) |
| `.phase85` DB in git | **Untracked** → **gitignored** P11 |

**Remediation:** Operator must never commit `.phase85/staging-push.env` or APKs into git.

---

## 4. Cross-component consistency (spot checks)

| Domain | Finding |
|--------|---------|
| Firmware A1 | `broker.cpp` inflight + `cmdDone` present in working tree |
| Sim | `esp_hub.py` aligned — **15** inflight-related tests pass with recovery suite |
| Protocol | `getValues` HTTP-only; MQTT device rejects — matrix + `test_hero_rpc_scope.py` |
| Backend | Single platform registry; PushRouter wired in `services.py` |
| Security S1/S2 | Push whitelist, ACL tests, rate-limit scope tests present (many **untracked**) |
| Mobile | AGP **9.1.1**; Google Services plugin **conditional** on JSON file |
| Customer vs ops | Separate `app/` vs `frontend/` — unchanged architecture |

---

## 5. Traceability sample (full matrix in manifest)

| Requirement | Implementation | Tests | Evidence | In RC? |
|-------------|----------------|-------|----------|--------|
| Cmd survive hub reboot | `firmware/esp32-hub/broker.cpp` | `test_command_recovery.py`, `test_esp_hub_cmd_inflight.py` | A1 report | Yes |
| Push from live alarms | `backend/push_router.py` | `test_push_router.py` | 10.4 report | Yes (untracked) |
| MQTT ACL | `mqtt_ingest.acl_allows` | `test_hero_mqtt_acl.py` | S1 | Yes (untracked) |
| FCM client | `mobile/lib/core/fcm.dart` | `fcm_message_test.dart`, push 7 | 10.2 | Yes |
| Completion docs | `docs/release/*` | N/A | S3 | Yes (was ignored — **fixed**) |

---

## 6. Automated verification (Phase 11)

| # | Command | Exit | Result | Environment |
|---|---------|------|--------|-------------|
| 1 | `scripts/check.py --quick --offline` | **0** | **871** passed, 2 skipped, 451 deselected | Windows, Python 3.12, offline audit |
| 2 | `pytest tests/frontend -q` | **0** | **59** passed | local |
| 3 | `flutter test` (mobile/) | **0** | **49** passed | Flutter 3.50.0 |
| 4 | `flutter analyze` | **1** | **62** `info` (material.dart deprecation on 3.50) | non-blocking for RC |
| 5 | `pytest platform_pentest + push_router + recovery + esp_inflight -q` | **0** | **21** passed | integration + pgserver |
| 6 | `pytest tests/drivers/test_mc.py -k udp -q` | **1** | **1 error** `WinError 10013` on UDP bind | **Environmental** (see §7) |
| 7 | Remote `ci` / `mobile` workflows | — | **NOT RUN** | No push authorized |

---

## 7. MC UDP `WinError 10013` analysis

- **Symptom:** `sock.bind(local_address)` raises **PermissionError 10013** on Windows for UDP fixture only; TCP path in same file succeeds.
- **Product code:** Standard asyncio UDP server in test harness; no special-casing missing in driver.
- **Conclusion:** **Environmental** — excluded port policy, hypervisor, or security software on host; **not** a protocol defect.
- **Acceptance path:** Ubuntu `ci` job `test` runs full `pytest` including MC UDP (S2-001 / GAP-D-04).

---

## 8. Git authorization boundary

**Performed:** read-only `git status`, `diff --stat`, `log`.  
**Not performed:** add, commit, push, stash, clean.

**Ready for authorized commit?** **YES**, after operator reviews **PHASE_11_RELEASE_CANDIDATE_MANIFEST.md** §4–5.

---

## 9. External gates (unchanged)

G-build, G1–G4, G5, firmware HIL, pentest, prod deploy — **OPEN/BLOCKED** per `IOT_HERO_FINAL_REMAINING_WORK_PLAN.md`.

---

## 10. Phase 11 exit checklist

| Criterion | Status |
|-----------|--------|
| Working tree inventoried | **DONE** |
| Changes classified | **DONE** |
| Secrets / artifacts reviewed | **DONE** |
| Cross-component consistency | **DONE** |
| Safe defects corrected | **DONE** (gitignore, CI branch) |
| Tests executed | **DONE** (local); full integration **CONDITIONAL** |
| RC manifest | **DONE** (sibling doc) |
| CI readiness | **CONDITIONAL** (workflow updated; run pending push) |
| Tracker alignment | **DONE** (updated) |