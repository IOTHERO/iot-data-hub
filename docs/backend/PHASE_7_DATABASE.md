# Phase 7 database (`0025_telemetry_alarms_events`)

| Table | Purpose |
|-------|---------|
| `device_telemetry_config` | `report_interval_s`, legacy threshold JSON |
| `telemetry_thresholds` | Per-parameter rules |
| `telemetry_alarms` | Lifecycle alarms |
| `device_events` | Event log |
| `device_state_history` | Online + bool state transitions |
| `telemetry_msg_dedup` | Persistent `msg_id` keys |

Indexes: alarm state/device, event ts/device/type, dedup `seen_at`.

**Retention:** raw `samples` via existing `run_retention`. Phase 7.1 adds optional purge for `device_events`, closed `telemetry_alarms`, and `telemetry_msg_dedup` (env vars in `PHASE_7_1_FINAL_REPORT.md`; default off except dedup 7d).

**Rollback:** `db/migrations/down/0025_telemetry_alarms_events.sql` (forward-only policy: restore backup if production data exists).