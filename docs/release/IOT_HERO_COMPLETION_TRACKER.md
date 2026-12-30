# IOT HERO — Completion Tracker

**Last updated:** 2026-12-20 (Phase 16 software readiness)  
**Verifier:** `platform` @ `15c114e`; P16 `check.py` **872** pass; security **72**; phase6 **20**×2 pass after P16-TEST fix

**Legend (primary — aligns with gap analysis):**  
- **DONE** — implementation and required evidence verified  
- **CODE COMPLETE** — implementation in tree; acceptance evidence incomplete  
- **OPEN** — safe work remains  
- **BLOCKED** — external prerequisite or authorization  
- **NOT REQUIRED** — out of approved scope (justified in `IOT_HERO_MASTER_GAP_ANALYSIS.md`)  

**Legacy shorthand:** CODE ≈ CODE COMPLETE; PARTIAL ≈ OPEN or CODE COMPLETE.

---

## Baseline environment

| Item | Value | Evidence |
|------|-------|----------|
| Staging hub | `http://127.0.0.1:8010`, PID **27480** (may be stale) | Phase 9.6 report |
| Staging DB | `.phase85/db` | Phase 9.5–9.6 |
| Control writes | `HUB_CONTROL_ENABLED=false` | Phase 9.6 |
| Flutter SDK | `D:\Tools\flutter` 3.50.0 | Phase 10.x reports |
| Release APK on disk | `mobile/build/.../app-release.apk` **2026-12-15** | **STALE** — not 10.5 build |
| `google-services.json` | **absent** | Phase 10.3 |
| `.phase85/staging-push.env` | **absent** | Phase 10.3 |
| `docs/release/` | **created 2026-12-19** | this mission |

---

## Package S — Security

| Component | Status | Evidence / blocker |
|-----------|--------|-------------------|
| S1 comprehensive assessment | **DONE** | `IOT_HERO_COMPREHENSIVE_SECURITY_ASSESSMENT.md` |
| Findings register | **DONE** | `IOT_HERO_SECURITY_FINDINGS_REGISTER.md` |
| Pentest + phase1 security pytest | **TESTED** | 51 passed (integration) |
| Quick gate bandit + unit tests | **TESTED** | `check.py --quick --offline` **871** pass (S2 re-run) |
| Push deep-link whitelist fix | **FIXED** | S1-001; Flutter 7/7 |
| MQTT TiTi ACL regression | **TESTED** | `test_hero_mqtt_acl.py` 3/3 |
| S2 production readiness report | **DONE** | `IOT_HERO_PRODUCTION_SECURITY_READINESS_REPORT.md` |
| OTA security acceptance plan | **DONE** | `IOT_HERO_OTA_SECURITY_ACCEPTANCE_PLAN.md` (procedure; no HIL) |
| Third-party pentest scope | **DONE** | `IOT_HERO_THIRD_PARTY_PENTEST_SCOPE.md` |
| Hero getValues / MQTT contract tests | **TESTED** | S1-013; `test_hero_rpc_scope.py` |
| Multi-node rate limit scope test | **TESTED** | S1-018; `test_rate_limit_node_scope.py` |
| Platform pentest integration (local) | **TESTED** | 6 passed — **not** CI substitute |
| Linux CI `test` job log (ubuntu) | **DONE** | `94ae943` / `22ca775`; run 50506152788 |
| Phase 14 security bundle | **DONE** | 71 integration pass; quick **872** |
| External pentest (S1-017) | **OPEN** | scope ready `PHASE_14_PENTEST_READINESS_REPORT.md` |
| Production security SAT (S2-002) | **BLOCKED** | `PHASE_14_PRODUCTION_SECURITY_ACCEPTANCE.md` |
| External pentest | **OPEN** | operator |
| Production security SAT | **BLOCKED** | S2-002; no prod deploy |
| FCM live security SAT | **BLOCKED** | G1–G4 |

---

## Package A — Firmware

| Component | Status | Evidence / blocker |
|-----------|--------|-------------------|
| esp32-hub build | **DONE** | PIO 2026-12-19 after A1; 86.3% flash (`FIRMWARE_BUILD_AND_PROTOCOL_CONFORMANCE_REPORT.md`) |
| TiTiRelay8 build | DONE | same |
| TiTiInput8 build | DONE | same |
| Offline journal / spool | DONE | host + sim tests |
| NVS command restore (pre-send) | CODE | not booted on hardware |
| Cmd inflight survive hub reboot (post-send, pre-ack) | **CODE** | A1 `broker.cpp` + `test_command_recovery.py`; hardware **BLOCKED** |
| NVS `cmdDone` terminal dedup | **CODE** | A1; host model **TESTED** |
| OTA HTTPS + hash | CODE | no OTA download run |
| OTA boot confirm (60 s mark valid) | **CODE** | `hub.ino` / module sketches |
| OTA rollback demo | **BLOCKED** | bad-image HIL required |
| Phase 13 hub PIO build | **DONE** | 2026-12-20 flash 86.3%; bin SHA `a4781c85…` |
| Phase 13 FCM/device SAT | **BLOCKED** | G1–G4 prerequisites |
| Flash encryption | BLOCKED | no fused hardware |
| GSM SIM800L | CODE | no module attached |
| GSM MC60/EC200U | BLOCKED | hardware evidence |
| W5500 LAN | CODE | no cable test |
| RS-485 / Modbus modules | DONE | simulator tests |
| EspHubSim inflight cmd queue | **TESTED** | `test_esp_hub_cmd_inflight.py` |
| Protocol conformance matrix | **DONE** | `IOT_HERO_PROTOCOL_CONFORMANCE_MATRIX.md` |
| Kafka spool quick-gate flake | **DONE** | test sync + `DiskQueue.count` lock |
| MC UDP Linux CI | **OPEN** | ubuntu matrix runs integration; await CI log |
| Uncommitted firmware diff | OPEN | working tree (no commit) |

---

## Package B — Protocol & platform core

| Component | Status | Evidence / blocker |
|-----------|--------|-------------------|
| Device ID rules (platform `d*` + YAML) | DONE | ADR-003, validators |
| MQTT topics / payloads | CODE | `native_device`, docs |
| Pairing mode | CODE | migration 0019, sim |
| Device message rate limit | DONE | `HUB_DEVICE_MSG_RATE` |
| Ownership / tenant boundaries | CODE | pytest platform tests |
| MQTT ACL | **CODE COMPLETE** | `test_hero_mqtt_acl.py` **3/3** (file untracked at HEAD) |
| Phase 6 registry/reliability | **CODE COMPLETE** | `test_phase6_*.py` (untracked; re-run after R1) |
| Load test 1000 devices | PARTIAL | pre-optimization run; re-run OPEN |
| Formal conformance doc | OPEN | extend `platform.md` |

---

## Package C — Applications

### Customer web (Hero `/app/`)

| Feature | Status | Evidence |
|---------|--------|----------|
| Auth / session | DONE | Phase 9.7 Chrome |
| Home / devices / charts | DONE | PNGs 9.7.1 |
| Hero alarms list + active filter | PARTIAL | Toggle in DOM; API filter **PASS**; automated toggle click blocked (C2b) |
| Alarm ack UI (ACTIVE) | **TESTED** | C2b browser — alarm_id **5**, PNGs in `.phase85/phase102b-evidence/` |
| Chart invalid / >31d UI | **TESTED** | C2b PNGs `05-*`, `06-*` (`WEB_BROWSER_SAT_REPORT.md`) |
| Events / commands | DONE | 9.7.1 |
| SSE live updates | PARTIAL | C2b CDP offline **PARTIAL**; 3s reconnect in `core.js` |
| Push settings UI | DONE | 9.9 |
| i18n fa/en | DONE | frontend tests |

### Flutter

| Feature | Status | Evidence |
|---------|--------|----------|
| Parity routes (core) | DONE | phase 8.x parity matrix |
| Unit tests | DONE | **49/49** 2026-12-19 (`flutter test`) |
| FCM client code | CODE | 10.2 PASS |
| Keystore token storage | DONE | 9.9 |
| Release APK (current tree) | BLOCKED | **G-build FAIL** 2026-12-19: engine Maven **403**/ **522**; stale SHA-256 `c1d3a3e4…` dated **2026-12-15** — see `ANDROID_RELEASE_AND_FCM_READINESS_REPORT.md` |
| CI APK path (G5) | OPEN | `mobile.yml` Flutter **3.47.9** vs local **3.50.0**; needs authorized push |
| Device install SAT | BLOCKED | **G1** — `adb devices` empty (SDK adb OK) |
| `google-services.json` | BLOCKED | **G2** |
| `staging-push.env` | BLOCKED | **G3** |
| FCM `sent` on device | BLOCKED | **G4** |
| iOS | BLOCKED | no Mac build |
| Background FCM (app killed) | OPEN | needs device + G4 |

### Maker `/maker/`

| Feature | Status | Evidence |
|---------|--------|----------|
| Products / templates / production / firmware | CODE COMPLETE | `test_maker.py`, `backend/api/maker.py`; browser SAT **OPEN** |
| Provisioning CSV → serial | CODE | `provision.py` tests |
| Firmware metadata | PARTIAL | signing tests in tree |

### Engineering `frontend/`

| Feature | Status | Evidence |
|---------|--------|----------|
| Plant monitoring / plant alarms (separate from customer unified API) | CODE COMPLETE | `frontend/js/views/alarms.js`; C2 report |
| RBAC / audit | CODE | backend tests |
| Control safety | DONE | default deny; staging control off |
| Platform monitor API | CODE | features doc §6 |
| Field device drivers | CODE | CI driver tests |

---

## Package D — Backend & security

| Component | Status | Evidence / blocker |
|-----------|--------|-------------------|
| PostgreSQL schema | DONE | migrations through 0026 on `.phase85/db` |
| Timescale 0002 | N/A | skipped without extension |
| Push token CRUD | DONE | pytest 7+ |
| Push settings | DONE | frontend + API tests |
| PushDelivery queue | DONE | tests |
| PushRouter (live enqueue) | CODE | in tree; hub restart G3 |
| FCM send to Google | BLOCKED | no server key in env |
| `scripts/check.py` full (incl. integration) | OPEN | MC UDP env-specific; ubuntu CI **OPEN** S2-001 |
| **`scripts/check.py --quick --offline`** | **DONE** | **PASS** exit 0 — **871** passed, 2 skipped (S3 re-run ~8.5 min) |
| Prefix 252 + `test_idle_session_expires` | DONE | **253 passed** ~27 min (post D0 Modbus pool fix); see `REGRESSION_STABILIZATION_REPORT.md` |
| Modbus pool regression | DONE | `test_modbus_connection_pool.py` **48/48** |
| Full pytest + integration marker | **CONDITIONAL** | **449 passed**, **2 errors** (MC UDP WinError 10013) — `.phase85/regression-integration.log` |
| Historical `-x` failure | FIXED | Root cause: pymodbus `_connections` leak across backend fixtures |
| bandit / pip-audit | **DONE** | part of `check.py --quick` S3 PASS |
| hub `netsec.py` / `spool.py` | **CODE COMPLETE** | `test_netsec.py`, `test_spool.py` S3 **PASS** (untracked) |

---

## Package E — Production

| Component | Status | Evidence / blocker |
|-----------|--------|-------------------|
| Docker compose stack | CODE | `deploy/docker-compose.yml` |
| Windows bundle install | CODE | `scripts/windows/` |
| Production `.env` | BLOCKED | operator |
| Production deploy executed | OPEN | not authorized |
| Backup/restore on prod | BLOCKED | no prod target |
| Monitoring/alerting | PARTIAL | health_watch, security_watch in code |
| Android release signing | BLOCKED | keystore |
| Firmware release artifacts | PARTIAL | build verified; OTA SAT open |

---

## Gates (staging push — carry forward)

| Gate | Status | Operator action |
|------|--------|-----------------|
| G2 Firebase JSON | BLOCKED | Place `google-services.json`; enable Gradle plugin per `FIREBASE_STAGING.md` |
| G-build | **PARTIAL** | CI APK @ `22ca775` SHA `ded9978f…`; prod sign **BLOCKED** |
| G1 device | BLOCKED | Connect phone; approve install |
| G3 hub secrets | BLOCKED | Create `.phase85/staging-push.env`; backup DB; restart hub |
| G4 one notification | BLOCKED | Trigger alarm; verify `sent` in delivery log |

---

## Defects / accepted limitations (software)

| ID | Summary | Severity | Status |
|----|---------|----------|--------|
| FW-001 | Published MQTT cmds not kept across hub reboot | Low | **CODE** — A1 inflight NVS; HIL **BLOCKED** |
| FW-002 | OTA rollback not demonstrated | Medium | **BLOCKED** — hardware; boot confirm **CODE** |
| PUSH-001 | Stale APK dated 2026-12-15 | High for SAT | G-build |
| PUSH-002 | PushRouter inactive until hub restart | Medium | G3 |
| WEB-001 | Alarm ack UI | Low | **DONE** C2b — re-verify on release |
| IOS-001 | No iOS acceptance | N/A until Mac | BLOCKED |

---

## Change log (tracker)

| Date | Change |
|------|--------|
| 2026-12-19 | Initial tracker from Phase 5–10 reports + git status |
| 2026-12-19 | AGP bumped 9.1.0 → 9.1.1 in `mobile/android/settings.gradle.kts` |
| 2026-12-19 | Created `docs/release/*` master plan + this tracker |
| 2026-12-19 | Package C1 — `ANDROID_RELEASE_AND_FCM_READINESS_REPORT.md`; G-build CDN blocker documented |
| 2026-12-19 | Package C2 — hero alarm active filter; `WEB_AND_MANAGEMENT_ACCEPTANCE_REPORT.md`; frontend **59/59** |
| 2026-12-19 | Package A1 — ESP32 inflight cmds + `cmdDone`; `FIRMWARE_RELIABILITY_ACCEPTANCE_REPORT.md` |
| 2026-12-19 | Package A2/B3 — PIO hub build; esp hub sim; protocol matrix; Kafka flake fix |
| 2026-12-19 | Package S1 — security assessment + register; push deep-link fix; MQTT ACL tests |
| 2026-12-19 | Package S2/D3 — production readiness + OTA plan + pentest scope; hero RPC + rate-limit tests |
| 2026-12-19 | Package S3 — gap analysis + remaining work plan; tracker reconciliation; S3 test re-runs |
| 2026-12-19 | Phase 11 — stabilization reports; gitignore `/release/`; ci `platform`; RC manifest |
| 2026-12-19 | Phase 12 — git manifest RC-12 prepared; CI verification OPEN pending approval |

---

## Package S3 — Consolidated reconciliation

| Deliverable | Status | Reference |
|-------------|--------|-----------|
| Master gap analysis | **DONE** | `IOT_HERO_MASTER_GAP_ANALYSIS.md` |
| Final remaining work plan (R1–R7) | **DONE** | `IOT_HERO_FINAL_REMAINING_WORK_PLAN.md` |
| Protocol `getValues` boundary doc | **DONE** | matrix updated S3 |
| Traceability (commit + CI) | **OPEN** | Package **R1** |

---

## Phase 11 — Repository stabilization

| Deliverable | Status | Reference |
|-------------|--------|-----------|
| Stabilization report | **DONE** | `PHASE_11_REPOSITORY_STABILIZATION_REPORT.md` |
| Release candidate manifest | **DONE** | `RC-11-2026-12-19-platform-dirty` |
| CI acceptance report | **CONDITIONAL** | Local PASS; remote **OPEN** |
| gitignore `docs/release/` fix | **DONE** | `/release/` root-only |
| CI trigger on `platform` | **DONE** | `.github/workflows/ci.yml` |
| Remote CI on candidate SHA | **OPEN** | Authorized push required |

---

## Phase 12 — Git release & CI

| Item | Status | Reference |
|------|--------|-----------|
| Re-audit vs Phase 11 | **DONE** | `PHASE_12_RELEASE_TRACEABILITY_REPORT.md` |
| Git release manifest | **DONE** | `PHASE_12_GIT_RELEASE_MANIFEST.md` |
| CI verification report | **DONE** | `PHASE_12_CI_VERIFICATION_REPORT.md` |
| Operator git approval | **DONE** | 2026-12-19 |
| Final release SHA | **DONE** | tip `22ca775`, body `94ae943` |
| Ubuntu CI on final SHA | **DONE** | **1319** pass @ `94ae943`; green @ `22ca775` |
| Mobile CI (G5) | **DONE** | PASS @ `22ca775`; APK SHA `ded9978f…` (debug sign) |

### Stale APK (do not accept)

| Path | SHA-256 prefix | Valid? |
|------|----------------|--------|
| `.phase85/phase92-apk/app-release.apk` | `36aaa93a…` | **NO** |

---

## Phase 14 — Security hardening

| Item | Status | Reference |
|------|--------|-----------|
| Comprehensive security report | **DONE** | `PHASE_14_COMPREHENSIVE_SECURITY_REPORT.md` |
| Remediation register | **DONE** | `PHASE_14_SECURITY_REMEDIATION_REGISTER.md` |
| PS-01–PS-16 checklist | **DONE** (procedure) | `PHASE_14_PRODUCTION_SECURITY_ACCEPTANCE.md` |
| Pentest readiness | **DONE** | `PHASE_14_PENTEST_READINESS_REPORT.md` |
| Security bundle | **DONE** | **72** integration pass P15 (was **71** P14) |
| Quick gate | **DONE** | **872** passed P15 |
| Git push of P14 docs | **OPEN** | Dirty tree — **G-TRACE** |

---

## Phase 15 — Final acceptance & production readiness

| Deliverable | Status | Reference |
|-------------|--------|-----------|
| Master final acceptance report | **DONE** | `PHASE_15_MASTER_FINAL_ACCEPTANCE_REPORT.md` |
| Requirement evidence matrix | **DONE** | `PHASE_15_REQUIREMENT_EVIDENCE_MATRIX.md` |
| Production readiness report | **DONE** | `PHASE_15_PRODUCTION_READINESS_REPORT.md` |
| Disaster recovery acceptance | **DONE** (procedure + code review) | `PHASE_15_DISASTER_RECOVERY_ACCEPTANCE_REPORT.md` |
| Final remaining gates | **DONE** | `PHASE_15_FINAL_REMAINING_GATES.md` |
| Product accepted | **NO** | **CONDITIONAL** — gates in remaining gates doc |
| DR drill DR-01 | **BLOCKED** | No scratch DB session authorized |
| PS-01–PS-16 executed | **OPEN** | All **OPEN** on live target |
| Pentest S1-017 | **OPEN** | Vendor |
| Git commit P13–FINAL | **DONE** | `88f7f9d` + `06c4eb6` pushed `origin/platform` |
| CI @ closure tip | **DONE** | [50594608631](https://github.com/IOTHERO/iot-data-hub/actions/runs/50594608631) **success** @ `06c4eb6` |

---

## Phase 16 — Software implementation readiness

| Deliverable | Status | Reference |
|-------------|--------|-----------|
| Final software readiness report | **DONE** | `PHASE_16_FINAL_SOFTWARE_READINESS_REPORT.md` |
| Implementation acceptance matrix | **DONE** | `PHASE_16_IMPLEMENTATION_ACCEPTANCE_MATRIX.md` |
| Deferred execution register | **DONE** | `PHASE_16_DEFERRED_EXECUTION_REGISTER.md` |
| Remaining software work | **DONE** | `PHASE_16_REMAINING_SOFTWARE_WORK.md` |
| Engineering implementation verdict | **READY** | Physical/ops **DEFERRED** by owner |
| P16 test stabilization | **DONE** | P16-TEST-01/02 phase6 MQTT races |
| Product final acceptance | **NO** | Use EXEC register for closure |

---

## Help and test center (Persian HANDOVER)

| Item | Status | Reference |
|------|--------|-----------|
| Directory `help and test/` | **DONE** (local) | 149× `.md` Persian center |
| Completion report | **DONE** | `help and test/HELP_CENTER_COMPLETION_REPORT_FA.md` |
| Git commit | **OPEN** | Operator authorization (untracked tree) |