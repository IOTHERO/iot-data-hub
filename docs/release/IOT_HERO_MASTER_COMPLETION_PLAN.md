# IOT HERO — Master Completion Plan

**Baseline verified:** 2026-12-20 (Phase 16)  
**Git:** branch `platform`, HEAD `15c114e` (= `origin/platform`); release code `22ca775`  
**Closure tip:** `06c4eb6` on `origin/platform` — CI [50594608631](https://github.com/IOTHERO/iot-data-hub/actions/runs/50594608631).  
**Software verdict:** **IMPLEMENTATION READY** — physical/ops **DEFERRED** (`FINAL_DEFERRED_EXECUTION_REGISTER.md`).

This plan orders work by **dependency**. Status labels: **DONE** (verified), **CODE** (implemented; runtime SAT pending), **BLOCKED** (external prerequisite), **OPEN** (safe to implement next).

---

## Executive summary

| Package | Theme | Overall |
|---------|--------|---------|
| **A** | Firmware & field communication | **CODE** — builds verified 2026-12-15; hardware SAT and two protocol gaps remain |
| **B** | TiTi / IOT HERO protocol & platform core | **CODE** — simulators + pytest; formal conformance doc/tests to extend |
| **C** | Customer web, Flutter, maker, engineering UIs | **CODE** — Phase 8–9 SAT largely automated; Android FCM/iOS/device SAT **BLOCKED** |
| **D** | Backend, data, integration, security | **CODE** — PushRouter 10.4 in tree; staging hub restart + FCM secrets **BLOCKED** |
| **E** | Production deployment | **OPEN** — `deploy/` ready; no authorized production target executed |

**Product declaration:** **NOT COMPLETE** until cross-platform workflow SAT (Section 6 below), security closure, and operator-approved production deploy.

---

## 6. Cross-platform integration workflows (acceptance spine)

| # | Workflow | Automated evidence | Runtime / hardware |
|---|----------|-------------------|-------------------|
| 1 | Manufacturer creates product/model | Maker APIs + tests | Staging maker UI SAT partial |
| 2 | Device registered/provisioned | `hub-provision`, factory sim, pytest | USB serial + maker CSV on line |
| 3 | Device connects (MQTT/TCP/HTTP) | `native_device`, EMQX in deploy compose | Physical device on plant broker |
| 4 | Hub receives device data | `hub_relay`, platform drivers | ESP32 hub on LAN |
| 5 | Backend stores telemetry | storage pytest, loadtest history | Staging DB on `.phase85/db` |
| 6 | Customer web shows state | Phase 9.7 Chrome PNGs, pytest | SSE browser reconnect partial |
| 7 | Flutter parity | 49 unit tests; route parity tests | Device install **BLOCKED** |
| 8 | Engineer/ops monitoring | `/`, `/api/system/platform` | Live ops SAT optional |
| 9 | Alarm → push/email | PushRouter + push pytest **12/12** | FCM **G1–G4 BLOCKED** |
| 10 | Authorized command | control layer tests; `control=false` on 8010 | Live write needs approval |
| 11–15 | Offline, queue, reconnect | spool/journal tests; firmware sim | Hardware power-loss not measured |

---

## Package A — Firmware and equipment communication

**Sources:** `docs/firmware/FIRMWARE_FINAL_STATUS.md`, `docs/firmware/PHASE_5_STATUS.md`, `firmware/esp32-hub/`, `firmware/TiTiRelay8/`, `firmware/TiTiInput8/`.

### Dependency order

1. Protocol contracts (Package B) — topic and RPC semantics stable.  
2. Hub firmware (ESP32) — broker, RS-485, store-and-forward journal, OTA path.  
3. Module firmware (8DO, 8DI) — Modbus, portal, cloud sync.  
4. Provisioning (`hub/provision.py`, `simulators/factory_board.py`) — identity on manufacturing line.  
5. Hardware-in-the-loop SAT — boards, GSM, W5500, relays (operator).

### Verified (2026-12-15 / repo tests)

| Item | Status |
|------|--------|
| Hub / Relay8 / Input8 **BUILD VERIFIED** | **DONE** |
| Offline journal, checksum, torn slot | **DONE** (host tests) |
| Command wire states `received` / `done` / `failed` | **DONE** (simulator) |
| OTA HTTPS + SHA-256 check in image | **CODE** (no download executed) |
| Pulse / FC16 / input edge log | **DONE** (simulator) |

### Open (software)

| Item | Priority | Notes |
|------|----------|-------|
| MQTT commands surviving hub reboot after publish | P2 | **CODE COMPLETE** (A1 `broker.cpp` inflight + `cmdDone`); hardware boot **BLOCKED** |
| OTA bad-image rollback demonstrated | P2 | Boot confirm **CODE**; rollback demo **BLOCKED** HIL |
| Flash encryption / secure boot activated | P3 | Phase 5 — not activated on hardware |
| GSM MC60/EC200U on real module | P2 | AT paths built; pins/supply **BLOCKED** |
| W5500 cable test | P2 | **BLOCKED** hardware |

### Tasks

- [x] A1: MQTT command recovery — `hub/firmware_cmd_queue.py`, `tests/hub/test_command_recovery.py`, `broker.cpp`; report `FIRMWARE_RELIABILITY_ACCEPTANCE_REPORT.md`.  
- [x] A2: PlatformIO `hub` build 2026-12-19; sizes in `FIRMWARE_BUILD_AND_PROTOCOL_CONFORMANCE_REPORT.md`.  
- [ ] A3: Hardware SAT checklist per `docs/fa/platform/sat-checklist.md` when boards available.  
- [x] A4: Post-publish cmd persistence (inflight in NVS until module ack).

---

## Package B — TiTi and IOT HERO protocols

**Sources:** `docs/platform.md`, `docs/fa/platform/features-and-status.md`, `simulators/native_device.py`, `tests/hub/test_hero_mqtt_acl.py`, `tests/api/test_phase6_*.py`.

### Tasks

- [x] B1: `docs/release/IOT_HERO_PROTOCOL_CONFORMANCE_MATRIX.md`.  
- [ ] B2: Keep simulator as reference implementation; no duplicate protocol stacks.  
- [x] B3: `EspHubSim` cmd inflight tests + Kafka flake fix; `check.py --quick` re-gated (integration/MC UDP still full CI only).  
- [ ] B4: Pairing mode + device rate limits — implemented per features doc; firmware random reconnect in sim — verify against `todo-smart-home.md`.

**Status:** **CODE** — load test 1000 devices documented; re-run after home-page optimization **OPEN**.

---

## Package C — Applications

### C1 Customer web (`app/`, `/app/`)

**Status:** Phase 9.7.1 **CONDITIONAL** — Chrome SAT **PASS** for most routes; alarm ack UI **BLOCKED** (no ACTIVE row); SSE browser reconnect **NOT TESTED**.

- [x] C1.1: Alarm acknowledge E2E — **C2b PASS** (re-verify on release commit).  
- [ ] C1.2: Browser SSE disconnect/reconnect SAT.  
- [ ] C1.3: Push settings UI — **DONE** (9.9); FCM delivery still **BLOCKED**.

### C2 Flutter (`mobile/`)

**Status:** **CODE** — 49 tests; FCM integrated 10.2; **G-build** failed until AGP ≥ 9.1.1 (fix applied in `settings.gradle.kts` 2026-12-19).

| Gate | Requirement |
|------|-------------|
| G2 | `google-services.json` + enable Google Services plugin |
| G-build | `flutter build apk --release` exit 0 + SHA-256 |
| G1 | ADB device + install approval |
| G3 | `.phase85/staging-push.env`, DB backup, hub restart |
| G4 | One real notification + delivery log `sent` |

- [ ] C2.1: Complete G-build after AGP bump.  
- [ ] C2.2: Operator G2–G4 for staging FCM SAT.  
- [ ] C2.3: iOS build — **BLOCKED** without macOS + signing; do not claim iOS acceptance.

### C3 Maker (`/maker/`)

**Status:** **CODE** — product templates, pairing, 8DO parameters; SAT via automated API tests.

### C4 Engineering dashboard (`/`)

**Status:** **CODE** — RBAC, control safety, platform monitor; staging hub PID **27480** on **8010** (pre–PushRouter restart until G3).

---

## Package D — Backend, data, security

**Sources:** `backend/`, `hub/`, `db/migrations/`, Phase 10.4 `push_router.py`.

### Done in working tree (verify with pytest)

- Push token APIs, secure storage contract, push settings.  
- **PushRouter** — live bus + plant alarm → `PushDelivery.enqueue`.  
- Per-user dedupe for deliveries.

### Open

- [ ] D1: Full `pytest` / `scripts/check.py` on current tree — record in tracker.  
- [ ] D2: Bandit / pip-audit clean on release branch.  
- [ ] D3: Staging hub load `HUB_FCM_SERVER_KEY`, `HUB_DATA_KEY`; restart for PushRouter.  
- [ ] D4: Timescale migration `0002` — optional; skipped on `.phase85/db`.  
- [x] D5: Package **S1** security assessment (`IOT_HERO_COMPREHENSIVE_SECURITY_ASSESSMENT.md`); push deep-link + MQTT ACL regression.

**Production safety:** No migrations, control enable, or broker exposure without explicit target + approval (Mission Section 9).

---

## Package S — Security assessment (S1 — 2026-12-19)

- [x] S1: Findings register, comprehensive report, safe remediations, `check.py --quick --offline` PASS.
- [x] S2 (partial): Production readiness report; OTA acceptance plan; pentest scope; Hero RPC + rate-limit tests; local `test_platform_pentest` **6 passed**.
- [ ] S2 (remaining): Authorized **ci** ubuntu job log; external pentest execution; production checklist sign-off on target env.

---

## Package S3 — Gap reconciliation (2026-12-19)

- [x] S3: Master gap analysis + final remaining work plan; tracker/acceptance reconciliation; protocol matrix `getValues` boundary; S3 verification runs recorded.
- [ ] S3 (operator): Execute consolidated packages **R1–R6** in `IOT_HERO_FINAL_REMAINING_WORK_PLAN.md`.

---

## Phase 11 — Repository stabilization (2026-12-19)

- [x] P11: Inventory (`a4f3800` + 111M/47??), release integrity review, gitignore/CI fixes, RC manifest, local test re-runs.
- [ ] P11 (operator): Authorized commit per manifest; remote **ci** + **mobile** on resulting SHA (`PHASE_11_CI_ACCEPTANCE_REPORT.md`).

**Verdict:** **CONDITIONAL** — traceability fixes in tree; CI acceptance **OPEN**.

---

## Phase 12 — Git release & CI verification (2026-12-19)

- [x] P12: Re-audit vs RC-11; `PHASE_12_GIT_RELEASE_MANIFEST.md` + traceability + CI report; local tests re-run (**871** quick).
- [x] P12 (operator): Commit `94ae943` + push; mobile fix `22ca775`; CI + mobile green on tip.

**Verdict:** **TRACEABILITY COMPLETE** — acceptance gates (FCM, HIL, prod) **OPEN**.

---

## Phase 13 — Android/FCM & firmware acceptance (2026-12-20)

- [x] P13: Source audit; PIO hub build; regression tests; G5 confirmed; G1–G4 **BLOCKED**.
- [ ] P13 (operator): G2→G3→G1→G4 live FCM; firmware HIL per OTA plan.

**Verdict:** **BLOCKED** on external gates — see `PHASE_13_*_ACCEPTANCE_REPORT.md`.

---

## Phase 14 — Security hardening & pentest readiness (2026-12-20)

- [x] P14: Threat model; remediation register; prod security checklist; pentest readiness; S1-018 test extension.
- [ ] P14 (operator): Independent pentest; production PS-01–PS-16 SAT.

**Verdict:** **NOT SECURE** — internal tests pass; external/prod evidence **OPEN**.

---

## Package E — Production readiness

**Sources:** `deploy/docker-compose.yml`, `deploy/setup.sh`, `docs/fa/install-docker-wsl.md`, `docs/backend.md`, `scripts/windows/install.ps1`.

### Deliverable

`IOT_HERO_PRODUCTION_DEPLOYMENT_RUNBOOK.md` (companion file) — procedure only; **execution not authorized** in this mission without operator sign-off.

### Prerequisites (operator)

| Prerequisite | Notes |
|--------------|-------|
| Production domain + TLS | Caddy in compose |
| `deploy/.env` from `setup.sh` | Secrets never in git |
| EMQX + device CA | Device MQTT 8883 |
| PostgreSQL backup bucket | `hub-backups` volume |
| FCM production project | Separate from staging |
| Android release keystore | Not debug APK |
| Apple Developer (iOS) | Out of scope until Mac available |

---

## Execution rules (from mission)

1. Implement missing functionality; do not assessment-only stop.  
2. Distinguish **mock/sim/staging/hardware** in tracker evidence column.  
3. Preserve dirty working tree; no git writes unless requested.  
4. No fabricated PASS for device, FCM, iOS, or production.

---

## Immediate next actions (dependency-safe)

1. **G-build:** Confirm `mobile/android/settings.gradle.kts` AGP **9.1.1**; run release APK build; update tracker SHA-256.  
2. **pytest:** Complete full suite; fix regressions in push/firmware dirty tree.  
3. **Tracker:** Keep `IOT_HERO_COMPLETION_TRACKER.md` current after each verified step.  
4. **Operator:** G2 JSON, G3 env + hub restart when ready for FCM SAT.

---

## Document map

| File | Purpose |
|------|---------|
| `IOT_HERO_COMPLETION_TRACKER.md` | Component-level status and evidence |
| `IOT_HERO_FINAL_ACCEPTANCE_REPORT.md` | Honest product acceptance snapshot |
| `IOT_HERO_PRODUCTION_DEPLOYMENT_RUNBOOK.md` | Production install/rollback |
| `IOT_HERO_COMPREHENSIVE_SECURITY_ASSESSMENT.md` | Package S1 security verdict |
| `IOT_HERO_SECURITY_FINDINGS_REGISTER.md` | Tracked findings S1-001… |
| `IOT_HERO_MASTER_GAP_ANALYSIS.md` | Package S3 gap register A–E + workflows |
| `IOT_HERO_FINAL_REMAINING_WORK_PLAN.md` | Consolidated R1–R7 roadmap |
| `PHASE_11_REPOSITORY_STABILIZATION_REPORT.md` | Dirty-tree audit + P11 fixes |
| `PHASE_11_RELEASE_CANDIDATE_MANIFEST.md` | RC-11 commit manifest |
| `PHASE_11_CI_ACCEPTANCE_REPORT.md` | Local vs remote CI (OPEN) |
| `PHASE_12_RELEASE_TRACEABILITY_REPORT.md` | P12 audit + local tests |
| `PHASE_12_GIT_RELEASE_MANIFEST.md` | Authorized commit/push instructions |
| `PHASE_12_CI_VERIFICATION_REPORT.md` | Remote CI evidence @ `22ca775` |
| `PHASE_13_*_REPORT.md` | FCM, firmware HIL, cross-domain (BLOCKED gates) |
| `PHASE_14_*` | Security, PS checklist, pentest readiness |
| `PHASE_15_MASTER_FINAL_ACCEPTANCE_REPORT.md` | **Final product acceptance verdict (CONDITIONAL)** |
| `PHASE_15_REQUIREMENT_EVIDENCE_MATRIX.md` | Requirement → evidence (authoritative P15) |
| `PHASE_15_FINAL_REMAINING_GATES.md` | Open gates G-TRACE, G1–G4, HIL, S1-017, DR-01, DEPLOY-01 |
| `PHASE_16_FINAL_SOFTWARE_READINESS_REPORT.md` | **Implementation READY** (not final product acceptance) |
| `PHASE_16_IMPLEMENTATION_ACCEPTANCE_MATRIX.md` | Software-level status per domain A–M |
| `PHASE_16_DEFERRED_EXECUTION_REGISTER.md` | EXEC-* physical/ops stage |
| `PHASE_16_REMAINING_SOFTWARE_WORK.md` | SW-01 traceability + optional hardening |
| `help and test/` | مرکز راهنما و آزمون فارسی (HANDOVER) — `HELP_CENTER_COMPLETION_REPORT_FA.md` |