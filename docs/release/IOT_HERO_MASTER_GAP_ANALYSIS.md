# IOT HERO — Master Gap Analysis (Package S3)

**Date:** 2026-12-19  
**Baseline:** git `a4f3800` on `platform`, **large dirty working tree** (firmware A1, push 9.9–10.5, `push_router.py`, platform tests, etc.).  
**Verdict:** Product scope is **largely implemented in code**; **final acceptance** is blocked by **external gates** (FCM, CI log, hardware HIL, pentest, production SAT). **NOT COMPLETE / NOT PRODUCTION-READY.**

**Status labels (primary):** **DONE** | **CODE COMPLETE** | **OPEN** | **BLOCKED** | **NOT REQUIRED**

---

## 1. Scope reconstruction (from plan + tracker + code)

Five domains (A–E) plus cross-cutting security (S) match `IOT_HERO_MASTER_COMPLETION_PLAN.md`. IOT HERO is the **customer** surface (`/app/`, Flutter) on the shared **Industrial IoT Data Hub** (`hub-api`, field drivers, engineering `/`, maker `/maker/`).

**Evidence types used:** local pytest/flutter (2026-12-19), phase reports under `docs/mobile/`, `docs/firmware/`, `docs/release/`, code inspection — **not** remote GitHub Actions logs for current dirty tree.

---

## 2. Claim validation (previous PASS statements)

| Prior claim | S3 verification | Qualification |
|-------------|-------------------|---------------|
| `check.py --quick --offline` PASS | **Re-run exit 0** — **871 passed**, 2 skipped | Integration (**451 deselected**) — not full CI |
| Flutter **49/49** | **`flutter test` exit 0** — **49 passed** | Does not include G-build or device FCM |
| Frontend **59/59** | **Re-run exit 0** — **59 passed** | Static rules + parity |
| Push deep-link fix S1-001 | Code + **7** push_registration tests (per S1 report) | — |
| Alarm ack UI **BLOCKED** (master plan C1) | **C2b browser SAT PASS** | Qualify: exercised with ACTIVE alarm; not every locale/route |
| Firmware **BUILD VERIFIED** | A2 PIO **2026-12-19** 86.3% flash | Dirty tree may diverge from HEAD commit |
| Hub reboot cmd survival **FIXED** | **CODE COMPLETE** A1 NVS inflight + **12** host tests | **No hardware reboot test** |
| `getValues` MQTT **OPEN** (protocol matrix) | **NOT REQUIRED** on device MQTT; HTTP **TESTED** | Matrix updated S3 |
| Security **868** pass (final acceptance) | Superseded by **871** (S2/S3) | — |
| Linux CI integration PASS | **No URL/SHA** — **OPEN** S2-001 | Cannot claim |
| Staging hub PID 27480 healthy | **Stale** — not re-verified this session | Operator confirm before reuse |
| Release APK | **STALE** 2026-12-15; debug-signed | **FAIL** for acceptance |

**S3 code/doc correction:** Protocol conformance matrix `getValues` row aligned with S1-013 (no second registry; no MQTT contract change).

---

## 3. Domain A — Firmware and equipment communications

| ID | Status | Component | Requirement | Evidence | Gap / risk | Priority |
|----|--------|-----------|-------------|----------|------------|----------|
| GAP-A-01 | DONE | PIO build hub/8DO/8DI | Compilable release artifacts | A2 report 2026-12-19 | Flash headroom **S1-011** | Medium |
| GAP-A-02 | CODE COMPLETE | MQTT cmd NVS inflight + cmdDone | Survive hub reboot after publish | `broker.cpp`, `test_command_recovery.py`, sim inflight | HIL power-cycle **BLOCKED** | High |
| GAP-A-03 | CODE COMPLETE | Offline journal / spool | Store-and-forward integrity | journal tests, `test_spool.py` | Fleet soak **OPEN** | Medium |
| GAP-A-04 | CODE COMPLETE | OTA HTTPS + SHA-256 + optional sig | No bad image boot | `broker.cpp`, `firmware_sign.py` | Negative OTA **BLOCKED** HIL | Critical |
| GAP-A-05 | CODE COMPLETE | Boot confirm 60s / rollback flag | Failed boot recovery | firmware source | Demo rollback **BLOCKED** | High |
| GAP-A-06 | CODE COMPLETE | RS-485 / module Modbus | Module cmd fan-out | sim + relay8 tests | Timing on real bus **BLOCKED** | Medium |
| GAP-A-07 | CODE COMPLETE | GSM paths SIM800L | AT + reconnect | `gsm.cpp` | MC60/EC200U, live SIM **BLOCKED** | High |
| GAP-A-08 | CODE COMPLETE | W5500 LAN | Ethernet failover | code | Cable test **BLOCKED** | Medium |
| GAP-A-09 | BLOCKED | Secure boot / flash encryption | Manufacturing policy | Phase 5 | Irreversible eFuse **BLOCKED** | Low (policy) |
| GAP-A-10 | OPEN | Dirty tree committed | Traceable release | git status | **Authorized commit** | High |

---

## 4. Domain B — Protocols and platform core

| ID | Status | Component | Requirement | Evidence | Gap | Priority |
|----|--------|-----------|-------------|----------|-----|----------|
| GAP-B-01 | DONE | Device ID / ADR-003 | Single registry | validators, tests | — | — |
| GAP-B-02 | TESTED→DONE | Hero telemetry/RPC topics | TB-style v1 paths | phase 6/7 tests | — | — |
| GAP-B-03 | DONE | TiTi `d/{id}/*` | cmd/ack/telemetry | native_device, ingest | — | — |
| GAP-B-04 | DONE | MQTT ACL hook | Cross-device deny | `test_hero_mqtt_acl.py` 3 | Broker token on deploy **BLOCKED** | High |
| GAP-B-05 | DONE | `getValues` boundary | HTTP cache read only | `test_hero_rpc_scope.py` | Document legacy MQTT expectation | Low |
| GAP-B-06 | CODE COMPLETE | Pairing / rate limits | Abuse resistance | phase 6 tests | Firmware random reconnect SAT **OPEN** | Medium |
| GAP-B-07 | PARTIAL→OPEN | Load 1000 devices | Capacity | historical loadtest | Re-run post home optimization | Medium |
| GAP-B-08 | DONE | Hub relay `h/{id}/*` | Central hub envelope | esp hub sim | — | — |
| GAP-B-09 | NOT REQUIRED | Second device registry | — | — | None in tree | — |

---

## 5. Domain C — Applications

### Customer web (`app/`)

| ID | Status | Requirement | Evidence | Gap | Priority |
|----|--------|-------------|----------|-----|----------|
| GAP-CW-01 | DONE | Auth, i18n, core routes | Phase 9.7, frontend tests | — | — |
| GAP-CW-02 | DONE | Charts, validation UI | C2b PNGs | — | — |
| GAP-CW-03 | DONE | Alarm acknowledge (ACTIVE) | C2b browser | Repeat on merged release | Medium |
| GAP-CW-04 | CODE COMPLETE | SSE live + reconnect | `core.js` 3s retry | Full browser offline SAT **PARTIAL** | Medium |
| GAP-CW-05 | CODE COMPLETE | Push settings UI | 9.9 tests | FCM delivery **BLOCKED** G4 | High |

### Flutter (`mobile/`)

| ID | Status | Requirement | Evidence | Gap | Priority |
|----|--------|-------------|----------|-----|----------|
| GAP-FL-01 | DONE | Unit/route parity | **49** flutter test | — | — |
| GAP-FL-02 | CODE COMPLETE | FCM client integration | 10.2 + fcm tests | — | — |
| GAP-FL-03 | BLOCKED | G-build fresh APK | AGP 9.1.1 fixed | CDN **403/522** | Critical |
| GAP-FL-04 | BLOCKED | G2 `google-services.json` | absent | Operator | Critical |
| GAP-FL-05 | BLOCKED | G3 staging push env + hub restart | absent | Operator | High |
| GAP-FL-06 | BLOCKED | G4 live `sent` delivery | — | Device + G3 | Critical |
| GAP-FL-07 | BLOCKED | G5 mobile CI artifact | `mobile.yml` | No authorized push | High |
| GAP-FL-08 | NOT REQUIRED | iOS acceptance | — | No Mac env | — (until product requires) |

### Maker (`maker/`)

| ID | Status | Requirement | Evidence | Gap | Priority |
|----|--------|-------------|----------|-----|----------|
| GAP-MK-01 | CODE COMPLETE | Products, batches, firmware jobs | API tests | Browser SAT **OPEN** | Medium |
| GAP-MK-02 | CODE COMPLETE | USB provision CSV | `test_provision.py` | Line hardware **BLOCKED** | Medium |

### Engineering (`frontend/`)

| ID | Status | Requirement | Evidence | Gap | Priority |
|----|--------|-------------|----------|-----|----------|
| GAP-EN-01 | CODE COMPLETE | Plant vs customer alarm models | C2 report | Live ops SAT optional | Low |
| GAP-EN-02 | DONE | Control default deny | staging + tests | Prod policy **BLOCKED** | High |

---

## 6. Domain D — Backend, security, integration

| ID | Status | Requirement | Evidence | Gap | Priority |
|----|--------|-------------|----------|-----|----------|
| GAP-D-01 | DONE | Migrations through 0026 | `.phase85/db` reports | Prod apply **BLOCKED** | — |
| GAP-D-02 | CODE COMPLETE | PushRouter enqueue | `test_push_router.py` | Live until G3 restart | High |
| GAP-D-03 | DONE | RBAC + pentest suites | 51 integration (S1 local) | Full tree re-run **OPEN** | Medium |
| GAP-D-04 | OPEN | Ubuntu CI log | workflow defined | S2-001 no URL | High |
| GAP-D-05 | OPEN | External pentest | scope doc | S1-017 | High |
| GAP-D-06 | BLOCKED | Prod secrets/TLS/hooks SAT | readiness report | S2-002 | Critical |
| GAP-D-07 | DOCUMENTED | Multi-node rate limits | S1-018 tests | Shared store **NOT REQUIRED** in code; ops consequence documented | Medium |
| GAP-D-08 | OPEN | `--dev` staging | S1-008 | Operator config | Medium |
| GAP-D-09 | DONE | Cleartext URL policy | `hub/netsec.py`, `test_netsec.py` | — | — |
| GAP-D-10 | CODE COMPLETE | `hub/spool.py` + kafka flake fix | `test_spool.py`, kafka test | — | — |

---

## 7. Domain E — Production and final acceptance

| ID | Status | Requirement | Evidence | Gap | Priority |
|----|--------|-------------|----------|-----|----------|
| GAP-E-01 | CODE COMPLETE | Docker compose + setup.sh | `deploy/` | Not executed | — |
| GAP-E-02 | CODE COMPLETE | Windows bundle scripts | `scripts/windows/` | Not executed | — |
| GAP-E-03 | BLOCKED | Prod deploy + rollback | runbook | Authorization | Critical |
| GAP-E-04 | BLOCKED | Backup/restore on prod target | DR section runbook | Scratch restore test **OPEN** | High |
| GAP-E-05 | CODE COMPLETE | health_watch / security_watch | code | External monitoring **OPEN** | Medium |

---

## 8. Cross-domain workflows (integration spine)

| # | Workflow | Expected | Implementation | Evidence | Missing | Acceptance |
|---|----------|----------|------------------|----------|---------|------------|
| W1 | Provision → register → own → telemetry | Identity bound; tenant isolation | provision, platform ingest, RLS | pytest platform | USB line SAT | Maker CSV + device online |
| W2 | Offline → journal → reconnect → sync | No silent loss | firmware journal, hub spool | unit tests | Power-loss HIL | Measured reconnect latency |
| W3 | Customer cmd → auth → hub → device → ack → UI | End-to-end status | control, commands, MQTT | phase 6, sim | Live control off on 8010 | Staging write with approval |
| W4 | Telemetry → alarm → notify | Route to push/email | alarms, PushRouter | push pytest | FCM **G4** | Delivery `sent` |
| W5 | Alarm ack → backend → UI | Consistent state | hero + plant APIs | C2b ack | SSE reconcile full SAT | UI matches API after reconnect |
| W6 | Firmware release → OTA → boot → rollback | Safe update | maker OTA API, broker OTA | sim partial | HIL matrix | OTA plan executed |
| W7 | FCM register → route → deliver | User-targeted push | push tokens, router | code tests | G1–G4 | Device notification |
| W8 | Manufacturer lifecycle → customer | Ownership transfer | maker + platform | API tests | E2E UI | Browser SAT maker |
| W9 | Engineering fault → ops response | Plant alarms visible | frontend alarms.js | C2 | Optional live SAT | Ops sign-off |
| W10 | Backup → restore → migrate | Recover service | maintenance.py, 9.5–9.6 staging | staging PASS | Prod isolated restore | DR drill record |

---

## 9. Architectural consistency

| Check | Result |
|-------|--------|
| Duplicate device registries | **None** — platform DB + YAML field devices separated by ADR-003 |
| Duplicate alarm APIs | **By design** — plant (`frontend`) vs customer unified hero API; documented in C2 |
| PushRouter vs PushDelivery | **Single queue**; router enqueues on live bus |
| Protocol stacks | Simulator reference; no parallel Hero stack |
| Untracked vs tracked tests | Many security/platform tests **exist on disk** but **not in git at HEAD** — release traceability **OPEN** until commit |

---

## 10. S3 verification log (local)

| Command | Exit | Result | Notes |
|---------|------|--------|-------|
| `scripts/check.py --quick --offline` | 0 | **871** passed, 2 skipped | integration excluded |
| `pytest tests/frontend -q` | 0 | **59** passed | |
| `flutter test` (mobile/) | 0 | **49** passed | Windows socket reusePort warning |
| `pytest test_netsec,spool,hero_mqtt_acl,push_router -q` | 0 | **17** passed | dirty-tree modules |
| `pytest command_recovery + esp_hub inflight + hero_rpc -q` | 0 | **12** passed | |
| Remote CI ubuntu | — | **Not run** | S2-001 |

---

## 11. Consolidated gap count (summary)

| Status | Approx. count |
|--------|----------------|
| DONE | 18 |
| CODE COMPLETE | 22 |
| OPEN | 12 |
| BLOCKED | 16 |
| NOT REQUIRED | 2 |

**Critical path:** GAP-FL-03…06, GAP-D-04/06, GAP-A-04/05 HIL, GAP-E-03, pentest (S1-017).

Historical reports under `docs/release/` and `docs/mobile/` are **preserved**; this analysis supersedes their **status** fields where contradictions were found (see §2).

---

## 12. Phase 15 reconciliation (2026-12-20)

**Superseded for acceptance status by:** `PHASE_15_REQUIREMENT_EVIDENCE_MATRIX.md` (full A–F + workflows).

| P15 re-verification | Result |
|---------------------|--------|
| `check.py --quick --offline` | **872** passed (was 871 S3) |
| Security bundle | **72** passed (was 71 P14) |
| Remote CI | **PASS** @ `15c114e` |
| Gap counts (P15 matrix) | ~35 PASS, ~28 CODE COMPLETE, ~22 LIMITED, ~8 OPEN, ~18 BLOCKED |

**Unchanged critical path:** GAP-FL-03…06, GAP-D-04 (G-TRACE), GAP-A-04/05 HIL, GAP-E-03, S1-017, S2-002 / PS-01–PS-16, DR-01.

---

## 13. Phase 16 — Software readiness (2026-12-20)

**Verdict:** **IMPLEMENTATION READY** — no **SOFTWARE INCOMPLETE** rows in `PHASE_16_IMPLEMENTATION_ACCEPTANCE_MATRIX.md`.

| Re-verification | Result |
|-----------------|--------|
| Quick gate | **872** pass |
| Security bundle | **72** pass |
| Phase 6 MQTT/RPC suite | **20** pass (P16-TEST-01/02 stabilization) |
| Hero MQTT RPC flake | **CLOSED** (test harness race, not protocol defect) |

**Gap status relabel:** Prior **BLOCKED** hardware/FCM/pentest/prod items are **DEFERRED EXEC** — see `PHASE_16_DEFERRED_EXECUTION_REGISTER.md`; they do not indicate missing software implementation at P16 depth.