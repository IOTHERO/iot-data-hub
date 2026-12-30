# Phase 8.6 — File-level release manifest

**Generated:** 2026-12-17 | **HEAD:** `ee3b37e` | **Branch:** `platform`  
**Legend — Category:** A = IOT HERO Phase 8 | B = Push 8.4/8.5 | C = Unrelated firmware/hardware | D = Shared / multi-release | E = Approval required | X = Do not commit

**State:** M = modified | U = untracked (added)

**Risk:** L = low | M = medium | H = high (wrong package breaks deploy/CI)

---

## Excluded local artifacts

| Path | Cat | State | Release | Reason | Risk |
|------|-----|-------|---------|--------|------|
| `.phase85/` | X | U | — | Disposable E2E DB/env | L |

---

## Customer Web — Release A

| Path | Cat | State | Release | Reason | Deps | Risk |
|------|-----|-------|---------|--------|------|------|
| `app/js/hero.js` | A | U | A | Hero shell routes, SSE handlers | `main.js`, APIs | L |
| `app/js/hero_telemetry.js` | A | U | A | Charts, custom range | telemetry history API | L |
| `app/js/main.js` | A | M | A | Hero route wiring | `hero.js` | L |
| `app/js/views.js` | A | M | A | Me → Hero link | i18n | L |
| `app/css/app.css` | A | M | A | Hero UI styles | — | L |
| `app/i18n/en.json` | A | M | A | `hero.*` strings | mobile assets cmp | L |
| `app/i18n/fa.json` | A | M | A | RTL hero strings | mobile assets cmp | L |

---

## Flutter — Release A (+ push client in B)

| Path | Cat | State | Release | Reason | Deps | Risk |
|------|-----|-------|---------|--------|------|------|
| `mobile/lib/hero/**` (12 files) | A | U | A | IOT HERO suite | `core/api.dart` | L |
| `mobile/lib/main.dart` | A | M | A | App title / branding | — | L |
| `mobile/lib/screens/me.dart` | A | M | A | Entry to Hero | `hero/hub_screen.dart` | L |
| `mobile/lib/core/api.dart` | A | M | A | Unified alarms cache path | backend APIs | M |
| `mobile/assets/i18n/en.json` | A | M | A | Parity with `app/i18n` | CI cmp | L |
| `mobile/assets/i18n/fa.json` | A | M | A | Parity | CI cmp | L |
| `mobile/test/hero_*.dart` (4 files) | A | U | A | Hero unit tests | — | L |
| `mobile/lib/screens/add_device.dart` | B | M | B | `context.mounted` CI fix | — | L |
| `mobile/lib/core/push.dart` | B | U | B | Push registration client | hub-api push API | L |
| `mobile/lib/core/app_state.dart` | D | M | A+B | HeroLiveBus + Push sync | review hunks | M |
| `mobile/test/push_registration_test.dart` | B | U | B | Deep-link parse test | — | L |

---

## Backend — Release A

| Path | Cat | State | Release | Reason | Deps | Risk |
|------|-----|-------|---------|--------|------|------|
| `backend/api/telemetry_hub.py` | A | U | A | Telemetry HTTP API | 0025, telemetry_hub store | M |
| `backend/api/unified_alarms.py` | A | U | A | Unified alarm list | plant + telemetry alarms | M |
| `backend/telemetry_hub.py` | A | U | A | Ingestion service | drivers/samples | M |
| `backend/unified_alarms.py` | A | U | A | Aggregation logic | stores | M |
| `backend/platform_live.py` | A | U | A | SSE bus publish | `home.py` stream | M |
| `backend/api/home.py` | A | M | A | SSE hero events | platform_live | M |
| `backend/hero_rpc.py` | E | U | — | Inspect before stage | unknown callers | M |

---

## Backend — Release B

| Path | Cat | State | Release | Reason | Deps | Risk |
|------|-----|-------|---------|--------|------|------|
| `backend/api/push.py` | B | U | B | Push REST | 0026, HUB_DATA_KEY | M |
| `backend/push_delivery.py` | B | U | B | Provider queue | push store | M |

---

## Backend — category E (approval)

| Path | Cat | State | Release | Reason | Deps | Risk |
|------|-----|-------|---------|--------|------|------|
| `backend/api/platform.py` | E | M | ? | May mix platform + hero; read diff | platform devices | H |
| `backend/hub_relay.py` | E | M | ? | ESP hub relay; may be platform not Hero | MQTT | H |
| `backend/ingest.py` | E | M | ? | Native ingest changes | phase 6 | H |
| `backend/mqtt_ingest.py` | E | M | ? | Broker ingest | phase 6 | H |
| `backend/settings.py` | D | M | A+B | Retention + env; split hunks | migrations | M |

---

## Backend — shared (D)

| Path | Cat | State | Release | Reason | Deps | Risk |
|------|-----|-------|---------|--------|------|------|
| `backend/app.py` | D | M | A+B | Router registration | all API modules | H |
| `backend/services.py` | D | M | A+B | telemetry_hub + push lifecycle | — | H |

---

## Hub core — Release A support

| Path | Cat | State | Release | Reason | Deps | Risk |
|------|-----|-------|---------|--------|------|------|
| `hub/storage/telemetry_hub.py` | A | U | A | DB access 0025 | migration | M |
| `hub/telemetry_outcomes.py` | A | U | A | Telemetry processing | models | M |
| `hub/legacy_threshold.py` | A | U | A | Threshold compat | — | M |
| `hub/hero_params.py` | A | U | A | Parameter metadata | — | L |
| `hub/history.py` | E | M | ? | Retention — confirm Phase 7 | settings | M |
| `hub/maintenance.py` | E | M | ? | Retention jobs | 0025 | M |

---

## Hub — Release B + shared store

| Path | Cat | State | Release | Reason | Deps | Risk |
|------|-----|-------|---------|--------|------|------|
| `hub/storage/push.py` | B | U | B | Push store | 0026 | M |
| `hub/storage/postgres.py` | D | M | A+B | Attaches sub-stores | migrate | H |

---

## Hub — category C / E

| Path | Cat | State | Release | Reason | Deps | Risk |
|------|-----|-------|---------|--------|------|------|
| `hub/spool.py` | C | M | Excluded | Large new spool; not Hero customer | — | H |
| `hub/firmware_sign.py` | C | M | Excluded | Signing | firmware | M |
| `hub/provision.py` | C | M | Excluded | Provisioning | factory | M |
| `hub/models.py` | E | M | ? | Schema drift; may need migration | skills/tests | H |
| `hub/drivers/modbus_tcp.py` | E | M | ? | Driver change | CI drivers | M |
| `hub/runtime.py` | E | M | ? | Small delta | — | M |
| `hub/netsec.py` | E | U | ? | New module; phase 5.1? | tests | M |

---

## Migrations

| Path | Cat | State | Release | Reason | Deps | Risk |
|------|-----|-------|---------|--------|------|------|
| `db/migrations/0025_telemetry_alarms_events.sql` | A | U | A | Telemetry/alarm/event schema | prior | H |
| `db/migrations/down/0025_telemetry_alarms_events.sql` | A | U | A | Rollback | — | M |
| `db/migrations/0026_push_notifications.sql` | B | U | B | Push schema | after 0025 | H |
| `db/migrations/down/0026_push_notifications.sql` | B | U | B | Rollback | — | M |

---

## Tests — Release A

| Path | Cat | State | Release | Reason | Deps | Risk |
|------|-----|-------|---------|--------|------|------|
| `tests/api/test_phase7_telemetry.py` | A | U | A | Telemetry API | 0025 | L |
| `tests/api/test_phase71_unified_alarms.py` | A | U | A | Unified alarms | — | L |
| `tests/api/test_platform_stream_hero.py` | A | U | A | SSE hero events | — | L |
| `tests/api/test_telemetry_history_range.py` | A | U | A | Custom range API | — | L |
| `tests/frontend/test_hero_client_parity.py` | A | U | A | Web/mobile parity | — | L |
| `tests/frontend/test_hero_telemetry_normalize.py` | A | U | A | Normalize | — | L |
| `tests/frontend/test_hero_telemetry_range.py` | A | U | A | Range validation | — | L |
| `tests/db/test_phase71_retention.py` | A | U | A | Retention | 0025 | M |
| `tests/fixtures/` | E | U | ? | Inspect contents | tests | M |

---

## Tests — Release B

| Path | Cat | State | Release | Reason | Deps | Risk |
|------|-----|-------|---------|--------|------|------|
| `tests/api/test_push_tokens.py` | B | U | B | Push API + delivery | 0026 | L |
| `scripts/phase83_e2e_api.py` | B | U | B | API E2E incl. push | running hub | L |

---

## Tests — DB rollback lists (D)

| Path | Cat | State | Release | Reason | Deps | Risk |
|------|-----|-------|---------|--------|------|------|
| `tests/db/test_accounts_store.py` | D | M | A+B | Lists 0025+0026 | migrations shipped | M |
| `tests/db/test_building_migration.py` | D | M | A+B | same | — | M |
| `tests/db/test_claims_store.py` | D | M | A+B | same | — | M |
| `tests/db/test_commands_store.py` | D | M | A+B | same | — | M |
| `tests/db/test_versions_store.py` | D | M | A+B | same | — | M |
| `tests/db/test_platform_store.py` | D | M | A+B | rollback 0026 | — | M |

---

## Tests — category C / E

| Path | Cat | State | Release | Reason | Risk |
|------|-----|-------|---------|--------|------|
| `tests/api/test_phase6_mqtt.py` | E | U | ? | Phase 6 MQTT | H |
| `tests/api/test_phase6_reliability.py` | E | U | ? | Phase 6 | H |
| `tests/hub/test_phase6_registry.py` | E | U | ? | Registry | H |
| `tests/hub/test_hero_mqtt_acl.py` | E | U | ? | ACL — hero or platform? | M |
| `tests/hub/test_hero_params.py` | A | U | A | hero_params | L |
| `tests/hub/test_legacy_threshold.py` | A | U | A | legacy_threshold | L |
| `tests/hub/test_netsec.py` | E | U | ? | netsec module | M |
| `tests/hub/test_phase51_security.py` | E | U | ? | Security phase | M |
| `tests/hub/test_spool.py` | C | U | Excluded | spool | H |
| `tests/hub/test_firmware_sign.py` | C | M | Excluded | firmware | M |
| `tests/hub/test_provision.py` | C | M | Excluded | provision | M |
| `tests/platform/test_hub_hardware.py` | C | M | Excluded | hardware sync | M |
| `tests/platform/test_link_and_outbox.py` | C | M | Excluded | platform | M |
| `tests/platform/test_titi_relay8_sim.py` | C | M | Excluded | relay8 sim | M |
| `tests/drivers/test_titi_relay8_rtu.py` | C | M | Excluded | driver | M |
| `tests/drivers/test_http_json.py` | E | M | ? | minor delta | L |
| `tests/api/test_platform_pentest.py` | E | M | ? | 3-line delta | L |

---

## Documentation

| Path | Cat | State | Release | Reason | Risk |
|------|-----|-------|---------|--------|------|
| `docs/mobile/PHASE_8*.md` | A | U | A | Phase 8 + 8.5 audit trail | L |
| `docs/mobile/PHASE_8_4_*` | B | U | B | Push docs (subset of above) | L |
| `docs/mobile/PHASE_8_5_*` | A | U | A | Validation reports | L |
| `docs/mobile/PHASE_8_6_*` | A | U | A | This release prep | L |
| `docs/backend/PHASE_*` | A | U | A | Phase 6/7 backend docs | L |
| `docs/firmware/**` | C | U | Excluded | Firmware validation reports | M |

---

## Firmware — excluded (C)

All modified under:

- `firmware/TiTiInput8/**` (19 paths)
- `firmware/TiTiRelay8/**` (18 paths)
- `firmware/esp32-hub/**` (12 paths)

| Path | Cat | State | Release | Risk |
|------|-----|-------|---------|------|
| `docs/hardware/**` | C | M | Excluded | M |
| `docs/fa/platform/*.md` (4 files) | C | M | Excluded | M |
| `docs/platform/products/titi-input8.json` | C | M | Excluded | H |
| `docs/platform/products/titi-relay8.json` | C | M | Excluded | M |
| `simulators/esp_hub.py` | C | M | Excluded | M |
| `simulators/factory_board.py` | C | M | Excluded | M |
| `simulators/native_device.py` | C | M | Excluded | M |
| `simulators/titi_relay8.py` | C | M | Excluded | M |
| `simulators/platform_mqtt_loadtest.py` | E | U | ? | M |

---

## Config / lock / skills

| Path | Cat | State | Release | Reason | Risk |
|------|-----|-------|---------|--------|------|
| `.env.example` | D | M | A+B | FCM + examples | L |
| `requirements.lock` | D | M | ? | Confirm +2 lines; run lock.py | M |
| `.claude/skills/add-device/references/schema-cheatsheet.md` | E | M | ? | If models.py ships | M |

---

## Approval required (summary)

Do **not** stage until diff-reviewed and explicitly approved:

1. `backend/api/platform.py`, `hub_relay.py`, `ingest.py`, `mqtt_ingest.py`
2. `hub/spool.py`, `hub/models.py`, `hub/provision.py`, `hub/firmware_sign.py`
3. Entire `firmware/**` and hardware docs
4. `simulators/*` except hero-critical (none identified)
5. `tests/api/test_phase6_*`, `tests/hub/test_spool.py`, `tests/hub/test_netsec.py`, `tests/hub/test_phase51_security.py`
6. `backend/hero_rpc.py` — purpose unverified in manifest pass
7. `requirements.lock` — confirm dependency change
8. Shared files: `backend/app.py`, `backend/services.py`, `hub/storage/postgres.py` — **use `git add -p`**

---

## Modified-file count check

- **Modified (M):** 106 paths per `git diff --stat`
- **Untracked (U):** 52 paths in `git status` (including `.phase85/`)
- **Total classified above:** all paths from `git status --porcelain` except none omitted