# Phase 6 implementation plan

Date: 2026-12-15. Based on the repository after Phase 5.1, not a greenfield backend.

## Already in place (reuse)

| Area | Location | Notes |
|---|---|---|
| Platform device registry | `platform_devices`, migration 0009+ | Lifecycle, RLS, maker/owner APIs |
| Claims and credentials | `backend/claims.py`, `hub/storage/claims.py` | Register, claim, reset, pairing |
| HTTP device ingest | `backend/api/ingest.py` | telemetry, state, ack, commands, broker hooks |
| MQTT ingest (`d/<id>/…`) | `backend/mqtt_ingest.py` | Shared subscription, ACL |
| TCP ingest | `backend/tcp_ingest.py` | TLS optional, newline JSON |
| Command persistence | `commands` table, `hub/storage/commands.py` | created → sent → delivered → executed → confirmed |
| Control-safety writes | `backend/control.py` | All app writes |
| Hub relay | `backend/hub_relay.py` | `h/<hub>/up` and `down` |
| REST device management | `backend/api/platform.py` | Maker and `/my/devices` |
| Load test (plant YAML) | `simulators/loadtest.py` | Modbus/MQTT scale, not platform MQTT |

TiTi firmware keeps the native contract (`d/<id>/telemetry`, `…/cmd`). Do not replace it.

## Phase 6 work (this pass)

1. **Hub registry transparency** — report `module_total`, `module_limit`, `module_omitted`, and omitted device ids. Firmware still accepts only `modules` (extra JSON keys are ignored).
2. **IOT HERO MQTT namespace** — optional `v1/device/<id>/attributes` and RPC response topics, same broker auth/ACL. Parameter names mapped via `hub/hero_params.py`.
3. **RPC over HTTP** — `POST /api/platform/my/devices/{id}/rpc` with `setValues` / `getValues` through the existing control and cache paths.
4. **Command API** — add `lifecycle` labels (CREATED … DONE) on `/my/devices/{id}/commands`.
5. **Telemetry dedup** — optional `msg_id` on ingest drops duplicates within a 500-message window per device.

## Deferred (later in Phase 6 or Phase 7)

| Item | Reason |
|---|---|
| Remove `MAX_MODULES` on hub firmware | RS-485 product limit; server now surfaces omission |
| Large-scale platform MQTT load test | Needs scripted run + report (6.2); not claimed without numbers |
| Persist hub alarms / scene_log | Phase 7.4 |
| Full ThingsBoard RPC request publish from server | HTTP RPC done; MQTT request path is ACL-only until needed |
| Engineering YAML plane as non-source-of-truth | ADR-001 scope beyond one pass |

## Validation

- Unit: `tests/hub/test_phase6_registry.py`, `test_hero_params.py`, `test_hero_mqtt_acl.py`
- Integration: existing `tests/api/test_ingest_api.py`, `test_hub_relay.py`
- No capacity figures without `hub-loadtest` or a new platform soak run