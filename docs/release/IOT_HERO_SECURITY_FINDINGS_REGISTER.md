# IOT HERO — Security Findings Register (Package S1 + S2/D3)

**Date:** 2026-12-19 (S2 production readiness pass)  
**Method:** Repository code review, existing phase 6/8 security tests, targeted S1/S2 regression runs. No external penetration test, no production access, no destructive testing.

**Status:** OPEN | CONFIRMED | FIXED (S1) | MITIGATED (design) | BLOCKED (evidence) | ACCEPTED

---

| ID | Sev | Component | Title | Status | Safe fix in S1? |
|----|-----|-----------|-------|--------|-----------------|
| S1-001 | **Medium** | Flutter `push.dart` | Push deep-link `route` accepted any `/…` path (test name said “hero only”; mismatch) | **FIXED** | Yes |
| S1-002 | Low | MQTT ACL | Cross-device TiTi topic abuse relies on broker hook + `acl_allows` | **MITIGATED** | Tests added |
| S1-003 | Low | API RBAC | Write to out-of-scope tag previously leaked existence (`rejected_rbac`) | **FIXED** (prior) | — |
| S1-004 | Low | API | OpenAPI/docs without auth in production | **MITIGATED** | `HUB_API_DOCS` off by default |
| S1-005 | **High** | Availability | Historical DB writer drop under load | **FIXED** (prior) | — |
| S1-006 | **High** | Availability | Windows selector 512 socket ceiling | **MITIGATED** | `validate_config` limits |
| S1-007 | **High** | Availability | WinError 10038 dead MQTT socket stopped loop | **FIXED** (prior) | — |
| S1-008 | Medium | Staging | `--dev` hub: ephemeral `HUB_JWT_SECRET`, optional `HUB_DATA_KEY` fallback | **OPEN** (config) | No (operator) |
| S1-009 | Medium | Control | `HUB_CONTROL_ENABLED=false` default; prod must enable deliberately | **MITIGATED** | Policy |
| S1-010 | Medium | Firmware OTA | Bad-image rollback not demonstrated on hardware | **BLOCKED** | No |
| S1-011 | Medium | Firmware | App partition ~86% flash — less margin for signed OTA growth | **OPEN** | Monitor (A2) |
| S1-012 | Low | Firmware OTA | Ed25519 signature required when `S.fwPub` pinned (`broker.cpp`) | **MITIGATED** | CODE |
| S1-013 | Low | Hero RPC | `getValues` is HTTP/cache-only; MQTT device path is `setValues` only | **MITIGATED** | `test_hero_rpc_scope.py` |
| S1-014 | Low | Mobile FCM | Live notification / token routing not SAT on device | **BLOCKED** | G1–G4 |
| S1-015 | Low | CI | `check.py --quick` excludes `@integration` (pentest, platform pentest, MC UDP) | **ACCEPTED** | Full CI |
| S1-016 | Info | Windows CI | `test_mc.py` UDP `WinError 10013` on some hosts | **BLOCKED** (env) | Linux CI |
| S1-017 | Info | Assessment | No independent third-party penetration test | **OPEN** | Operator |
| S1-018 | Low | Rate limit | Per-IP login and device-auth throttles in-memory (per node) | **DOCUMENTED** | `test_rate_limit_node_scope.py` (P14: login IP scope) |
| S1-019 | Low | Push | Notification bodies may include alarm text — users see what server sends | **MITIGATED** | RBAC on source |
| S2-001 | Info | CI | Ubuntu full pytest on release SHA | **DONE** | Phase 12 run 50506152788 (`1319` pass) |
| S2-002 | Info | Production | `deploy/setup.sh` secrets checklist not executed against prod/staging | **BLOCKED** | Operator SAT |

---

## S1-001 — Push deep-link whitelist (FIXED)

| Field | Detail |
|-------|--------|
| **Component** | `mobile/lib/core/push.dart` `routeFromPayload` |
| **Description** | Any string starting with `/` was returned, including protocol-relative `//host` and arbitrary in-app paths not handled by `openPushRoute`. Server push payloads are trusted but FCM data can be influenced if server or account were compromised. |
| **Evidence** | `mobile/test/push_registration_test.dart` expected “hero deep links only”; implementation was broader. |
| **Impact** | Low–Medium: confusing navigation or future handler mistakes; not external URL launch in current `push_navigation.dart`. |
| **Fix** | Whitelist `/hero…`, `/push-settings`, routes containing `alarm`/`alert`; reject `//`. |
| **Tests** | `flutter test test/push_registration_test.dart` → **7/7 PASS** |
| **Hardware** | None |

---

## S1-002 — MQTT cross-device isolation (MITIGATED)

| Field | Detail |
|-------|--------|
| **Component** | `backend/mqtt_ingest.acl_allows`, `/ingest/v1/broker/acl` |
| **Description** | Broker must deny device A publishing to `d/B/cmd` or `v1/device/B/…`. |
| **Evidence** | `acl_allows` prefix checks; `test_platform_pentest.test_device_routes_need_a_credential`; S1 added `tests/hub/test_hero_mqtt_acl.py::test_a_device_cannot_cross_publish_or_subscribe_on_titi_topics` |
| **Impact** | Critical if broken — cross-device command injection |
| **Repro** | Automated ACL unit tests |
| **Prerequisites** | Broker configured to call hub ACL hook with `HUB_BROKER_HOOK_TOKEN` |
| **Fix in S1** | Regression tests only (no code change required) |

---

## S1-008 — Development mode staging (OPEN)

| Field | Detail |
|-------|--------|
| **Component** | `backend/settings.py`, `backend/server --dev` |
| **Description** | Dev mode enables API docs by default; `HUB_DATA_KEY` may derive from JWT secret when unset; sessions invalidated on secret rotation. |
| **Impact** | Medium on staging LAN if treated as production |
| **Remediation** | Production deploy runbook: unset `--dev`, set `HUB_DATA_KEY`, `HUB_JWT_SECRET`, TLS, allowlists |
| **S1** | Documented only — no staging restart |

---

## S1-010 — OTA rollback evidence (BLOCKED)

| Field | Detail |
|-------|--------|
| **Component** | ESP32 hub + modules, bootloader rollback flag |
| **Description** | `esp_ota_mark_app_valid_cancel_rollback()` after 60 s; SHA-256 + optional Ed25519 in `broker.cpp`. Demonstrated bad-image rollback requires hardware HIL. |
| **Impact** | Medium — bricked/ bad flash recovery |
| **S1** | No flash/OTA executed |

---

## S1-013 — Hero `getValues` transport (MITIGATED)

| Field | Detail |
|-------|--------|
| **Component** | `backend/hero_rpc.py`, `backend/mqtt_ingest.publish_command`, `simulators/native_device.py` |
| **Description** | Reads use HTTP RPC against hub live cache with owner RBAC. Device MQTT RPC implements **`setValues` only**; `getValues` on device returns `success: false`. |
| **Impact** | Low — confusion for legacy clients expecting MQTT read RPC |
| **Tests** | `tests/hub/test_hero_rpc_scope.py` (3); integration `test_hero_rpc_get_values_reads_cache` |
| **S2** | Documented in `IOT_HERO_PRODUCTION_SECURITY_READINESS_REPORT.md` §6 |

---

## S1-018 — Per-node rate limits (DOCUMENTED)

| Field | Detail |
|-------|--------|
| **Component** | `backend/guards.RateLimiter`, `backend/auth.py`, `backend/api/ingest.py` |
| **Description** | All throttles are in-process; HA or horizontal scale multiplies effective budgets unless a shared store is added outside this repo. |
| **Tests** | `tests/hub/test_rate_limit_node_scope.py` |
| **Remediation** | Single active API + proxy client IP, or future Redis-backed limiter (deployment decision) |

---

## Entries mapped from `docs/security-assessment.md` (phase 6)

Findings **S1-003** through **S1-007** remain valid; fixes are in tree and covered by `tests/api/test_pentest.py` and load tests.

---

## Phase 15 register reconciliation (2026-12-20)

No new findings opened in Phase 15. **S1-017** remains **OPEN** (independent pentest not executed). **S2-002** / **PS-01–PS-16** remain **OPEN** on production (procedure only). Security regression: quick gate **872** + integration bundle **72** passed on local tree @ `15c114e` + dirty P14 test. Authoritative gate list: `PHASE_15_FINAL_REMAINING_GATES.md`.

---

## Phase 16 register note (2026-12-20)

Internal security re-run: **72** integration + quick **872** pass. **S1-017** and **S2-002** reclassified as **deferred execution** (Phase 16 owner policy) — not software incomplete. Pentest scope unchanged. See `PHASE_16_DEFERRED_EXECUTION_REGISTER.md` EXEC-12/13.