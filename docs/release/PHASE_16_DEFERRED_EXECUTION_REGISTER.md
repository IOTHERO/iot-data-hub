# Phase 16 — Deferred Physical and Operational Execution Register

**Date:** 2026-12-20  
**Policy:** Product owner deferred all rows below to a **later execution stage**. They are **not** software defects when implementation is verified at sim/unit/API level.

**Stage label:** **EXEC** = requires authorized operator session with hardware, devices, or production environment.

---

## Register

| Exec ID | Activity | Preconditions | Procedure (summary) | Expected result | Evidence | Stage |
|---------|----------|---------------|----------------------|-----------------|----------|-------|
| EXEC-01 | Hub firmware flash + power-cycle cmd inflight | ESP32 hub, USB, bench broker | Flash `firmware.bin`; publish cmd; reboot; verify ack | Cmd survives reboot window | Serial log + MQTT trace | **EXEC** |
| EXEC-02 | OTA good image | Hub on bench, HTTPS artifact | Run OTA plan scenario 1 | Boot confirm marks valid | Version + boot log | **EXEC** |
| EXEC-03 | OTA bad image / rollback | Authorized test image | OTA plan negative scenario | Prior partition boots | Boot count / partition | **EXEC** |
| EXEC-04 | LAN cable reconnect | W5500 wired | Disconnect/reconnect Ethernet | `netMode` recovery | Log | **EXEC** |
| EXEC-05 | GSM SIM live | SIM800L/MC module | Power + APN | MQTT reconnect | AT log | **EXEC** |
| EXEC-06 | RS-485 field timing | Relay8 on bus | Modbus command to module | Ack within SLA | Scope trace | **EXEC** |
| EXEC-07 | Android G1 install | USB debug phone | `adb install` CI or release APK | App launches | Screenshot | **EXEC** |
| EXEC-08 | Firebase G2 config | Firebase project | Add `google-services.json` | Build with FCM | Gradle build log | **EXEC** |
| EXEC-09 | Staging push G3 | `.phase85` secrets | `staging-push.env`; backup DB; restart hub :8010 | PushRouter active | Health + env redacted | **EXEC** |
| EXEC-10 | FCM delivery G4 | G7–G9 + alarm | Trigger telemetry alarm; approve send | Delivery `sent` in DB | delivery row + device UI | **EXEC** |
| EXEC-11 | Release-signed APK G-build | Release keystore | `flutter build apk --release` | Non-debug signature | SHA-256 + cert | **EXEC** |
| EXEC-12 | Independent pentest S1-017 | Vendor + RoE | `IOT_HERO_THIRD_PARTY_PENTEST_SCOPE.md` | Report + retest closure | PDF | **EXEC** |
| EXEC-13 | PS-01–PS-16 prod SAT | Production or staging-as-prod | `PHASE_14_PRODUCTION_SECURITY_ACCEPTANCE.md` | Signed checklist | Per-row evidence | **EXEC** |
| EXEC-14 | DR-01 restore drill | Scratch Postgres | Restore latest `.dump.enc`; start hub | Schema + counts OK | Drill timestamp | **EXEC** |
| EXEC-15 | Production deploy DEPLOY-01 | R13 pass, window | `IOT_HERO_PRODUCTION_DEPLOYMENT_RUNBOOK.md` | Health green | Post-deploy checklist | **EXEC** |
| EXEC-16 | Load test 1000 devices LOAD-01 | Staging resources | `hub-loadtest` | SLO met | Report | **EXEC** (optional) |
| EXEC-17 | iOS build IOS-01 | Mac + Apple Dev | Flutter iOS build | TestFlight smoke | Build log | **EXEC** (if in scope) |
| EXEC-18 | Flash encryption / eFuse | Manufacturing policy | Irreversible — separate authorization | Policy met | Factory record | **EXEC** |

---

## Mapping from Phase 15 gates

| P15 gate | Exec ID |
|----------|---------|
| G-TRACE (git push) | **Software** — authorize commit; not physical |
| G1–G4 | EXEC-07–10 |
| G-build | EXEC-11 |
| HIL-01–04 | EXEC-01–06 |
| S1-017 | EXEC-12 |
| PS-01–PS-16 / S2-002 | EXEC-13 |
| DR-01 | EXEC-14 |
| DEPLOY-01 | EXEC-15 |

---

## Responsibility

| Stage owner | Rows |
|-------------|------|
| Firmware / bench | EXEC-01–06 |
| Mobile / operator | EXEC-07–11 |
| Security / vendor | EXEC-12 |
| Ops / DBA | EXEC-13–15 |
| Engineering (optional) | EXEC-16 |
| Product (if iOS) | EXEC-17 |

---

## Important distinction

Completing **Phase 16** means **software implementation readiness** only. Closing **EXEC-*** rows is required for **final product acceptance** per Phase 15 exit criteria, but is **out of scope** for Phase 16 by owner directive.