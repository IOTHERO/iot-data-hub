# Phase 8 — Status (living)

Last updated: 2026-12-17 (Phase 8.22 complete)

## Phase 8.22 (Command + SSE closure — **CONDITIONAL**)

- [x] Mocked command lifecycle: `test_ingest_api` **8**, `test_data_control` in batch **85** pytest
- [x] Live control gate: `rejected_disabled` on 8010 (**PASS**)
- [x] Live hero smoke: `phase822_hero_api_smoke.py` + `phase83` **8/8**
- [x] SSE: stream **200**; browser `samples` on device route @ `11:03:04Z`
- [x] Hero UI regression (embedded): dashboard, home, device, alarms, events, commands, charts **PASS**
- [ ] Live applied commands — **BLOCKED** (`HUB_CONTROL_ENABLED=false`)
- [ ] FCM / physical device / offline APK — **NOT TESTED**
- [x] `PHASE_8_22_FINAL_REPORT.md` (local)

## Phase 8.21

Hero alarms `draw()` fix — embedded **PASS**.

## Phase 8.19–8.20

Fixture `E2E819-0001`; SSE telemetry UI evidenced.

## Phase 8 acceptance (software)

**CONDITIONAL** — recommend closing Phase 8 software on `.phase85` with documented blockers; **not** full production PASS.

## Remote

`origin/platform` @ **`f9284b3`**; Phases 8.13–8.22 local (+ `app/js` fixes).

## Next authorization for full PASS

1. Hub restart with `HUB_CONTROL_ENABLED=true` + isolated command SAT  
2. FCM + mobile device SAT  
3. Chrome formal sign-off (optional if embedded accepted)