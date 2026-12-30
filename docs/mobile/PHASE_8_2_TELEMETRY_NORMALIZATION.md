# Phase 8.2 — Telemetry normalization (Web + Flutter)

## Shared rules

1. Use `value` if present, else `avg` for bucketed rows.
2. Skip points with no value/avg — **do not plot as zero**.
3. Booleans → digital series (0/1 display; timeline UI).
4. Sort by `ts` ascending.
5. Timestamps: parse as UTC; display with existing locale (`when`, `i18n.when`).
6. Stale hint: show `received_at` from `telemetry/latest` when available.
7. Do not re-apply deadband/heartbeat client-side.

## Implementations

| Client | Module |
|--------|--------|
| Web | `app/js/hero_telemetry.js` — `normalizeHistoryPoints`, `RANGES` |
| Flutter | `mobile/lib/hero/telemetry_normalize.dart` |

## Fixture

`tests/fixtures/telemetry_history_points.json` — checked by `tests/frontend/test_hero_telemetry_normalize.py` and `mobile/test/hero_telemetry_test.dart`.