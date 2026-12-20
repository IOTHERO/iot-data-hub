# IOT HERO — Comprehensive Security Assessment (Package S1)

**Assessment date:** 2026-12-19  
**Scope:** Full product architecture per mission list (firmware → CI/CD).  
**Final security verdict:** **NOT PRODUCTION-SECURE** — automated controls are strong for a plant hub product, but **independent penetration test**, **production hardening checklist**, **hardware OTA/secure-boot evidence**, and **live FCM SAT** are incomplete. **Do not declare IOT HERO secure or complete.**

---

## 1. Scope and methodology

| Source | Use |
|--------|-----|
| `docs/security-assessment.md` | Phase 6 baseline, bandit, pentest table |
| `docs/release/IOT_HERO_PROTOCOL_CONFORMANCE_MATRIX.md` | Protocol trust boundaries |
| `docs/release/FIRMWARE_*` | OTA, cmd queue, build headroom |
| `docs/mobile/PHASE_8_*_SECURITY*` | Mobile auth/storage |
| Code | `backend/auth.py`, `rbac.py`, `control.py`, `guards.py`, `ingest.py`, `mqtt_ingest.py`, `logging_setup.py`, `frontend/js/ui.js`, `firmware/esp32-hub/broker.cpp` |

**Methods:** Static review, existing automated suites, S1-focused runs (no destructive testing, no secret extraction, no hub restart, no production config changes).

**Out of scope:** Plant network design, EMQX hardening, PostgreSQL OS hardening, physical tamper, RF side channels, third-party CDN availability.

---

## 2. Architecture and trust boundaries

```text
[Field devices / ESP32 hub] --MQTT/TCP/HTTP--> [Broker hooks / ingest] --> [Hub runtime + DB]
                                                      ^
[Browsers / Flutter] ----HTTPS JWT---------------> [hub-api FastAPI]
                                                      |
                                              [RBAC + RLS + Control layer]
```

| Boundary | Mechanism | Evidence |
|----------|-----------|----------|
| Human → API | JWT access + session row; refresh rotation; MFA optional/required | `test_security_phase1`, `test_pentest` |
| Device → ingest | Bearer device secret; lockout per IP; broker hook token for ACL | `test_platform_pentest`, `test_ingest_api` |
| API → field write | **Only** `ControlService` + `WriteGrant` | `CLAUDE.md` rule; `test_data_control` |
| Tenant → data | RBAC scopes + Postgres RLS (`hub_tenant`) | `test_platform_store.test_row_level_security_in_sql` |
| UI → DOM | `ui.h()` text nodes; CSP on dashboard | `backend/app.py`, frontend rules |
| Logs | `logging_setup.redact` | Code inspection |
| Push → phone | FCM via server; tokens sealed with `HUB_DATA_KEY` | `test_push_tokens`, `test_push_router` |

---

## 3. Confirmed findings (summary)

| Sev | Count | Notes |
|-----|-------|-------|
| Critical | **0** new in S1 | — |
| High | **0** open code defects | Historical high items fixed (load, sockets) per phase 6 doc |
| Medium | **1** fixed (S1-001); **2** config/open (dev staging, OTA HIL) |
| Low | MQTT ACL tests extended; Hero `getValues` MQTT untested |

Detail: **`IOT_HERO_SECURITY_FINDINGS_REGISTER.md`**.

---

## 4. Potential findings (require validation)

| Item | Why potential | Validation needed |
|------|---------------|-------------------|
| OTA URL SSRF on hub | Firmware downloads user-supplied URL with TLS + hash | Firmware URL allowlist review on hardware |
| Secure Boot / flash encryption | Not activated in repo SAT | Operator eFuse policy (explicitly out of S1) |
| SSE reconnect auth | Browser SAT partial (C2b) | Repeat browser SAT with token refresh |
| Engineering UI on shared PC | Session in browser storage | Plant procedure + idle timeout (tested in API) |

---

## 5. Fixes implemented in S1

| ID | Change | Tests |
|----|--------|-------|
| **S1-001** | `mobile/lib/core/push.dart` — deep-link whitelist + reject `//` | Flutter `push_registration_test.dart` **7/7** |
| **S1-002** | `tests/hub/test_hero_mqtt_acl.py` — TiTi cross-device ACL regression | **3/3** pytest |

No production configuration changed.

---

## 6. Regression evidence

| Command | Exit | Result |
|---------|------|--------|
| `.venv\Scripts\python.exe scripts\check.py --quick --offline` | **0** | ruff, bandit, lock, config, **868 passed** (integration excluded) |
| `.venv\Scripts\python.exe -m pytest tests\api\test_pentest.py tests\api\test_security_phase1.py tests\storage\test_security_ops.py -q` | **0** | **51 passed** |
| `.venv\Scripts\python.exe -m pytest tests\hub\test_hero_mqtt_acl.py -q` | **0** | **3 passed** |
| `flutter test test/push_registration_test.dart` (from `mobile/`) | **0** | **7 passed** |

**Not run in S1:** `tests/api/test_platform_pentest.py` (integration; same class as pentest — expected PASS on Linux CI with Postgres). **Physical** hardware, **live FCM**, **external pentest**.

---

## 7. Domain checklist (evidence-based)

### Identity and access
- Passwords: Argon2 (`backend/security.py`); history and expiry — **TESTED**
- Sessions: idle timeout, logout invalidates JWT — **TESTED**
- RBAC default deny; maker/platform routes — **TESTED** (`test_platform_pentest`)
- Default credentials: none in repo; device secrets from provisioning — **CODE**

### API / Web
- Input validation: Pydantic + body limits — **TESTED**
- SQL: parameterized; B608 nosec with constant columns — **bandit clean**
- XSS: CSP + no `innerHTML` in UI — **CODE** + frontend tests
- CSRF: Bearer tokens (not cookie session for API) — design
- Rate limit / allowlist / WS origin — **TESTED** `test_security_phase1`
- Path traversal — **TESTED** `test_pentest`

### MQTT / protocols
- Device ID bound to credential; ACL hook — **TESTED**
- Command idempotency / tenant ack — **TESTED** phase 6 + A1
- Hero legacy topics additive — **CONFORMANCE MATRIX**

### Firmware / OTA
- SHA-256 mandatory; Ed25519 if key pinned — **CODE** `broker.cpp`
- Cmd queue integrity post-A1 — **SIM TESTED**
- Rollback / secure boot — **BLOCKED** hardware

### Mobile / push
- Refresh in secure storage — **TESTED**
- Token owner binding on account switch — **TESTED**
- Deep links — **FIXED + TESTED** S1-001
- FCM live — **BLOCKED**

### Secrets / infra
- No secrets in git; `.env.example` only — **inspection**
- Backup encryption — **TESTED** `test_security_ops`
- TLS verify: no `verify=False` in Python tree — **grep clean**
- CI: bandit + pip-audit — **PASS**

---

## 8. Remaining risks (Medium / Low)

- Staging/dev hubs must not be exposed as production (**S1-008**).
- Flash headroom and OTA HIL (**S1-010**, **S1-011**).
- In-memory rate limits under multi-node HA (**S1-018**).
- Full integration suite only on CI / manual Postgres (**S1-015**).
- Independent pentest before go-live (**S1-017**).

---

## 9. Hardware- and production-dependent tests

| Test | Blocker |
|------|---------|
| OTA signature failure on device | Flash + authorized OTA |
| Bootloader rollback | Hardware + bad image |
| Secure Boot / flash encryption | eFuse policy (forbidden in S1) |
| FCM end-to-end | `google-services.json`, G3, handset |
| Production TLS + WAF + broker ACL | Deploy authorization |
| Windows MC UDP driver | Linux CI leg |

---

## 10. Production security prerequisites

1. `HUB_DATA_KEY`, `HUB_JWT_SECRET`, `HUB_BROKER_HOOK_TOKEN` — unique per environment.  
2. `--dev` **off**; `HUB_API_DOCS=false`; `HUB_SIGNUP_ENABLED` only if intended.  
3. `HUB_CONTROL_ENABLED` deliberate; control policies and MFA for privileged roles.  
4. `HUB_ALLOWED_NETWORKS` / reverse-proxy `forwarded-allow-ips` aligned.  
5. MQTT and plant brokers: TLS, ACL to hub hooks only.  
6. PostgreSQL: RLS roles, least privilege, encrypted backups (`hub-admin`).  
7. Android: release signing, `google-services.json` from owned Firebase project.  
8. Scheduled pip-audit / CI on tags; monitor `security_watch` / `health_watch`.

---

## 11. Recommended next package

**S2 / D1 (2026-12-19):** Production readiness report; CI green @ `94ae943`/`22ca775` (Phase 12).  
**Phase 14 (2026-12-20):** Threat model; security bundle **71** passed; quick gate **872**; prod checklist `PHASE_14_PRODUCTION_SECURITY_ACCEPTANCE.md`; pentest readiness package. **Still open:** S1-017 external pentest; S2-002 prod SAT; S1-008 staging discipline; FCM G1–G4; OTA HIL.

**Phase 15 (2026-12-20):** Security bundle **72** passed; quick gate **872** re-run; PS-01–PS-16 all **OPEN** on live target (not executed). Pentest engagement package unchanged — **S1-017 OPEN**. See `PHASE_15_PRODUCTION_READINESS_REPORT.md` §3.

---

## 12. Sign-off

| Role | Verdict |
|------|---------|
| Automated S1 assessment | **Conditional** — code-level controls verified; **not** production-secure |
| Product owner | Pending |