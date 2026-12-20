# Phase 15 — Final Remaining Gates

**Date:** 2026-12-20  
**Baseline:** `platform` @ `15c114e` (remote); release code `22ca775`  
**Product verdict:** **NOT ACCEPTED** until all **Critical** and **High** gates below close with objective evidence.

---

## Gate legend

| Class | Meaning |
|-------|---------|
| **Critical** | Blocks production launch or security sign-off |
| **High** | Blocks final acceptance in named domain |
| **Medium** | Documented limitation; may ship with risk acceptance |

---

## Consolidated gate register

| Gate ID | Title | Class | Status | Owner | Dependency / evidence required |
|---------|-------|-------|--------|-------|--------------------------------|
| **G-TRACE** | Commit P13–P15 artifacts + CI on new SHA | High | **OPEN** | Engineering | Git authorization; green `ci` on tip |
| **G1** | Android device connected | High | **BLOCKED** | Operator | USB + `adb devices` |
| **G2** | `google-services.json` (staging) | Critical | **BLOCKED** | Operator | `docs/mobile/FIREBASE_STAGING.md` |
| **G3** | Staging push env + hub restart | High | **BLOCKED** | Operator | `.phase85/staging-push.env`; DB backup |
| **G4** | FCM delivery `sent` on device | Critical | **BLOCKED** | Operator | G1–G3; one authorized notification |
| **G-build** | Release-signed APK (non-debug) | Critical | **BLOCKED** | Mobile/Ops | Keystore; not CI debug APK `ded9978f…` |
| **G5** | Mobile CI artifact traceability | Medium | **DONE** | — | @ `22ca775` run 50508829450 |
| **HIL-01** | Hub power-cycle cmd inflight | High | **BLOCKED** | Firmware/Ops | Bench hardware |
| **HIL-02** | OTA good image + boot confirm | High | **BLOCKED** | Firmware/Ops | `IOT_HERO_OTA_SECURITY_ACCEPTANCE_PLAN.md` |
| **HIL-03** | OTA bad image / rollback demo | Critical | **BLOCKED** | Firmware/Ops | Authorized flash only |
| **HIL-04** | GSM / LAN live reconnect | Medium | **BLOCKED** | Hardware | SIM/cable |
| **S1-017** | Third-party penetration test | Critical | **OPEN** | Security | Vendor + RoE + report |
| **S2-002** | Production security SAT PS-01–PS-16 | Critical | **OPEN** | Ops/Security | Live target + checklist |
| **PS-01** … **PS-16** | Individual prod controls | Critical–Medium | **OPEN** | Ops | See `PHASE_14_PRODUCTION_SECURITY_ACCEPTANCE.md` |
| **DR-01** | Encrypted backup restore drill (scratch) | High | **BLOCKED** | Ops | Disposable Postgres; not prod |
| **DEPLOY-01** | Authorized production deployment | Critical | **BLOCKED** | Ops | R5/R6 + runbook |
| **LOAD-01** | Post-optimization load test re-run | Medium | **OPEN** | Engineering | Optional capacity sign-off |
| **IOS-01** | iOS build and SAT | N/A | **BLOCKED** | Product | Mac + Apple Dev (if required) |

---

## Exit criteria mapping (Phase 15 §16)

| Exit criterion | Met? | Gate(s) |
|----------------|------|---------|
| Original requirements reconciled | **YES** | `PHASE_15_REQUIREMENT_EVIDENCE_MATRIX.md` |
| Software requirements have objective evidence | **PARTIAL** | Quick + security **PASS**; hardware/runtime gaps |
| Critical/High defects fixed or blocked | **YES** | No hidden Critical code defects; gates listed |
| Customer Web + Flutter workflows accepted | **NO** | G4, G-build |
| Maker + Eng/Ops accepted | **PARTIAL** | Browser SAT open |
| Firmware + protocol verified | **PARTIAL** | Sim/build yes; HIL no |
| Security acceptance with evidence | **NO** | S1-017, S2-002 |
| Independent pentest complete | **NO** | S1-017 |
| FCM real-device acceptance | **NO** | G1–G4 |
| Firmware HIL + OTA rollback demonstrated | **NO** | HIL-02/03 |
| PS-01–PS-16 accepted | **NO** | All OPEN |
| DR drill successful | **NO** | DR-01 |
| Production deployment validated | **NO** | DEPLOY-01 |
| Release SHA + CI traceable | **PARTIAL** | Remote @ `15c114e`; dirty tree |
| No hidden critical items | **YES** | This register |

---

## Recommended closure order

1. **G-TRACE** — commit/push P13–P15; CI green on tip.  
2. **G2 → G3 → G1 → G4** (single operator session) ∥ **HIL-01/02** when bench ready.  
3. **G-build** + production signing policy.  
4. **S1-017** pentest on staging/isolated env per scope.  
5. **DR-01** on scratch; then **PS-01–PS-16** on production candidate.  
6. **DEPLOY-01** with runbook § rollback.

---

## Authorization still required

Git write, hub restart, FCM send, firmware flash/OTA, pentest, prod deploy, prod DB restore, secret rotation — **not** granted by Phase 15.