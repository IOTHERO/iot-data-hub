# Phase 15 — Disaster Recovery Acceptance Report

**Date:** 2026-12-20  
**Baseline:** `platform` @ `15c114e`; release code `22ca775`  
**DR verdict:** **NOT ACCEPTED** — procedures and code paths documented; **no full restore drill** executed in Phase 15.

---

## 1. Scope

Covers PostgreSQL application data, hub configuration recovery, secrets rotation policy, firmware artifact recovery, MQTT broker persistence (operational), and post-restore validation — per mission §9 and `IOT_HERO_PRODUCTION_DEPLOYMENT_RUNBOOK.md` § DR.

**Not performed:** Restore over active production; deletion of existing backups; live prod backup inspection without authorization.

---

## 2. Implemented capabilities (code evidence)

| Capability | Implementation | Automated test |
|------------|----------------|----------------|
| Scheduled `pg_dump` | `hub/maintenance.py` — daily `backup_time`, `backup_keep` | Maintenance unit tests |
| AES-256-GCM encryption | `.dump.enc` when `HUB_DATA_KEY` set | `backend/crypto.py`; storage tests |
| Restore CLI | `hub-admin restore-backup` | Documented `docs/backend.md` §24 |
| Archive integrity test | `pg_restore --list` on new backups | `restore_test: archive` |
| Full restore test | Temp DB, schema version, table counts, audit chains | `restore_test: full` every N days |
| Failure alarm | `system:restore` via `health_watch` | **CODE COMPLETE** |
| Hub spool volume | Store-and-forward persistence | `test_spool.py` |
| Staging scratch restore | Phase 9.5–9.6 historical | **Historical** — not re-run P15 |

---

## 3. Operational parameters (design defaults)

| Parameter | Default / config | Owner |
|-----------|------------------|-------|
| Backup frequency | Daily @ `backup_time` (default 02:30 plant TZ) | Ops |
| Retention | `backup_keep` default **14** files | Ops |
| Raw sample retention | `retention_raw_days` default 365 | Ops |
| Hourly rollup retention | `retention_hourly_days` default 3650 | Ops |
| Encryption key | `HUB_DATA_KEY` (distinct from JWT) | Security |
| RPO (design) | ≤ **24 h** if daily backup + no extra WAL ship | **DOCUMENTED** — prod not measured |
| RTO (design) | Depends on dump size + restore procedure; **not measured** | Ops runbook estimate required |

---

## 4. Recovery procedures (documented)

### 4.1 Database

1. Stop `hub-api` / hub service.  
2. Restore latest `.dump` or `.dump.enc` to clean Postgres (`hub-admin restore-backup` decrypts).  
3. Point `HUB_DATABASE_URL`; verify migration version matches image tag.  
4. Start hub; run post-restore validation (§6).

### 4.2 Application configuration

- `config/` directory from backup or git tag matching release SHA.  
- Secrets from vault — **not** from backup plaintext.

### 4.3 Secrets rotation after incident

- Rotate `HUB_JWT_SECRET` (forces re-login).  
- Rotate `HUB_DATA_KEY` only with re-encryption plan for TOTP secrets and backups.  
- Rotate broker hook token + device credentials per compromise scope.

### 4.4 Firmware artifacts

- Maker firmware metadata in DB + signed blobs per manufacturing workflow.  
- Recovery = re-publish from maker panel or offline artifact store — **not** same as DB dump.

### 4.5 MQTT (EMQX)

- Persistence volumes included in infrastructure backup strategy (runbook).  
- P15 did not verify EMQX volume backup on any host.

---

## 5. Phase 15 drill status

| Drill step | Authorized? | Result |
|------------|-------------|--------|
| Identify disposable Postgres instance | **NO** | **BLOCKED** |
| Restore latest encrypted dump to scratch | **NO** | **BLOCKED** |
| Start hub against scratch DB | **NO** | **BLOCKED** |
| Post-restore validation checklist | **NO** | **BLOCKED** |

**Gate ID:** **DR-01** in `PHASE_15_FINAL_REMAINING_GATES.md`.

---

## 6. Post-restore validation checklist (for operator)

When DR-01 is authorized on **scratch only**:

- [ ] `SELECT` schema migration version = expected for release SHA  
- [ ] Device registry row counts vs pre-incident export  
- [ ] Tenant ownership spot-check (platform devices)  
- [ ] Latest telemetry timestamps reasonable  
- [ ] Open alarms / events consistency sample  
- [ ] Push tokens present (no send required)  
- [ ] `/api/health` green  
- [ ] Login + RBAC spot-check (test accounts)  
- [ ] Command queue / inflight state (if applicable)  
- [ ] Audit hash chain verification (full restore test logic)

---

## 7. Access restrictions and integrity

| Control | Status |
|---------|--------|
| Backup directory permissions | **OPEN** — OS-level on deploy target |
| Encryption at rest | **CODE COMPLETE** when `HUB_DATA_KEY` set |
| Off-site copy | **OPEN** — operator policy |
| Integrity verification | **CODE COMPLETE** archive/full restore_test modes |

---

## 8. Ownership

| Role | Responsibility |
|------|------------------|
| Plant / Ops | Backup schedule, off-site copy, DR-01 execution |
| DBA | Postgres restore, role permissions PS-10 |
| Security | Key custody, incident rotation |
| Engineering | Release-matched config, migration compatibility |

---

## 9. Conclusion

Disaster recovery is **engineered and documented** with automated backup health checks in code. **Acceptance** requires **DR-01** on an isolated instance and recording RPO/RTO on the actual production footprint. Until then, classify DR as **OPEN/BLOCKED**, not PASS.