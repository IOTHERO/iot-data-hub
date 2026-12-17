# Phase 8.1 — Status

Last updated: 2026-12-17

## Completed

- [x] Repository audit: `frontend/`, `app/`, `mobile/`, `android/` roles documented
- [x] Shared platform architecture documented (central hub-api)
- [x] API contract inventory for `app/` ↔ `mobile/` (+ engineer `frontend/` notes)
- [x] Auth/RBAC alignment review
- [x] Realtime mechanism comparison (WebSocket vs SSE)
- [x] Cross-platform test plan + static test execution
- [x] **Compatibility fix**: `app/js/hero.js` + routes + Me link (parity with `mobile/lib/hero/`)
- [x] **Test**: `tests/frontend/test_hero_client_parity.py`

## Not done (by design for 8.1)

- [ ] Full engineer `frontend/` unified alarms UI
- [ ] Web hero telemetry history charts
- [ ] SSE push for unified alarms / events
- [ ] Manual e2e Web + Mobile checklist
- [ ] Flutter CI run on audit machine

## Next recommended implementation order

1. Manual e2e checklist on `hub-sim` (document results in `PHASE_8_1_CROSS_PLATFORM_TESTS.md`).
2. Add Phase 7 telemetry chart to **both** hero web and mobile using `telemetry/history`.
3. Optional SSE extensions for alarm/event invalidation.
4. Push token API + client registration (Phase 8 notifications gap).