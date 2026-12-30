# Phase 8.6 — Proposed release split

**Branch:** `platform` (checked out)  
**HEAD (committed):** `ee3b37e`  
**Working tree:** ~158 paths changed/untracked (see manifest)  
**Git actions in 8.6:** none (audit only)

## Preferred packaging

### Release A — IOT HERO customer platform

Delivers the industrial suite for **Customer Web** (`app/`) and **Flutter Hero** (`mobile/lib/hero/`) against existing hub-api auth and platform APIs.

**Includes:**

- Hero UI (web + Flutter), i18n parity, client parity tests
- Backend: telemetry hub service, unified alarms API, platform SSE extensions, `platform_live` fan-out
- Migration **0025** (`telemetry_alarms_events`) and `hub/storage/telemetry_hub.py`
- Phase 7/8 API tests, frontend hero tests, `docs/mobile/PHASE_8_*` (except 8.4 push-specific where split cleanly)
- Supporting hub changes: `hub/telemetry_outcomes.py`, `legacy_threshold.py`, `hero_params.py`, retention in `settings.py` / `maintenance.py` / `history.py` **if** tied to telemetry (review diffs before stage)
- `docs/backend/PHASE_7*` — backend phase documentation (optional but recommended with A)

**Does not include:** TiTi/ESP32 firmware trees, unrelated simulator factory changes, migration 0026-only push tables (unless combined release).

### Release B — Push notifications

Additive mobile/web push **registration and delivery plumbing** (FCM-ready, no secrets in clients).

**Includes:**

- Migration **0026** + down script
- `backend/api/push.py`, `backend/push_delivery.py`, `hub/storage/push.py`
- Flutter `mobile/lib/core/push.dart`, `push_registration_test.dart`, `app_state.dart` / `add_device.dart` touches
- `tests/api/test_push_tokens.py`, db rollback list updates for `0026`
- `scripts/phase83_e2e_api.py` push steps
- `docs/mobile/PHASE_8_4_PUSH_*`, `PHASE_8_4_*` security/E2E where push-centric, `PHASE_8_5_PUSH_*`

**Requires on deploy:** `HUB_DATA_KEY` (≥32 chars) for token sealing; optional `HUB_FCM_SERVER_KEY` for real delivery.

### Excluded package — unrelated work

Ship **only** with explicit hardware/platform approval, not as part of IOT HERO customer release:

- `firmware/TiTiInput8/**`, `firmware/TiTiRelay8/**`, `firmware/esp32-hub/**`
- `docs/hardware/**`, `docs/fa/platform/**` (8DO/sat edits), `docs/firmware/**`
- `docs/platform/products/titi-*.json` large template deltas
- `simulators/factory_board.py`, `native_device.py`, `titi_relay8.py`, `esp_hub.py`, `platform_mqtt_loadtest.py`
- `hub/spool.py`, `hub/firmware_sign.py`, `hub/provision.py`, large `hub/models.py` / `modbus_tcp` if confirmed non-hero
- Platform hardware tests: `tests/platform/test_*`, `tests/drivers/test_titi_relay8_rtu.py`, `tests/hub/test_firmware_sign.py`, `tests/hub/test_provision.py`

### Local / never commit

- `.phase85/**` — disposable embedded DB and env from Phase 8.5 E2E (**exclude**)

## Can A and B ship independently?

| Question | Answer |
|----------|--------|
| **0025 required for A?** | **Yes** — telemetry thresholds, alarms, events, dedup tables power Hero telemetry/alarms/events. |
| **0026 required for B?** | **Yes** — push tables only in 0026. |
| **0026 depends on 0025?** | **No** SQL FK between them; ordering is still **0025 then 0026** on fresh DB. |
| **B without A on same binary?** | **Possible** but odd: push API works; Hero chart/alarm APIs missing if A not deployed. |
| **A without B?** | **Yes** — omit push router, `PushDelivery`, `store.push`, migration 0026; clients ignore push. Requires **curated** `app.py` / `services.py` / `postgres.py` hunks, not whole-file stage from current tree. |
| **Safer deploy?** | **Combined A+B** on one hub-api release (single migrate to 0026, one CI run) unless product mandates phased rollout. |

## Split risk

Current working tree wires **both** into `backend/app.py`, `backend/services.py`, and `hub/storage/postgres.py`. A naive `git add .` would **merge unrelated firmware (C)** and break the preferred split.

**Mitigation:** stage by path lists in `PHASE_8_6_CI_PLAN.md`; use two PRs from the same branch with interactive/path-specified commits, or one combined PR with two logical commits.

## Ambiguous bucket (category E)

Must be reviewed in diff before staging — see manifest “Approval required” section:

- `backend/hub_relay.py`, `backend/ingest.py`, `backend/mqtt_ingest.py`
- `backend/api/platform.py`
- `hub/netsec.py`, `hub/runtime.py`, `hub/spool.py`, `hub/models.py`, `hub/drivers/modbus_tcp.py`
- `tests/api/test_phase6_*.py`, `tests/hub/test_phase6_registry.py`, `tests/hub/test_netsec.py`, `tests/hub/test_spool.py`, `tests/hub/test_phase51_security.py`
- `tests/api/test_platform_pentest.py` (small delta)
- `.claude/skills/add-device/references/schema-cheatsheet.md`
- `requirements.lock` (+2 lines — confirm dependency intent)