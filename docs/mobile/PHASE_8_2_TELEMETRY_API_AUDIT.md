# Phase 8.2 — Telemetry API audit

## Consumer chart API (legacy, unchanged)

| Item | Value |
|------|--------|
| Route | `GET /api/platform/my/devices/{device_id}/history` |
| Query | `tag`, `hours` (1–744), `points` (10–500) |
| Auth | `device.view` |
| Filter | Only template tags with `ui.chart` |
| Response | `[{ts, value}]` — floats; booleans as 0/1 |
| Storage | Same `store.history()` buckets |

Used by: `app/js/views.js` chart, `mobile/lib/ui/chart.dart` (24 h sparkline).

## Phase 7 canonical API (IOT HERO hero charts)

| Item | Value |
|------|--------|
| Route | `GET /api/platform/my/devices/{device_id}/telemetry/history` |
| Query | `parameter_key`, `start`, `end` (ISO UTC), `limit` (1–MAX) |
| Auth | `device.view` + device ownership |
| Filter | Tag must exist in hub (`platform.devices.{id}.{key}`) |
| Response | `{device_id, parameter_key, points: HistoryPoint[]}` |

`HistoryPoint`: `ts`, `value` **or** bucketed `avg`/`min`/`max`, `quality`.

Latest: `GET …/telemetry/latest?keys=…` → `{values: {key: {value, ts, received_at, quality}}}`.

## Equivalence

- **Same underlying samples** for a platform tag when both APIs allow the key.
- Consumer API **restricts** to chart-eligible template tags; telemetry/history allows any registered hub tag.
- Consumer API returns **simplified** floats; telemetry/history preserves bool/string and quality.
- **Canonical choice for new hero work**: `telemetry/history` + `telemetry/latest`.

## Backward compatibility

No changes to `/history?tag=` or existing response schemas in Phase 8.2.