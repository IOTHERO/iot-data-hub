# Phase 13 — Cross-Domain Integration Report

**Date:** 2026-12-20  
**Verdict:** **PARTIAL** — backend/sim paths tested; mobile↔FCM↔firmware hardware paths **BLOCKED**.

---

## 1. Workflow matrix

| # | Workflow | Implementation | Automated evidence | Runtime / device |
|---|----------|----------------|-------------------|------------------|
| 1 | Customer cmd → hub → device → ack → UI | Control layer + commands + MQTT | phase 6 tests, sim | Staging control off; Flutter UI **not on device** |
| 2 | Telemetry alarm → PushRouter → FCM → Android | `push_router._telemetry_alarm` → `PushDelivery` | push_router pytest | **BLOCKED** G3/G4 |
| 3 | Logout / account switch → token cleanup | `FcmPush.onLogout`, API deregister | push_registration tests | Device **BLOCKED** G1 |
| 4 | Offline → persist → reconnect → recovery | firmware journal + A1 inflight + hub spool | command_recovery, spool tests | Power-loss **BLOCKED** HIL |
| 5 | Firmware OTA → boot → rollback | OTA in `broker.cpp` | sim partial | **BLOCKED** HIL |
| 6 | Push failure → retry → delivery state | `PushDelivery` worker | push API tests | Live FCM **BLOCKED** |

---

## 2. Tenant / account isolation

| Boundary | Mechanism | Tested |
|----------|-----------|--------|
| Push recipients | `user_ids_for_platform_device` / scope RBAC | push_router, platform pentest (CI @ P12) |
| MQTT device topics | `acl_allows` | `test_hero_mqtt_acl.py` |
| Deep links | Whitelist in `push.dart` | Flutter 7 tests (in 49 suite) |

No cross-account routing defect identified in P13 review.

---

## 3. Protocol contracts

TiTi / Hero topics unchanged in P13. `getValues` remains **HTTP-only** to hub cache (not device MQTT).

---

## 4. Defects fixed in Phase 13

**None** — inspection and regression only; prerequisites missing for live gates.

---

## 5. Recommended next package (consolidated)

**R3-operator:** Single session with — G2 JSON → G3 env + **authorized** hub restart → G1 install CI APK `ded9978f…` → G4 one approved notification.

**R4-operator:** Bench HIL per OTA plan on same release SHA **`22ca775`**.

Parallel only after operator scheduling; no micro-phases.

---

## 6. Product statement

IOT HERO is **not** complete, secure, or production-ready.