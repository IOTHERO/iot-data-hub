# Phase 15 — Requirement-to-Evidence Matrix

**Date:** 2026-12-20  
**Baseline:** `platform` @ `15c114e`; release code `22ca775`  
**Classification key:** **VERIFIED PASS** | **CODE COMPLETE** | **TESTED WITH LIMITATIONS** | **OPEN** | **BLOCKED** | **NOT APPLICABLE**

Evidence types: **U** unit/quick pytest, **I** integration pytest, **CI** GitHub Actions, **B** browser SAT, **M** mobile device, **H** hardware HIL, **DOC** procedure only, **OPS** operator execution.

---

## A. Firmware and equipment communication

| Req ID | Requirement | Status | Evidence | Gap |
|--------|-------------|--------|----------|-----|
| A-01 | ESP32 hub firmware builds | **VERIFIED PASS** | PIO P13; 86.3% flash; SHA `a4781c85…` | — |
| A-02 | TiTiRelay8 / TiTiInput8 builds | **VERIFIED PASS** | A2 conformance report | — |
| A-03 | LAN (W5500) connectivity | **CODE COMPLETE** | `firmware/esp32-hub` | Cable test **BLOCKED** H |
| A-04 | GSM (SIM800L) connectivity | **CODE COMPLETE** | `gsm.cpp` | Live SIM **BLOCKED** H |
| A-05 | GSM MC60/EC200U | **BLOCKED** | — | Module evidence |
| A-06 | MQTT client hub ↔ broker | **TESTED WITH LIMITATIONS** | Sim + ingest **I** | Fleet soak **OPEN** |
| A-07 | RS485 / Modbus modules | **VERIFIED PASS** | Sim + relay8 tests **U/I** | Bus timing **BLOCKED** H |
| A-08 | Offline store-and-forward journal | **VERIFIED PASS** | journal + `test_spool.py` **U** | — |
| A-09 | Command persistence (pre-send NVS) | **CODE COMPLETE** | A1 `broker.cpp` + recovery tests **U** | Reboot HIL **BLOCKED** H |
| A-10 | Inflight cmd survive hub reboot | **CODE COMPLETE** | A1 + `test_esp_hub_cmd_inflight.py` **I** | Post-send HIL **BLOCKED** H |
| A-11 | Ack + duplicate prevention (`cmdDone`) | **TESTED WITH LIMITATIONS** | Host model **U** | Module ack H **BLOCKED** H |
| A-12 | OTA HTTPS + hash (+ optional sig) | **CODE COMPLETE** | `broker.cpp`, `firmware_sign.py` | Download run **BLOCKED** H |
| A-13 | OTA boot confirm / rollback | **CODE COMPLETE** | `hub.ino` / sketches | Rollback demo **BLOCKED** H |
| A-14 | Device provisioning USB serial | **VERIFIED PASS** | `provision.py` tests **U** | — |
| A-15 | Device identity in NVS | **CODE COMPLETE** | firmware + platform registry | Manufacturing SAT **OPEN** OPS |
| A-16 | Flash encryption / secure boot | **BLOCKED** | Policy | eFuse **BLOCKED** |
| A-17 | Cleartext HTTP restricted | **VERIFIED PASS** | `hub/netsec.py` + tests **U** | — |

---

## B. Protocol and platform

| Req ID | Requirement | Status | Evidence | Gap |
|--------|-------------|--------|----------|-----|
| B-01 | TiTi `d/{id}/*` telemetry/cmd/ack | **VERIFIED PASS** | native_device, phase 6 **I** | — |
| B-02 | Hero legacy v1 topics / RPC | **VERIFIED PASS** | phase 6/7 tests **I** | — |
| B-03 | Hero `getValues` HTTP cache only | **VERIFIED PASS** | `test_hero_rpc_scope.py` **U** | — |
| B-04 | Device registry + ADR-003 IDs | **VERIFIED PASS** | validators, platform tests **U/I** | — |
| B-05 | Ownership / tenant isolation | **TESTED WITH LIMITATIONS** | platform pentest **I**; push_router **U** | Prod SAT **BLOCKED** OPS |
| B-06 | MQTT ACL cross-device deny | **VERIFIED PASS** | `test_hero_mqtt_acl.py` **U** | Broker hook on EMQX **OPEN** OPS |
| B-07 | Telemetry ingest + history | **VERIFIED PASS** | driver + storage tests **U/I** | — |
| B-08 | Thresholds + telemetry alarms | **VERIFIED PASS** | alarms engine tests **U** | E2E push **BLOCKED** G4 |
| B-09 | Events + command lifecycle | **VERIFIED PASS** | commands API tests **I** | Staging control off |
| B-10 | Customer API + SSE | **TESTED WITH LIMITATIONS** | API tests **I**; SSE **PARTIAL** B | Full offline B |
| B-11 | Hub relay `h/{id}/*` envelope | **VERIFIED PASS** | esp hub sim **I** | — |
| B-12 | Pairing + device rate limits | **CODE COMPLETE** | phase 6 **I** | Firmware reconnect SAT **OPEN** |
| B-13 | Load at 1000 devices | **TESTED WITH LIMITATIONS** | Historical loadtest | Re-run **OPEN** |
| B-14 | Second registry prohibition | **NOT APPLICABLE** | Single registry design | — |

---

## C. Customer applications

### C.1 Customer Web (`/app/`)

| Req ID | Requirement | Status | Evidence | Gap |
|--------|-------------|--------|----------|-----|
| C-01 | Auth / session / logout | **VERIFIED PASS** | Phase 9.7 **B**; API **I** | Re-run on release SHA **OPEN** |
| C-02 | Devices, charts, validation UI | **VERIFIED PASS** | C2b PNGs **B**; frontend **59 U** | — |
| C-03 | Alarms list + active filter | **TESTED WITH LIMITATIONS** | API **I**; toggle **B** partial | — |
| C-04 | Alarm acknowledge | **VERIFIED PASS** | C2b **B** | Release regression **OPEN** |
| C-05 | Events / commands UI | **VERIFIED PASS** | 9.7.1 **B** | — |
| C-06 | SSE live updates | **TESTED WITH LIMITATIONS** | `core.js` 3s retry **DOC** | CDP offline **PARTIAL** B |
| C-07 | Push settings UI | **VERIFIED PASS** | 9.9 tests **U** | Delivery **BLOCKED** G4 |
| C-08 | i18n fa/en RTL | **VERIFIED PASS** | frontend i18n tests **U** | — |
| C-09 | Error / empty / permission states | **TESTED WITH LIMITATIONS** | Static tests **U** | Not exhaustive **B** |

### C.2 Flutter Android

| Req ID | Requirement | Status | Evidence | Gap |
|--------|-------------|--------|----------|-----|
| C-10 | Route / feature parity | **VERIFIED PASS** | Parity matrix; **49** tests **U** P15 | — |
| C-11 | FCM client integration | **CODE COMPLETE** | fcm tests in suite **U** | Runtime **BLOCKED** G2–G4 |
| C-12 | Secure token storage | **VERIFIED PASS** | keystore tests **U** | — |
| C-13 | Account switch / logout tokens | **CODE COMPLETE** | push_registration **U** | Device **BLOCKED** G1 |
| C-14 | Push routing whitelist | **VERIFIED PASS** | S1-001 fix + tests **U** | — |
| C-15 | Charts / alarms / events / commands | **VERIFIED PASS** | screen tests **U** | Live API **M** **BLOCKED** |
| C-16 | Localization | **VERIFIED PASS** | i18n in app **U** | — |
| C-17 | Release APK signed | **BLOCKED** | CI debug APK only **CI** | G-build **BLOCKED** |
| C-18 | FCM receive foreground/bg/killed | **BLOCKED** | — | G4 **M** |
| C-19 | iOS app | **NOT APPLICABLE** | Until product requires Mac | **BLOCKED** |

---

## D. Manufacturer and equipment management

| Req ID | Requirement | Status | Evidence | Gap |
|--------|-------------|--------|----------|-----|
| D-01 | Maker products / versions | **CODE COMPLETE** | `test_maker.py` **I** | Browser SAT **OPEN** B |
| D-02 | Templates + production CSV | **CODE COMPLETE** | maker API **I** | — |
| D-03 | Firmware job workflows | **CODE COMPLETE** | maker + metadata tests **I** | OTA fleet **BLOCKED** H |
| D-04 | Equipment registration + claiming | **CODE COMPLETE** | platform tests **I** | — |
| D-05 | Provisioning line serial | **VERIFIED PASS** | `provision.py` **U** | — |
| D-06 | Access control + audit | **CODE COMPLETE** | RBAC tests **I** | — |
| D-07 | Manufacturer vs customer boundary | **CODE COMPLETE** | Separate `/maker/` routes **DOC** | Pentest **OPEN** S1-017 |

---

## E. Engineering and operations

| Req ID | Requirement | Status | Evidence | Gap |
|--------|-------------|--------|----------|-----|
| E-01 | Engineering plant monitoring UI | **CODE COMPLETE** | `frontend/js/views` **U** | Browser **OPEN** B |
| E-02 | Plant alarms (engineering) | **CODE COMPLETE** | alarms.js + API **I** | — |
| E-03 | Operations dashboard / health | **CODE COMPLETE** | health routes **I** | PS-15 **OPEN** OPS |
| E-04 | RBAC scopes site/area | **VERIFIED PASS** | rbac tests **I** | Prod roles **OPEN** OPS |
| E-05 | Control safety default deny | **VERIFIED PASS** | `control.py` tests **I** | Staging `CONTROL_ENABLED=false` |
| E-06 | Customer vs engineering data paths | **CODE COMPLETE** | API separation **DOC** | — |
| E-07 | Field device drivers (Modbus, etc.) | **VERIFIED PASS** | driver tests vs sim **I** | MC UDP Windows flake env |

---

## F. Backend and infrastructure

| Req ID | Requirement | Status | Evidence | Gap |
|--------|-------------|--------|----------|-----|
| F-01 | Authentication JWT + refresh | **VERIFIED PASS** | security phase1 **I** | PS-01/02 **OPEN** OPS |
| F-02 | Authorization RBAC default deny | **VERIFIED PASS** | pentest suite **I** | — |
| F-03 | PostgreSQL + migrations | **VERIFIED PASS** | db tests **I** | Prod DB **OPEN** OPS |
| F-04 | Timescale hypertables | **NOT APPLICABLE** | Optional 0002 | Env without extension |
| F-05 | Push token CRUD + settings | **VERIFIED PASS** | push API tests **U/I** | — |
| F-06 | PushRouter → PushDelivery | **CODE COMPLETE** | `test_push_router.py` **U** | Live FCM **BLOCKED** G3 |
| F-07 | Rate limiting | **TESTED WITH LIMITATIONS** | rate limit tests **U**; S1-018 per-node **DOC** | Multi-node **OPS** |
| F-08 | CORS / WS guards | **CODE COMPLETE** | guards tests **U** | PS-07 **OPEN** OPS |
| F-09 | Secret redaction in logs | **CODE COMPLETE** | logging_setup **DOC** | Spot check **OPEN** OPS |
| F-10 | Backups encrypted | **CODE COMPLETE** | maintenance.py **DOC** | PS-11 / DR-01 **BLOCKED** |
| F-11 | HA active/standby advisory lock | **CODE COMPLETE** | `ha.py` tests **U** | Deploy topology **OPEN** OPS |
| F-12 | Dependency audit | **VERIFIED PASS** | `check.py` lock + bandit **U** P15 | — |
| F-13 | Docker / Windows deploy assets | **CODE COMPLETE** | deploy/ scripts/ **DOC** | DEPLOY-01 **BLOCKED** |
| F-14 | CI regression | **TESTED WITH LIMITATIONS** | CI @ `15c114e` **CI**; quick **872 U** P15 | Dirty tree not on CI |
| F-15 | Security integration bundle | **VERIFIED PASS** | **72** tests **I** P15 | — |
| F-16 | Independent pentest | **OPEN** | Scope ready **DOC** | S1-017 vendor |
| F-17 | Production PS checklist | **OPEN** | PHASE_14 PS doc **DOC** | S2-002 execution |

---

## Cross-cutting workflows (mission §4)

| WF | Description | Status | Test level reached |
|----|-------------|--------|---------------------|
| WF-1 | Manufacturer product + version | **TESTED WITH LIMITATIONS** | **I** |
| WF-2 | Provision + claim | **TESTED WITH LIMITATIONS** | **I** |
| WF-3 | Device connects to hub | **TESTED WITH LIMITATIONS** | Sim **I**; **H** **BLOCKED** |
| WF-4 | Telemetry publish | **VERIFIED PASS** | **I** |
| WF-5 | Backend store + API | **VERIFIED PASS** | **I** |
| WF-6 | Web + Flutter same state | **TESTED WITH LIMITATIONS** | Web **B**; Flutter **U** only |
| WF-7 | Threshold → alarm | **VERIFIED PASS** | **U/I** |
| WF-8 | Customer alarm info | **TESTED WITH LIMITATIONS** | API **I**; push **BLOCKED** G4 |
| WF-9 | Authorized command | **TESTED WITH LIMITATIONS** | **I**; staging control off |
| WF-10 | Hub delivers command | **CODE COMPLETE** | Sim **I**; **H** **BLOCKED** |
| WF-11 | Module ack | **CODE COMPLETE** | Sim **U**; **H** **BLOCKED** |
| WF-12 | UI command state | **TESTED WITH LIMITATIONS** | **I**; **M/B** partial |
| WF-13 | Connectivity loss/recovery | **CODE COMPLETE** | Sim **I**; **H** **BLOCKED** |
| WF-14 | Offline reconcile | **TESTED WITH LIMITATIONS** | **U/I** |
| WF-15 | Firmware OTA + recovery | **BLOCKED** | **DOC** + **H** |
| WF-16 | Eng/ops authorized view only | **VERIFIED PASS** | **I** pentest/RBAC |

---

## Matrix summary

| Classification | Count (approx.) |
|----------------|-----------------|
| VERIFIED PASS | 35 |
| CODE COMPLETE | 28 |
| TESTED WITH LIMITATIONS | 22 |
| OPEN | 8 |
| BLOCKED | 18 |
| NOT APPLICABLE | 3 |

**Conclusion:** Implementation coverage is **high**; **acceptance** is limited by **BLOCKED** hardware, FCM, pentest, production SAT, and DR drill gates — see `PHASE_15_FINAL_REMAINING_GATES.md`.