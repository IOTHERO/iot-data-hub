# IOT HERO — Final Deferred Execution Register

**Status:** **Active** — physical and operational acceptance explicitly deferred by product owner.  
**Software closure does not close these items.**

**Authoritative procedure detail:** `PHASE_16_DEFERRED_EXECUTION_REGISTER.md` (EXEC-01–EXEC-18). This document is the **final** register name for ongoing tracking; keep both files in sync; EXEC IDs are stable.

---

## Register summary

| Category | EXEC IDs | Risk if skipped |
|----------|----------|-----------------|
| Firmware HIL / OTA | EXEC-01–06 | Fleet cmd/OTA behavior unproven on hardware |
| Android / FCM | EXEC-07–11 | No proof of push delivery or release signing |
| Security / ops | EXEC-12–15 | No independent pentest or prod control SAT |
| Optional / product | EXEC-16–18 | Capacity, iOS, manufacturing eFuse |

---

## Prerequisites pattern

Each row requires **explicit operator authorization**, documented evidence, and must not use production targets for destructive tests without approval.

| Gate | Exec | Authorization |
|------|------|----------------|
| G1–G4 FCM | EXEC-07–10 | Device + staging secrets + optional notification send |
| HIL OTA rollback | EXEC-03 | Bench flash only |
| Pentest S1-017 | EXEC-12 | Vendor contract + RoE |
| PS-01–PS-16 | EXEC-13 | Production or staging-as-prod SAT |
| DR drill | EXEC-14 | Scratch database only |
| Production deploy | EXEC-15 | Runbook + rollback window |

---

## Acceptance criteria (execution stage)

Product **final acceptance** (Phase 15 criteria) remains **open** until EXEC rows required for your launch policy are closed with objective evidence. Software **implementation** at closure is **READY**; execution stage is separate.

---

## Change policy

New deferred items require an EXEC ID, owner, and link in `FINAL_REMAINING_WORK_REGISTER.md`. Do not mark EXEC rows complete without attached evidence paths (report, log, or CI artifact).