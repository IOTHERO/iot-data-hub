# Phase 7 telemetry

- **Ingress:** unchanged TiTi `d/<id>/telemetry` and Hero `v1/device/<id>/attributes` (mapped via `hub/hero_params.py`).
- **Normalization:** native tag keys → `platform.devices.{id}.{key}` samples.
- **Live vs history:** every accepted sample updates `hub.latest`; `HistoryFilter` decides `samples` persistence (deadband + heartbeat preserved).
- **Outcomes:** `hub/telemetry_outcomes.py`; exposed at `GET /api/platform/my/telemetry/accounting`.
- **Dedup:** `msg_id` in-memory ring + `telemetry_msg_dedup` (7-day prune via store helper).
- **Config attributes:** `{deviceId}_reportInterval` → `device_telemetry_config.report_interval_s`.
- **Thresholds (7.1):** evaluation uses `telemetry_thresholds` only. MQTT `{deviceId}_threshold` is stored as `threshold_legacy` and synced into rows with `metadata.origin=legacy_mqtt` when no API threshold exists for that parameter.