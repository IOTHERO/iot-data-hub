# IOT HERO — Final Remaining Work Plan (Package S3)

**Date:** 2026-12-19  
**Purpose:** Single prioritized roadmap from current **CODE COMPLETE** baseline to **final acceptance** and **authorized production launch**.  
**Reference:** Gap IDs in `IOT_HERO_MASTER_GAP_ANALYSIS.md`.

**Do not execute blocked gates without explicit operator authorization.**

---

## 1. Consolidated work packages (no micro-phases)

| Package | Theme | Depends on | Delivers acceptance evidence |
|---------|-------|------------|------------------------------|
| **R1 — Traceability** | Commit dirty tree + CI | Operator git approval | Green **ci** on **ubuntu** + windows; SHA recorded (GAP-D-04, GAP-A-10) |
| **R2 — Android release** | G-build → G5 | R1 optional | Fresh signed/near-release APK SHA; `mobile.yml` artifact (GAP-FL-03,07) |
| **R3 — Staging FCM** | G2 + G3 + G4 | R2 APK, device | One notification; delivery `sent` (GAP-FL-04…06, W7) |
| **R4 — Firmware HIL** | Board + OTA matrix | Boards, bench network | OTA plan scenarios; cmd reboot; GSM/LAN samples (GAP-A-02…08, W2, W6) |
| **R5 — Security closure** | Pentest + prod config SAT | R1, prod/staging target | Pentest report; checklist sign-off (GAP-D-05,06, S1-017) |
| **R6 — Production launch** | Deploy + DR | R5, operator | Health, backup/restore drill, monitor (GAP-E-03,04) |
| **R7 — Optional iOS** | Mac + Apple Dev | Product decision | TestFlight smoke (GAP-FL-08) |

**Recommended order:** **R1** ✅ → **R2** partial (CI APK) → **R3 operator session** (G2–G4) ∥ **R4** HIL when boards ready → **R5** → **R6**. **R7** only if iOS required.

**Phase 13 note:** G5 complete @ `22ca775`; next blocking step is **operator G2 + G3 authorization**.

**Phase 14 note:** Internal security bundle **71** + quick **872**; pentest scope + PS checklist ready — execute **R5** (vendor) and **R6** (PS-01–PS-16) on target.

**Phase 15 note:** Final acceptance consolidated in `PHASE_15_MASTER_FINAL_ACCEPTANCE_REPORT.md`. **G-TRACE** (commit P13–P15) precedes claiming CI on latest docs. **DR-01** scratch restore is part of **R6**. Product remains **NOT ACCEPTED**.

**Phase 16 note:** **Implementation READY** at software level (`PHASE_16_FINAL_SOFTWARE_READINESS_REPORT.md`). R1–R7 unchanged but **physical rows** moved to `PHASE_16_DEFERRED_EXECUTION_REGISTER.md` (**EXEC-***). Remaining **software-only** work: `PHASE_16_REMAINING_SOFTWARE_WORK.md` (**SW-01** commit priority).

---

## 2. Package R1 — Traceability and CI evidence

**Objective:** Reproducible build from a named commit; Linux integration proof.

| Step | Owner | Action | Acceptance |
|------|-------|--------|------------|
| R1.0 | Engineering | Apply Phase 11 fixes already in tree: `.gitignore` (`/release/`, `.phase85/`), `ci.yml` `platform` branch | `docs/release/` no longer ignored |
| R1.1 | Engineering | Review dirty tree per `PHASE_11_RELEASE_CANDIDATE_MANIFEST.md` §4–5 | `git status` clean for release branch |
| R1.2 | Engineering | After approval: `PHASE_12_GIT_RELEASE_MANIFEST.md` §4–6 → `git push origin platform` | PR merged or direct push |
| R1.3 | CI | Workflow **ci** job **test (ubuntu-latest)** green | URL + SHA + pytest summary (incl. `test_platform_pentest`, MC UDP) |
| R1.4 | Engineering | Record in tracker | S2-001 → DONE |

**Blockers:** No git write in automation-only sessions.

---

## 3. Package R2 — Android release (G-build, G5)

**Prerequisites:** Flutter SDK; mirror env if blocked; AGP ≥ 9.1.1 (in tree).

| Step | Action | Acceptance |
|------|--------|------------|
| R2.1 | `flutter build apk --release` exit 0 | SHA-256 in tracker; not 2026-12-15 artifact |
| R2.2 | Release keystore configured (not debug) for production | Certificate fingerprint documented |
| R2.3 | G5: CI `mobile.yml` on current commit | Artifact path + hash |

**Blockers:** Engine CDN **403/522** — use CI or VPN/mirror.

---

## 4. Package R3 — Staging FCM (G2, G3, G4)

| Step | Action | Acceptance |
|------|--------|------------|
| R3.1 | Place staging `google-services.json` | G2 |
| R3.2 | Create `.phase85/staging-push.env` (`HUB_FCM_SERVER_KEY`, `HUB_DATA_KEY`); backup DB | G3 |
| R3.3 | **Authorized** hub restart on 8010 | PushRouter live |
| R3.4 | G1 device install approved | APK from R2 |
| R3.5 | Trigger alarm → verify push → DB delivery **sent** | G4 |

**Restrictions:** No FCM send without G3; no prod Firebase in staging.

---

## 5. Package R4 — Firmware hardware acceptance

Execute **`IOT_HERO_OTA_SECURITY_ACCEPTANCE_PLAN.md`** on bench (not production fleet).

| Scenario | Priority | Acceptance |
|----------|----------|------------|
| Hub reboot with inflight module cmd | High | Ack completes after power cycle |
| OTA bad hash / signature | Critical | No boot; rollback if applicable |
| OTA interrupt + failed boot | High | Rollback to known-good |
| LAN W5500 + GSM failover | Medium | Documented reconnect times |
| RS-485 module cmd under load | Medium | No duplicate application |

**Prerequisites:** ESP32 hub + modules; USB/UART; test broker; OTA URL.

---

## 6. Package R5 — Security closure

| Step | Action | Acceptance |
|------|--------|------------|
| R5.1 | Engage third party per `IOT_HERO_THIRD_PARTY_PENTEST_SCOPE.md` | Report with retest |
| R5.2 | Production mirror: no `--dev`, `HUB_API_DOCS=false`, JWT + DATA_KEY, TLS, hook token | Checklist signed |
| R5.3 | Multi-node: document effective rate limits OR deploy single active API | Ops sign-off |
| R5.4 | Close S1-008, S2-002 in register | Evidence links |

---

## 7. Package R6 — Production launch

Follow **`IOT_HERO_PRODUCTION_DEPLOYMENT_RUNBOOK.md`** §0 authorization.

| Step | Acceptance |
|------|------------|
| `deploy/setup.sh` + compose up | `/api/health` ok |
| `hub-validate-config` | 0 errors on prod config |
| Encrypted backup + **isolated** restore test | Timestamped DR record |
| Android production APK + FCM prod project | Separate from staging |
| Firmware OTA policy aligned with signing keys | Maker release record |
| Update **FINAL_ACCEPTANCE_REPORT** | Only if Section 2 criteria PASS or waived |

---

## 8. Remaining work table (all non-DONE items)

| Gap ID | Priority | Status | Package | Acceptance criteria |
|--------|----------|--------|---------|---------------------|
| GAP-A-02 | High | CODE COMPLETE | R4 | HIL reboot + ack |
| GAP-A-04 | Critical | CODE COMPLETE | R4 | Negative OTA tests pass |
| GAP-A-05 | High | CODE COMPLETE | R4 | Rollback demonstrated |
| GAP-A-07 | High | BLOCKED | R4 | GSM module on bench |
| GAP-A-10 | High | OPEN | R1 | Commit + CI green |
| GAP-B-07 | Medium | OPEN | R1 | loadtest re-run post-merge |
| GAP-CW-04 | Medium | CODE COMPLETE | R3 | SSE browser SAT complete |
| GAP-FL-03 | Critical | BLOCKED | R2 | G-build exit 0 |
| GAP-FL-04…06 | Critical | BLOCKED | R3 | G2–G4 |
| GAP-FL-07 | High | OPEN | R2 | mobile CI artifact |
| GAP-MK-01 | Medium | CODE COMPLETE | R6 | Maker browser SAT (optional) |
| GAP-D-04 | High | OPEN | R1 | Ubuntu CI URL |
| GAP-D-05 | High | OPEN | R5 | Pentest report |
| GAP-D-06 | Critical | BLOCKED | R5 | Prod config SAT |
| GAP-D-08 | Medium | OPEN | R5 | Staging off `--dev` |
| GAP-E-03 | Critical | BLOCKED | R6 | Prod deploy executed |
| GAP-E-04 | High | OPEN | R6 | DR drill |
| S1-010, S1-017 | High | BLOCKED/OPEN | R4/R5 | See security register |
| S2-001, S2-002 | High | OPEN/BLOCKED | R1/R5 | CI log; prod SAT |

---

## 9. Objective final acceptance evidence

1. **Green CI** on release commit (ubuntu + windows full pytest).  
2. **Fresh Android APK** SHA + **FCM delivery `sent`** on staging device.  
3. **Firmware HIL** report covering OTA plan + cmd reboot.  
4. **Third-party pentest** with remediation retest.  
5. **Production deploy** health + backup/restore drill.  
6. **FINAL_ACCEPTANCE_REPORT** scorecard: no FAIL for in-scope items (or formal waivers).  
7. **Product owner sign-off** (Section 7 of acceptance report).

**Until then:** Product remains **NOT ACCEPTED**.