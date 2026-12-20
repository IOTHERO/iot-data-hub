# Phase 15 — Production Readiness Report

**Date:** 2026-12-20  
**Baseline:** `platform` @ `15c114e`; release code `22ca775`  
**Readiness verdict:** **NOT PRODUCTION-READY** — software and documentation ready for operator SAT; live environment evidence missing.

---

## 1. Environment separation

| Check | Expected | Evidence | Status |
|-------|----------|----------|--------|
| Staging `.phase85` | Non-production; no prod secrets | Tracker S1-008 | **CODE COMPLETE** — discipline **OPEN** |
| `deploy/docker-compose.yml` | Isolated stack | File in tree | **CODE COMPLETE** |
| Windows bundle | Separate install path | `scripts/windows/` | **CODE COMPLETE** |
| Prod target exists | Named env + `.env` | — | **BLOCKED** operator |

---

## 2. Deployment configuration

| Item | Source | Status |
|------|--------|--------|
| Runbook | `IOT_HERO_PRODUCTION_DEPLOYMENT_RUNBOOK.md` | **DONE** (updated P15) |
| Secret placeholders | `.env.example` | **DONE** |
| Config validation | `hub.validate_config` in `check.py` | **TESTED** quick gate |
| Migrations forward-only | `db/migrations/` | **DONE** |
| Rollback policy | Restore pre-upgrade dump + previous image | **DOCUMENTED** — not exercised |

---

## 3. PS-01–PS-16 production security acceptance

Executed on **live production:** **NO** (authorization boundary).  
Each row: **OPEN** until operator records evidence on target.

| ID | Requirement | P15 classification | Evidence source (when executed) |
|----|-------------|----------------------|--------------------------------|
| PS-01 | No dev mode | **OPEN** | Process args / systemd env (redacted) |
| PS-02 | `HUB_DATA_KEY` | **OPEN** | Vault reference + decrypt smoke |
| PS-03 | TLS | **OPEN** | `curl -v` + chain scan |
| PS-04 | API docs disabled | **OPEN** | `/docs` 404 or auth |
| PS-05 | Broker hook token | **OPEN** | EMQX hook export |
| PS-06 | MQTT TLS 8883 | **OPEN** | Listener + device profile |
| PS-07 | CORS / WS origins | **OPEN** | `guards` config review |
| PS-08 | Network allowlist | **OPEN** | `HUB_ALLOWED_NETWORKS` |
| PS-09 | Control policy | **OPEN** | `HUB_CONTROL_ENABLED` + `control.yaml` |
| PS-10 | DB least privilege | **OPEN** | `\du` export |
| PS-11 | Encrypted backups | **OPEN** | Scratch restore per DR-01 |
| PS-12 | Rate limits / HA | **OPEN** | Arch sign-off (S1-018 per-node) |
| PS-13 | FCM prod project | **OPEN** | Firebase project id |
| PS-14 | Android release signing | **OPEN** | Play fingerprint ≠ debug CI |
| PS-15 | Monitoring | **OPEN** | External health + alert receipt |
| PS-16 | Pentest closure | **OPEN** | S1-017 report + retest |

**Internal code support (not SAT):** JWT length checks, `HUB_API_DOCS` gating, backup encryption in `hub/maintenance.py`, `health_watch` / `security_watch`, rate limiting tests (**S1-018** documented per-node).

---

## 4. Dependency and runtime versions

| Component | Pin evidence | Status |
|-----------|--------------|--------|
| Python deps | `requirements.lock` + `check.py` lock step | **VERIFIED PASS** P15 |
| Flutter CI | `mobile.yml` @ 3.47.9 | **VERIFIED PASS** @ `22ca775` |
| Flutter local | 3.50.0 (dev) | Informational only |
| Firmware toolchain | PlatformIO env `hub` | **VERIFIED PASS** P13 build |

---

## 5. Network exposure (design)

| Surface | Control | Test level |
|---------|---------|------------|
| HTTPS API | Caddy / `HUB_TLS_*` | **OPEN** prod |
| MQTT | Auth + ACL hook | **TESTED** unit; **OPEN** broker SAT |
| Engineering UI | Same origin + JWT | **TESTED** pytest |
| Modbus/OPC server outputs | Config-gated | **CODE COMPLETE** |

---

## 6. Monitoring and logging

| Capability | Implementation | Prod SAT |
|------------|----------------|----------|
| `/api/health` | FastAPI route | **OPEN** PS-15 |
| `health_watch` | 30 s self-check | **CODE COMPLETE** |
| `security_watch` | Cert + audit chain | **CODE COMPLETE** |
| Audit log | `hub.audit` | **TESTED** phase1 security |
| Syslog / SIEM | `logging_setup.py` | **OPEN** operator config |

---

## 7. Pre-deployment checklist (target-specific)

Use runbook § pre-flight. P15 additions:

- [ ] Confirm **G-TRACE** — release SHA on remote with green CI  
- [ ] Confirm **G-build** — release-signed mobile artifact policy  
- [ ] Confirm **S1-017** — no open Critical/High from pentest  
- [ ] Confirm **DR-01** — quarterly restore test recorded  
- [ ] Confirm **HIL-03** — OTA rollback demonstrated on bench  
- [ ] Backup existing prod DB before upgrade (runbook)  
- [ ] Post-deploy: health, sample telemetry, alarm, auth, push settings (no send unless authorized)

---

## 8. Production readiness conclusion

| Layer | Ready? |
|-------|--------|
| Application code (feature + safety defaults) | **YES** for release baseline `22ca775` + dirty P14 test |
| Automated regression (quick + security) | **YES** P15 local |
| Remote CI on tracked SHA | **YES** @ `15c114e` |
| Operational configuration SAT | **NO** |
| Security SAT + pentest | **NO** |
| Mobile release + FCM | **NO** |
| Firmware fleet assurance | **NO** |
| DR demonstrated | **NO** |

**Recommended final action:** Execute gates in `PHASE_15_FINAL_REMAINING_GATES.md` before declaring production-ready.