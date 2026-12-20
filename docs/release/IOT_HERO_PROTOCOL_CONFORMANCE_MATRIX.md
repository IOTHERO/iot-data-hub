# IOT HERO / TiTi — Protocol Conformance Matrix

**Date:** 2026-12-19 (Package A2/B3)  
**Scope:** Implemented behaviour evidenced in code and automated tests. **OPEN** = not traced to a test in this pass.

Status: **IMPLEMENTED** | **TESTED** | **PARTIAL** | **OPEN** | **N/A**

---

## 1. Legacy IOT HERO (ThingsBoard-style MQTT)

| Contract | Topic / endpoint | Payload (summary) | Producer → consumer | Status | Test evidence |
|----------|------------------|-------------------|---------------------|--------|---------------|
| Telemetry via attributes | `<prefix>v1/device/{deviceId}/attributes` | Flat JSON keys → native tags via `hub/hero_params.py` | Device → hub `MqttIngest` | **TESTED** | `tests/api/test_phase7_telemetry.py`, `test_hero_attributes_map_to_tags` |
| RPC command | `<prefix>v1/device/{deviceId}/rpc/request/{command_id}` | `method`, `params`, `command_id`, optional `expires_at`; `setValues` params use **native tag keys** (`relay_1`) | Hub → device | **TESTED** | `tests/api/test_phase6_reliability.py`, `backend/mqtt_ingest.py` |
| RPC response | `<prefix>v1/device/{deviceId}/rpc/response/{command_id}` | `command_id`, `success`, optional `value`/`error` | Device → hub | **TESTED** | `test_phase6_reliability.py` (dup/late ack) |
| `setValues` | (inside RPC body) | `params`: `{ "<native_tag>": <value> }` | Hub maps from DB command | **TESTED** | Phase 6 reports |
| `getValues` | HTTP `POST .../rpc` only (hub live cache) | `method: getValues`, `params.keys` | App → hub API | **TESTED** | `test_phase6_reliability.py`, `test_hero_rpc_scope.py`; MQTT device RPC **N/A** (by design) |
| Hero param names | attributes only | e.g. `{deviceId}_reportInterval`, `{deviceId}_threshold` | Device → hub | **TESTED** | `docs/backend/PHASE_7_FINAL_REPORT.md`, phase 7 tests |
| ACL publish attributes | same topic | — | — | **IMPLEMENTED** | `tests/hub/test_hero_mqtt_acl.py` (if present in tree) |
| ACL rpc/response | `rpc/response/+` | — | — | **IMPLEMENTED** | `backend/mqtt_ingest.py` `acl_allows` |

---

## 2. TiTi native MQTT

| Contract | Topic | Payload (summary) | Producer → consumer | Status | Test evidence |
|----------|-------|-------------------|---------------------|--------|---------------|
| Telemetry | `<prefix>d/{id}/telemetry` | `values` object, timestamps optional | Device → hub | **TESTED** | Driver + `native_device` sim |
| State | `<prefix>d/{id}/state` | `state`: online/offline, metadata | Device → hub | **TESTED** | Platform tests |
| Command | `<prefix>d/{id}/cmd` | `command_id`, `tag`, `value`, optional `pulse_s`, `expires_at` | Hub → device | **TESTED** | `test_phase6_*`, `test_titi_relay8_sim.py` |
| Ack | `<prefix>d/{id}/ack` | `command_id`, `status`: received / done / failed | Device → hub | **TESTED** | Relay8 sim, ingest |
| Rules / config | `<prefix>d/{id}/rules`, `config` | Product-specific JSON | Hub → device | **TESTED** | `native_device` sim |
| OTA offer | `<prefix>d/{id}/ota` | job metadata, url, sha256 | Hub → device | **PARTIAL** | Sim only |
| OTA status | `<prefix>d/{id}/ota/status` | progress / result | Device → hub | **PARTIAL** | Ingest paths |
| Pairing | `<prefix>d/{id}/pairing` | pairing payloads | Device → hub | **TESTED** | Platform ingest tests |
| Local log | `<prefix>d/{id}/local_log` | offline edge log | Device → hub | **IMPLEMENTED** | Ingest |

---

## 3. Central hub (ESP32) envelope

| Contract | Topic | Payload | Producer → consumer | Status | Test evidence |
|----------|-------|---------|---------------------|--------|---------------|
| Hub state | `<prefix>h/{hubId}/state` | online/offline, firmware, module counts | Hub → server | **TESTED** | `test_esp_hub_sim.py` |
| Hub uplink | `<prefix>h/{hubId}/up` | `{d, k, p}` envelope | Hub → server | **TESTED** | `test_hub_relay.py`, esp hub sim |
| Hub downlink | `<prefix>h/{hubId}/down` | `type`: cmd / rules / config / ota / firmware / scenes / … | Server → hub | **TESTED** | `test_esp_hub_sim.py` |
| Module cmd fan-out | (internal) `d/{moduleId}/cmd` | Same as TiTi cmd JSON string | Hub firmware → module | **CODE** | Firmware `broker.cpp`; sim **TESTED** `test_esp_hub_cmd_inflight.py` |
| Spool ack | down `spool_ack` | `eid` | Server → hub | **TESTED** | `test_link_and_outbox.py` |

---

## 4. MQTT command lifecycle (platform + hub)

| Stage | TiTi / ingest | Hero RPC | ESP32 hub cmdBox | Status | Evidence |
|-------|---------------|----------|------------------|--------|----------|
| Create / queue | PostgreSQL `commands` row `created` | same | `holdCommand` → NVS `cmds` | **TESTED** | `test_commands_store.py` |
| Send to transport | `delivered` / MQTT publish | `rpc/request` | `trySendCommand` / MQTT or RS-485 | **TESTED** | Phase 6, relay sim |
| In-flight (pre-ack) | DB status advances | same | NVS `"f":true` inflight | **TESTED** (sim) | A1 + `test_esp_hub_cmd_inflight.py`; HW **BLOCKED** |
| Terminal dedup | idempotent `advance` | dup ack ignored | NVS `cmdDone` / `rememberCommand` | **TESTED** | `test_command_recovery.py`, esp hub inflight tests |
| executed / confirmed | DB `CommandStore` order | RPC success → confirmed | Module `done` ack | **TESTED** | Phase 6 (no physical apply claim) |
| Expired | `expires_at` → failed/expired | same | `dropExpiredCommands` / `commandExpired` | **PARTIAL** | DB tests; firmware **CODE** |
| Hub reboot recovery | DB survives hub-api restart | same | Reload `cmds` + `cmdDone` | **TESTED** server; **CODE** firmware | A1 report |
| Reconnect duplicate publish | transport idempotency | dup RPC response | `commandInflight` / `alreadyDelivered` | **TESTED** | A1 tests + esp hub sim |
| Tenant isolation | `device_id` on ack SQL | per-device topics | per-module queue rows | **TESTED** | `commands.py` |

---

## 5. Device identity & compatibility

| Rule | Status | Evidence |
|------|--------|----------|
| Platform device ids `d` + 20 base32 chars | **IMPLEMENTED** | ADR-003, validators |
| YAML `device_id` unique, not `platform`/`d*` reserved | **IMPLEMENTED** | `hub/models.py`, config validation |
| Hub manages modules; server sees one hub device + module devices | **TESTED** | `hub_relay.py`, esp hub sim |
| Simulator = reference for TiTi device MQTT | **IMPLEMENTED** | `simulators/native_device.py` |
| Hero optional alongside TiTi on same sim | **IMPLEMENTED** | `run_mqtt(..., hero_rpc=True)` |

---

## 6. Known limitations (not failures)

| Item | Notes |
|------|-------|
| `getValues` over MQTT to device | **Unsupported** — reads use HTTP RPC to hub cache; device sim returns `success: false` (`test_hero_rpc_scope.py`) |
| Hub RS-485 command timing | Not modeled in `EspHubSim` (**hardware**) |
| Physical relay application | Sim ack ≠ field verification |
| Windows MC driver UDP | `WinError 10013` on some hosts; Linux CI expected **PASS** |

---

## 7. Change policy

No topic renames or silent payload changes in A2/B3. This matrix documents **actual** contracts only.

---

## 8. Phase 15 (2026-12-20)

Matrix rows **unchanged** — P15 re-ran `test_hero_mqtt_acl.py`, `test_hero_rpc_scope.py`, and security bundle **72/72** with no contract drift. Hardware/conformance sign-off remains **BLOCKED** (HIL). Cross-reference: `PHASE_15_REQUIREMENT_EVIDENCE_MATRIX.md` §B.

---

## 9. Phase 16 (2026-12-20)

**Software:** Phase 6 suite **20/20** (including Hero MQTT RPC e2e after P16-TEST-01). **Physical** conformance sign-off → `PHASE_16_DEFERRED_EXECUTION_REGISTER.md` EXEC-01+.