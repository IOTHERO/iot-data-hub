# IOT HERO — Final Remaining Work Register

**Date:** 2026-12-20  
**After:** Software completion + authorized git push (see CI closure report).

---

## Software-only (optional / process)

| ID | Work | Priority | Status |
|----|------|----------|--------|
| SW-02 | Re-run `hub-loadtest` after infra tuning | Medium | OPEN |
| SW-03 | Automate SSE offline browser check | Low | OPEN |
| SW-04 | Flutter 3.50 Material deprecation cleanup | Low | OPEN |
| SW-05 | Record fresh Arduino builds for 8DO/8DI | Low | OPEN |

**SW-01 (commit/push P13–16 + tests):** **DONE** — tip `06c4eb6`; CI [50594608631](https://github.com/IOTHERO/iot-data-hub/actions/runs/50594608631).

---

## Execution stage (deferred — not software defects)

All **EXEC-*** rows in `FINAL_DEFERRED_EXECUTION_REGISTER.md`.

**Recommended order after closure CI green:**

1. EXEC-08 → EXEC-09 → EXEC-07 → EXEC-10 (staging FCM)  
2. EXEC-01 → EXEC-03 (firmware bench)  
3. EXEC-12 → EXEC-13 → EXEC-14 → EXEC-15 (security, DR, prod)

---

## Production readiness

**NOT ACCEPTED** until EXEC-12, EXEC-13, EXEC-15 (minimum) and launch-policy EXEC rows are satisfied.

---

## Unrelated local work

If `git status` shows dirty paths **outside** the closure commit set, those files were **left untouched** — listed in `FINAL_REPOSITORY_AND_CI_CLOSURE_REPORT.md` § unrelated.