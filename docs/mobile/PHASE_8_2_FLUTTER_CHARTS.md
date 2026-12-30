# Phase 8.2 — Flutter hero charts

## Screen

`mobile/lib/hero/telemetry_chart_screen.dart` — opened from hero dashboard.

## Behavior

Mirrors web: device/param/range chips, pull-to-refresh, bounded `limit: 1000`, `CustomPainter` line chart or digital timeline.

Uses existing `HeroApi.telemetryHistory` / `telemetryLatest`.

## Tests

`mobile/test/hero_telemetry_test.dart` — normalization unit tests.

CI: `.github/workflows/mobile.yml` runs `flutter test` when Flutter is available.