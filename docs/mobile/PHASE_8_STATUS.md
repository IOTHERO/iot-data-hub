# Phase 8 — Status (living)

Last updated: 2026-12-17 (Phase 8.8 acceptance)

## Phase 8.8 (acceptance — **done**, validation only)

- [x] Release integrity on `platform` @ `71c10ad`
- [x] Windows loadtest investigation (GHA **FAIL** / local mini loadtest **PASS**)
- [x] Push review + `test_push_tokens` / hero API tests (local **PASS**); FCM live **NOT TESTED**
- [x] Manual Web/Flutter SAT checklist in `PHASE_8_8_ACCEPTANCE_REPORT.md` (not executed)
- [ ] Commit/push acceptance docs — **pending explicit authorization**
- **Overall readiness:** **CONDITIONAL** (see Phase 8.8 report)

## Phase 8.7 (controlled release — **done**)

- [x] Release A: `a86d67f` — customer platform web + Flutter
- [x] Release B: `0a524bf` — push notifications (on top of A)
- [x] Push to `origin/platform`; integration HEAD **`9567c61`**
- [x] CI fixes: `239249b` … `9567c61`
- [x] GitHub Actions: pytest **PASS**, mobile **PASS** on `9567c61` (loadtest job **FAIL** — pgserver env)
- [x] Docs: `PHASE_8_7_RELEASE_A/B.md`, `PHASE_8_7_CI_RESULTS.md`, `PHASE_8_7_FINAL_REPORT.md`

**Still local only:** Category C firmware/hardware (~83 paths), `.phase85/`.

## Phase 8.6

Release manifest, split, dependency audit, CI plan — complete.

## Earlier phases

8.5 validation, 8.4 push, 8.0–8.3 hero clients — see respective reports under `docs/mobile/`.