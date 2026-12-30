# Phase 14 — Comprehensive Security Report

**Date:** 2026-12-20  
**Baseline:** `platform` @ `15c114e` (HEAD); release code `22ca775`  
**Verdict:** **NOT SECURE / NOT PRODUCTION-READY** — internal controls strong; **external pentest**, **prod SAT**, **HIL**, and **live FCM** remain unproven.

---

## 1. Executive summary

Phase 14 reconciled S1/S2 findings, mapped attack surfaces, re-ran security suites, extended **S1-018** regression tests, and produced production/pentest deliverables. **No new Critical/High code defects** were found in tree review. **Open:** S1-008 (staging/dev config), S1-017 (third-party pentest), S1-010/014 (hardware/device), S2-002 (prod checklist execution), **S1-018** operational topology (per-node limits).

---

## 2. Threat model (risk-based)

| Trust boundary | Assets | Primary threats | Controls (evidence) |
|----------------|--------|-----------------|---------------------|
| Field device ↔ MQTT broker | Device creds, topics | Spoofing, topic injection, cross-device cmd | TLS + per-device auth; `acl_allows` + broker hook (`HUB_BROKER_HOOK_TOKEN`) — `test_hero_mqtt_acl`, `test_platform_pentest` |
| Broker ↔ hub-api | Hook token | Forged ingest/ACL | Shared secret; ingest validates |
| Hub API ↔ clients | JWT, RBAC, tenant data | Session hijack, IDOR, API abuse | RBAC default deny; `test_pentest`, `test_security_phase1`; rate limit **per node** |
| Hub ↔ PostgreSQL | All tenant data | SQLi, privilege escalation | Parameterized store; migrations; `test_security_ops` |
| Push path | FCM tokens, routes | Wrong recipient, malicious route | Per-user tokens; `routeFromPayload` whitelist — Flutter tests |
| Firmware OTA | Images, keys | Downgrade, bad image | Hash + optional Ed25519 — **HIL not run** |
| Backups | DB dumps | Disclosure | AES-GCM `HUB_DATA_KEY` — code; prod restore **not run** |
| Admin / maker | Elevated APIs | Privilege escalation | Separate routes; maker tests |
| Staging `.phase85` | Local DB | Mis-tagged as prod | **S1-008** operator discipline |

**Out of scope for internal phase:** Internet-scale DDoS (mitigate at edge), physical tamper of devices.

---

## 3. Historical finding reconciliation

| ID | Phase 14 status | Notes |
|----|-----------------|-------|
| S1-001–007 | Unchanged (fixed/mitigated) | Re-run pentest suite **PASS** |
| S1-008 | **OPEN** | `--dev` / ephemeral secrets — staging only |
| S1-009 | MITIGATED | Control default deny |
| S1-010–011 | BLOCKED / OPEN | OTA HIL; flash headroom |
| S1-012–013 | MITIGATED | No MQTT `getValues` on device |
| S1-014 | BLOCKED | G1–G4 |
| S1-015–016 | ACCEPTED / env | Quick vs full CI |
| S1-017 | **OPEN** | Pentest not executed |
| S1-018 | **DOCUMENTED** + test ↑ | Login IP + API limiter per process |
| S1-019 | MITIGATED | |
| S2-001 | **DONE** | Ubuntu CI @ `94ae943` / `22ca775` (Phase 12) |
| S2-002 | **BLOCKED** | Prod SAT |

---

## 4. Domain summaries

### 4.1 Backend / API
JWT ≥32 chars required in prod; refresh rotation; login IP + account lockout; object-level RBAC on platform devices; OpenAPI gated by `HUB_API_DOCS` and not default in prod mode; CORS/origin guards; audit via `hub.audit`.

### 4.2 MQTT / protocol
TiTi + Hero paths; no cross-device publish in `acl_allows`; command idempotency in ingest; Hero `getValues` HTTP-only by design.

### 4.3 Firmware / OTA
Cleartext HTTP only to private hosts (`hub/netsec.py`); OTA hash/sig in firmware; rollback **not demonstrated** on hardware.

### 4.4 Mobile / web
Secure token storage; push route whitelist; CSP on engineering/customer static (no inline script). Maker/ops use same API auth model.

### 4.5 Database / backups
Application uses single DB role via connection string; RLS patterns in platform storage tests; backup encryption when `HUB_DATA_KEY` set.

### 4.6 Supply chain
`requirements.lock` + `pip-audit` in CI; `mobile.yml` pinned Flutter; bandit clean on quick gate **2026-12-20**.

---

## 5. Phase 14 test evidence

| Suite | Exit | Result | Type |
|-------|------|--------|------|
| `scripts/check.py --quick --offline` | 0 | **872** passed, 2 skipped | unit (+1 new test) |
| Security bundle (pentest, phase1, phase51, platform_pentest, ACL, RPC, rate, security_ops) | 0 | **71** passed | integration |
| `flutter test` push + fcm_message | 0 | **10** passed | unit |
| External pentest | — | **NOT RUN** | — |

---

## 6. Remediation performed (P14)

| Item | Change |
|------|--------|
| P14-018 | Extended `test_rate_limit_node_scope.py` — login IP buckets per `AuthService` instance |

---

## 7. Conclusion

Codebase is **pentest-ready** and **production-config-documented**, not **production-secure** until operator checklist, independent test, and hardware evidence close remaining gates.