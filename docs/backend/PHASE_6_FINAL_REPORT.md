# Phase 6 / 6.1 final report — server, backend, device management

Date: 2026-12-15 (UTC+3:30). Scope: **software on a developer workstation** (embedded MQTT broker, pgserver). Phase 7 not started.

## Final assessment (Phase 6.1)

| Area | Verdict | Notes |
|------|---------|-------|
| 1. Phase 6 software acceptance | **PASS** | Requirements implemented; 25 automated tests green |
| 2. Telemetry reliability | **PASS** | Hub accounting equation holds; 5528 vs 3682 explained (see §3) |
| 3. RPC reliability | **CONDITIONAL** | Simulated MQTT/HTTP E2E; no physical device; no hub MQTT resend loop |
| 4. Recovery reliability | **CONDITIONAL** | DB write retry proven in `tests/runtime/test_hub.py`; `msg_id` dedup is in-memory per `Ingest` |
| 5. Production capacity validation | **NOT VERIFIED** | Workstation soak only; not EMQX/production topology |

---

## 1. Test commands and results

### Automated tests (executed 2026-12-15)

```text
.venv\Scripts\python.exe -m pytest -q tests/api/test_phase6_reliability.py ^
    tests/api/test_phase6_mqtt.py tests/hub/test_phase6_registry.py ^
    tests/hub/test_hero_mqtt_acl.py tests/hub/test_hero_params.py
→ 25 passed in 109.65 s
```

### MQTT load / soak (workstation, not production)

**Reconciliation run (60 s):**

```text
python -m simulators.platform_mqtt_loadtest --register 20 --devices 8 --period 0.5 ^
    --seconds 60 --workers 2 --hero-fraction 0.25 --dedupe ^
    --json .load/mqtt-phase6-1-reconcile.json
```

**Extended soak (600 s — longest practical unattended run on this host; 24 h not executed):**

```text
python -m simulators.platform_mqtt_loadtest --register 40 --devices 15 --period 0.5 ^
    --seconds 600 --workers 3 --hero-fraction 0.25 --dedupe ^
    --json .load/mqtt-phase6-1-soak.json
```

**Phase 6 baseline (90 s, from earlier pass):** `.load/mqtt-phase6.json`

---

## 2. Telemetry reconciliation (5528 received vs 3682 stored)

### What the numbers mean

| Counter | Meaning |
|---------|---------|
| `hub.stats.samples_received` | **Tag-level** samples emitted by drivers (each key in `values` counts once) |
| `hub.stats.samples_filtered` | Samples kept in **live cache** but **not** stored (history deadband / heartbeat) |
| `history.passed` | Samples that passed the history filter (eligible for DB) |
| `samples_written_counter` | Rows sent to `write_samples` (batch size; after flush) |
| `samples_stored_db` | `COUNT(*)` from `samples` for platform devices |
| `ingest.counters.telemetry` | MQTT/HTTP **messages** accepted by `Ingest.telemetry()` |
| `ingest.counters.telemetry_deduped` | Messages dropped by `msg_id` **before** the driver runs |

**Hub identity (always):**  
`samples_received == samples_filtered + history.passed`

After flush with empty buffer:  
`history.passed == samples_written_counter` (when no drops).

### Numerical reconciliation — Phase 6 baseline (`.load/mqtt-phase6.json`)

| Step | Quantity | Explanation |
|------|----------|-------------|
| MQTT publishes (client ok) | 2,671 | Telemetry + Hero + scheduling |
| MQTT broker messages | 2,686 | Includes 15× `state` online |
| Ingest `telemetry` accepted | 1,526 | Payloads that reached the native driver |
| Ingest `telemetry_deduped` | ~1,145 | `msg_id` dedupe (`--dedupe`: half of TiTi telemetry) — *estimated as 2,671 − 1,526 − non-telemetry MQTT* |
| **Tag samples received** | **5,528** | ~1,526 messages × ~3.6 tags/msg (mix of 4-tag TiTi and 1-tag Hero) |
| **History filtered (deadband)** | **~1,846** | **5,528 − 3,682** — unchanged values within deadband |
| **DB rows (`samples_stored`)** | **3,682** | Subset that passed history filter and flushed |
| `samples_dropped` | 0 | No buffer overflow |
| Unexplained hub loss (after flush) | 0 | Once `samples_filtered` is included, nothing is “lost” |

The earlier report compared **tag samples received** to **DB rows** without reporting **`samples_filtered`**, which made the gap look like missing data. It is **intentional non-storage** (`hub/history.py`), not ingest failure.

### Numerical reconciliation — Phase 6.1 soak (600 s, measured)

| Metric | Value |
|--------|------:|
| Duration | 600.48 s |
| Concurrent MQTT sessions | 15 |
| Client publish rate | 29.62/s |
| MQTT messages | 17,839 |
| Ingest telemetry accepted | 10,129 |
| Ingest telemetry deduped | 7,695 |
| Tag samples received | 36,504 |
| History filtered | 12,300 |
| History passed / written / DB rows | 24,204 |
| `hub_equation_ok` | **true** |
| `unexplained_hub_loss_after_flush` | **0** |
| `write_errors` | 0 |
| Native `unknown_keys` | 297 (Hero/TiTi keys not on product — counted, not stored) |
| Native `bad_values` | 237 (coercion → bad quality sample, still in received) |

---

## 3. Latency measurements

| Layer | Instrumented? | Phase 6.1 soak (15 devices) |
|-------|---------------|----------------------------|
| Client `publish()` return | Yes | p50 **3.3 ms**, p95 **8.9 ms**, p99 **14.1 ms**, max **442.9 ms** (outlier) |
| Broker reception timestamp | **No** (embedded broker) | — |
| Publish → live hub cache | Yes (40 probes) | p50 **1.2 ms**, p95 **2.1 ms**, p99 **2.1 ms** |
| Publish → DB `samples.ts` per probe | **No** (not correlated in soak harness) | `tag_latest.received_at` logged once after probe |

Do **not** treat client publish latency as end-to-end plant latency.

---

## 4. RPC lifecycle evidence

### Flow (production code path)

1. API write / `POST .../rpc` `setValues` → `ControlService.request_write` → **command row in PostgreSQL**
2. `Ingest._deliver` → `MqttIngest.publish_command(..., hero_rpc=…)` → topic `d/<id>/cmd` **or** `v1/device/<id>/rpc/request/<uuid>`
3. Hero `setValues` **params use native keys** (`relay_1`), not full tag paths (`backend/mqtt_ingest.py`)
4. Simulator or device → `ack` or Hero `rpc/response` → `Ingest.hero_rpc_ack` / `ack` → `commands.advance`
5. `GET .../commands` → `command_view` with lifecycle labels

### Test classification

| Test | Class |
|------|-------|
| `test_hero_params.py`, `test_hero_mqtt_acl.py` | Unit |
| `test_phase6_registry.py` | Unit (mocked store) |
| `test_telemetry_accounting_equation` | Integration |
| `test_titi_mqtt_*`, `test_duplicate_msg_id_*`, ordering, mixed telemetry | Integration (simulated device) |
| `test_hero_rpc_mqtt_end_to_end`, `test_hero_mqtt_rpc_native_tag_keys` | **Simulated end-to-end** (NativeDeviceSim + real MqttIngest + Postgres) |
| `test_hero_rpc_set_values_api_lifecycle`, getValues, duplicate/late/invalid ack | **Simulated end-to-end** |
| Physical TiTi / Hero firmware on bench | **Not run** (would be real device E2E) |

Verified behaviours: native tag keys, duplicate Hero RPC ack, late ack after `expired` → `ignored`, invalid RPC JSON → MQTT `dropped`, command rows after ingest rebuild, API command history.

**Not verified:** hub-initiated MQTT command retry; `getValues` over MQTT RPC (HTTP `getValues` only).

---

## 5. Recovery and failure scenarios

| Scenario | Result | Evidence |
|----------|--------|----------|
| MQTT ingest disconnect/reconnect | Commands preserved in DB; dedup ring kept on same `Ingest` | `test_mqtt_ingest_reconnect_*`, `test_duplicate_msg_id_after_mqtt_reconnect` |
| Replace `Ingest()` instance | Command rows remain; **dedup ring resets**; must set `mqtt.ingest` | `test_dedup_ring_resets_when_ingest_rebuilt`, `test_command_rows_persist_when_ingest_is_rebuilt` |
| Database temporary outage | Samples buffered, retried; no drop when store recovers | `tests/runtime/test_hub.py::test_samples_survive_a_database_outage` (Modbus path; same `Hub.flush`) |
| Duplicate telemetry after reconnect | Same `msg_id` still rejected | `test_duplicate_msg_id_after_mqtt_reconnect` |
| Out-of-order telemetry | Latest cache follows last applied sample | `test_telemetry_updates_follow_publish_order` |
| Pending command after timeout | Status `expired`; late ack ignored | `test_late_rpc_ack_after_timeout_is_ignored` |
| Repeated command responses | Second ack does not regress `confirmed` | `test_duplicate_hero_rpc_response_does_not_regress_status` |
| Full backend process restart | Not exercised as separate pytest in 6.1 | DB persistence of commands implied by store tests |

**Limitation:** `msg_id` deduplication is **in-memory per `Ingest` process** (documented in `test_dedup_ring_resets_when_ingest_rebuilt`). Restarting the API process without broker replay can accept duplicate `msg_id` once.

---

## 6. Soak metrics summary (600 s workstation)

| Metric | Value |
|--------|------:|
| Concurrent MQTT sessions | 15 |
| Publish rate | 29.62 msg/s |
| Tag samples received | 36,504 |
| Stored (DB) | 24,204 |
| Deduplicated (`msg_id`) | 7,695 |
| History filtered | 12,300 |
| Unexplained loss | 0 |
| CPU (~1 core) | 8.4% |
| RAM | 96.2 MB |
| MQTT reconnects | 0 |
| Auth failures | 0 |
| Command success/failure | N/A (soak had no RPC commands) |

---

## 7. Compatibility

- TiTi `d/<id>/telemetry`, `state`, `ack`, `cmd`, … — **unchanged** (`test_titi_mqtt_telemetry_and_command`)
- Optional Hero `v1/device/<id>/attributes` and `rpc/...` — **additive** (`test_hero_attributes_map_to_tags`, Hero RPC tests)

---

## 8. Known limitations and risks

- **24-hour soak not run** (600 s is the longest completed run on this machine).
- **Production capacity** and EMQX clustering **not validated** here.
- **Broker timestamps** not available on embedded broker; true plant E2E latency needs staging broker + clock sync.
- **Load harness** sends some Hero keys that map to `unknown_keys` / `bad_values` on the load product — affects counters, not TiTi firmware.
- **`samples_written_counter` vs DB** can diverge when `ON CONFLICT (tag_id, ts) DO NOTHING` suppresses inserts (not observed in 6.1 soak: delta 0).
- **RPC retry** relies on operator re-write + `commands.expire`; no new automatic MQTT resend in 6.1.

---

## 9. Artefacts

| File | Purpose |
|------|---------|
| `docs/backend/PHASE_6_STATUS.md` | Short status |
| `docs/backend/PHASE_6_PLAN.md` | Original plan |
| `.load/mqtt-phase6.json` | 90 s baseline |
| `.load/mqtt-phase6-1-reconcile.json` | 60 s reconciliation |
| `.load/mqtt-phase6-1-soak.json` | 600 s soak |
| `simulators/platform_mqtt_loadtest.py` | Load/soak CLI |
| `tests/api/test_phase6_reliability.py` | Phase 6.1 reliability tests |

### Code changes in 6.1 (reliability only)

- `ingest.counters.telemetry_deduped` — observable dedup count
- `MqttIngest.counters.reconnects`
- Load harness: reconciliation block, publish vs ingest latency probes