# Phase 16 — Remaining Software Work

**Date:** 2026-12-20  
**Context:** After **IMPLEMENTATION READY** verdict; physical/ops items are in `PHASE_16_DEFERRED_EXECUTION_REGISTER.md`.

---

## Priority 1 — Traceability (software process)

| ID | Work | Owner | Acceptance |
|----|------|-------|------------|
| SW-01 | **G-TRACE:** commit P13–P16 docs + P14/P16 tests; push `platform` | Engineering + auth | Clean `git status`; green `ci` on new SHA |

Without SW-01, remote CI evidence does not cover latest documentation or test stabilization.

---

## Priority 2 — Optional software hardening (non-blocking)

| ID | Work | Rationale | Acceptance |
|----|------|-----------|------------|
| SW-02 | Re-run `hub-loadtest` post home optimization | LOAD-01 capacity sign-off | Report artifact |
| SW-03 | Formalize SSE offline browser test in CI | Reduce manual C2 dependency | Playwright/stable harness if adopted |
| SW-04 | Flutter 3.50 Material deprecation cleanup | 59 analyze **info** on local SDK | `flutter analyze` clean on 3.50 or pin CI SDK note |
| SW-05 | Rebuild relay8/input8 PIO and record SHA | Parity with hub bin refresh P16 | Update `FIRMWARE_FINAL_STATUS.md` |

None of SW-02–SW-05 block **implementation readiness**.

---

## Priority 3 — Known environmental limitations (not OPEN code defects)

| ID | Item | Handling |
|----|------|----------|
| ENV-01 | MC UDP `WinError 10013` on some Windows hosts | Ubuntu CI authoritative |
| ENV-02 | S1-018 per-node rate limits under HA | Documented; Redis optional future |
| ENV-03 | Staging S1-008 dev secrets | Operator — never copy to prod |

---

## Explicitly not remaining software work

The following are **EXEC** stage only (see deferred register): pentest, FCM live send, HIL, OTA demo, prod deploy, DR drill, PS SAT, physical GSM/LAN.

---

## Recommended next step

1. **SW-01** (authorized git)  
2. Schedule **EXEC** sessions in owner priority (typical: EXEC-08→10 FCM staging, EXEC-01→03 firmware bench, EXEC-12–15 security/ops)

---

## Change log

| Date | Change |
|------|--------|
| 2026-12-20 | Initial P16 list; P16-TEST-01/02 closed |