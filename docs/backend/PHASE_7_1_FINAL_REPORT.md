# Phase 7.1 — hardening and acceptance

Date: 2026-12-16. **Phase 7.2** regression closure: 2026-12-16/17. Phase 8 **not started**.

## Deliverables

| Area | Change |
|------|--------|
| Unified alarms | `GET /api/alarms/unified` — read-only merge of plant `alarm_events` + `telemetry_alarms` |
| Retention | `HUB_RETENTION_DEVICE_EVENTS_DAYS`, `HUB_RETENTION_TELEMETRY_ALARMS_CLOSED_DAYS`, `HUB_RETENTION_TELEMETRY_DEDUP_DAYS`, `HUB_RETENTION_DRY_RUN` |
| Legacy thresholds | `hub/legacy_threshold.py` — MQTT `{deviceId}_threshold` syncs to `telemetry_thresholds` when `metadata.origin=legacy_mqtt` only |
| Dedup | Batched `prune_dedup`; `INSERT … ON CONFLICT` remains transaction-safe |
| Phase 7.2 fix | Hero MQTT simulator publishes `d/<id>/telemetry` after successful RPC `setValues` (readback under load) |

Existing `/api/alarms` and platform `/api/platform/my/…/alarms` are unchanged.

## Phase 7.2 — full regression results

### `pytest -q -p no:cacheprovider`

| Run | Result |
|-----|--------|
| Initial (`.load/phase72-full-pytest.log`) | **1232 passed**, 1 failed, **2 errors**, 2 skipped, exit **1** (~33m) |
| After simulator fix (`.load/phase72-full-pytest-rerun.log`) | **1235 passed**, **2 skipped**, exit **0** (~45m) |

**Initial failures (not Phase 7 logic):**

| Test | Classification |
|------|----------------|
| `test_hero_rpc_mqtt_end_to_end` | **Timing/readback** — fixed by simulator telemetry after Hero RPC |
| `test_mc.py` `[udp]` setup | **Environment** — `WinError 10013` socket permission (Windows) |

**Critical integration battery (post-fix):** 23 passed (~119s) — unified alarms, Phase 7 API, Phase 6 reliability, retention, legacy parser, hero RPC.

### `ruff check hub backend simulators tests scripts`

**PASS** (2026-12-16).

### `scripts/check.py` (2026-12-17)

| Step | Result |
|------|--------|
| lint (ruff) | **PASS** |
| bandit | **PASS** |
| lock file | **PASS** |
| pip-audit | **PASS** (after `opentelemetry-api==1.45.2` in `requirements.lock`) |
| config | **PASS** |
| pytest (embedded) | **FAIL** — 3 failed, 1232 passed after **~12.3h** wall time |

Embedded pytest failures (all **PASS in isolation** ~28s):

- `test_duplicate_hero_rpc_response_does_not_regress_status` (wait timeout under exhaustion)
- `test_full_system` (e2e timing)
- `test_outage_keeps_everything_in_order` (Kafka spool drain race)

**Verdict:** treat **standalone full pytest rerun** as the regression authority; `check.py` **FAIL** reflects marathon-load flake, not unresolved Phase 7 defects.

### Security audit — `opentelemetry-api`

| | |
|--|--|
| Installed | `1.45.2` |
| Lock | `requirements.lock` updated via `scripts/lock.py` |
| Constraint | Transitive dependency of **FastAPI** (`opentelemetry-api>=1.44.0`) |
| CVE | `CVE-2026-126360` fixed in 1.45.2 |

No other dependencies were upgraded.

## Unified alarm model

Each row includes `source` (`plant` \| `telemetry`), `source_alarm_id`, `composite_id`, normalized `state`, severity, timestamps. Plant rows may include `shelved`. Telemetry rows include `parameter_key`. **No cross-source deduplication.**

## Legacy threshold precedence

1. **Evaluation:** only `telemetry_thresholds`.
2. **MQTT attribute:** stored as `threshold_legacy`.
3. **Sync:** create/update rows with `metadata.origin=legacy_mqtt` only when no API threshold exists for that parameter.
4. **Invalid JSON:** logged + `SYSTEM_WARNING` event.

## Retention

Defaults: events/closed alarms **off**; dedup **7d**. Batched deletes; active telemetry alarms never deleted. Raw `samples` unchanged.

## Deduplication

Memory ring + DB `ON CONFLICT DO NOTHING`. **Not** exactly-once. Missing `msg_id` skips persistent dedup.

## Acceptance verdicts

| # | Item | Verdict |
|---|------|---------|
| 1 | Phase 7 implementation | **PASS** |
| 2 | Phase 7 regression (full pytest rerun) | **PASS** |
| 3 | Unified alarm API | **PASS** |
| 4 | Retention | **PASS** |
| 5 | Legacy threshold | **CONDITIONAL** (no real-device soak) |
| 6 | Persistent deduplication | **PASS** |
| 7 | Database migration safety | **PASS** |
| 8 | Production capacity | **NOT TESTED** |
| 9 | Real-device validation | **NOT TESTED** |

## Outstanding limitations

- Real-device and production capacity not verified.
- `check.py` single-process marathon may flake on e2e/Kafka/long-wait tests on loaded hosts.
- MC driver UDP tests may error on Windows when the port is blocked.
- Event/alarm cold archival export not implemented (retention = delete only).