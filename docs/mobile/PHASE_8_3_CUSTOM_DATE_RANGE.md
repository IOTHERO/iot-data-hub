# Phase 8.3 — Custom date range

## Behaviour

Both clients use `GET /api/platform/my/devices/{id}/telemetry/history` with ISO UTC `start` and `end`.

| Rule | Value |
|------|--------|
| Max custom span (UI) | **31 days** (`MAX_CUSTOM_MS` / `heroMaxCustomRange`) |
| Hub max span | 366 days (`backend/api/telemetry_hub.py` `_window`) |
| Point limit | **2000** (`HISTORY_LIMIT` / `heroHistoryLimit`) |
| Invalid range | `start >= end` → `hero.range_invalid` |
| Too long | → `hero.range_too_long` |

## Web

`app/js/hero_telemetry.js`: preset dropdown + **Custom range** option with `datetime-local` start/end; `validateCustomRange`, `fetchTelemetryHistoryRange`.

## Flutter

`telemetry_chart_screen.dart`: **Custom** chip + date/time pickers; `telemetry_range.dart` validation.

## Timezone

Inputs are **local**; converted to UTC before API call (`toISOString()` / `toUtc()`). Display uses existing locale helpers.

## Tests

- `tests/frontend/test_hero_telemetry_range.py`
- `mobile/test/hero_telemetry_range_test.dart`
- `tests/api/test_telemetry_history_range.py`