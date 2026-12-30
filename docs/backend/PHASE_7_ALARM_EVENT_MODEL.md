# Phase 7 alarms and events

## Telemetry alarms (`telemetry_alarms`)

| State | Meaning |
|-------|---------|
| ACTIVE | Threshold fired, not acked |
| ACKNOWLEDGED | Operator acked; condition may still hold |
| RESOLVED | Condition cleared (auto on recovery sample) |
| CLOSED | Manual close |

At most one open row per `(device_id, parameter_key, threshold_id)` for ACTIVE/ACKNOWLEDGED.

## Device events (`device_events`)

Emitted for online/offline/reconnect, configuration changes, threshold triggers, alarm lifecycle, input/relay changes. Extend `TelemetryHubService.emit_event` for additional catalog entries.

**Note:** YAML `alarm_events` (plant limits) remain separate; do not conflate with `telemetry_alarms`.

## Phase 7.1 unified read API

`GET /api/alarms/unified` returns both sources in one sorted list. Each alarm carries `source`, `source_alarm_id`, and `composite_id`. Mutations (ack, shelve, resolve) still use `/api/alarms/…` or `/api/platform/my/devices/{id}/alarms/…`.