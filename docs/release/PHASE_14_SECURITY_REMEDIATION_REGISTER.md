# Phase 14 — Security Remediation Register

**Date:** 2026-12-20  
**Supersedes:** additive to `IOT_HERO_SECURITY_FINDINGS_REGISTER.md`

| ID | Sev | Title | Status | Evidence |
|----|-----|-------|--------|----------|
| P14-001 | — | Reconcile S2-001 CI | **CLOSED** | Phase 12 runs 50506152788, 50508832699 |
| P14-002 | Info | Threat model documented | **DONE** | `PHASE_14_COMPREHENSIVE_SECURITY_REPORT.md` §2 |
| P14-003 | — | Security regression bundle | **DONE** | 71 pytest + quick gate 872 |
| P14-018 | Low | S1-018 login IP scope test | **DONE** | `test_login_ip_failure_buckets_are_per_auth_service_instance` |
| P14-017 | Info | S1-017 pentest package | **READY** | `PHASE_14_PENTEST_READINESS_REPORT.md` |
| P14-008 | Medium | S1-008 staging discipline | **OPEN** | Operator; no `--dev` in prod |
| P14-010 | Medium | S1-010 OTA HIL | **BLOCKED** | Hardware |
| P14-PROD | — | S2-002 live prod SAT | **BLOCKED** | `PHASE_14_PRODUCTION_SECURITY_ACCEPTANCE.md` |

No new **Critical** or **High** software vulnerabilities opened in Phase 14.