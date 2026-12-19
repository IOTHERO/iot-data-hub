# Phase 7 API (`/api/platform/my`)

Requires platform org membership. Reads: `device.view`. Threshold/alarm mutations: `device.operate`.

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/devices/{id}/telemetry/latest` | Live values (`keys` query optional) |
| GET | `/devices/{id}/telemetry/history?parameter_key=` | Time range history (uses `samples`) |
| GET | `/devices/{id}/telemetry/config` | `report_interval_s`, legacy threshold JSON |
| GET | `/telemetry/accounting` | In-process outcome counters |
| POST/PATCH/DELETE | `/devices/{id}/thresholds` | Threshold CRUD |
| GET | `/alarms`, `/devices/{id}/alarms` | Telemetry alarms |
| POST | `/devices/{id}/alarms/{aid}/acknowledge` | ACTIVE → ACKNOWLEDGED |
| POST | `/devices/{id}/alarms/{aid}/resolve` | → RESOLVED |
| POST | `/devices/{id}/alarms/{aid}/close` | → CLOSED |
| GET | `/alarms/statistics` | Counts by state |
| GET | `/events` | Device events (filters: type, severity, since) |
| GET | `/devices/{id}/state-history` | Online/input/relay/config log |

Example threshold create:

```http
POST /api/platform/my/devices/{device_id}/thresholds
{"parameter_key": "power", "condition_type": "upper", "upper_bound": 10.0,
 "severity": "major", "duration_s": 5}
```