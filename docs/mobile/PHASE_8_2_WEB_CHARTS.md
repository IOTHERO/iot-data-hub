# Phase 8.2 — Customer web charts

## Entry

`#/hero/charts` — linked from IOT HERO dashboard and implemented in `app/js/hero_telemetry.js`.

## UX

- Device and parameter dropdowns (parameters from device `view.tags`).
- Range: 1 h, 6 h, 24 h, 7 d, 30 d.
- Numeric: SVG line chart (`svg.hero-chart`).
- Digital: `.digital-timeline` bars.
- Loading / empty / error states.
- RTL/LTR via existing `dir` and i18n.

## API

`fetchTelemetryHistory()` → `GET …/telemetry/history` with `start`/`end` ISO bounds and `limit=1000`.

No new charting library; same SVG approach as device sparkline.