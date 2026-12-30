# Phase 8 — Mobile architecture (IOT HERO)

## Executive summary

Phase 8 extends the existing **Flutter** app in `mobile/` (package `titiswitch`) rather than replacing it with a greenfield `lib/features/…` tree. The consumer home-automation flows (scenes, automations, local Wi‑Fi control) remain; the **IOT HERO** industrial suite lives under `mobile/lib/hero/` and is reached from **Me → IOT HERO suite**.

## Layers

| Layer | Location | Role |
|-------|----------|------|
| UI (screens/widgets) | `lib/screens/`, `lib/ui/`, `lib/hero/` | Material UI, shared kit (`ui/kit.dart`) |
| Application state | `lib/core/app_state.dart` | `ChangeNotifier`: session, home/org, i18n, theme |
| API client | `lib/core/api.dart` | JWT, refresh, offline cache, HTTP |
| Hero API façade | `lib/hero/api.dart` | Phase 7 unified alarms, telemetry history, events |
| Live updates | `lib/core/live.dart` | SSE `/api/platform/my/stream` |
| Local control | `lib/core/local.dart` | Signed LAN commands (not MQTT credentials) |
| Storage | `lib/core/store.dart` | Preferences + secure token storage |

State management: **Provider / ChangeNotifier** (`AppState`) — same as pre–Phase 8; no second framework.

## Navigation

- **Shell** (`screens/shell.dart`): home, devices, scenes, me.
- **Hero entry**: `HeroHubScreen` → optional `HeroOnboardingScreen` → `HeroDashboardScreen` → alarms / events / commands.
- Device detail, relays, charts: existing `screens/device.dart` + `ui/chart.dart` (24 h chart, command log).

## Dependency injection

Constructor injection of `AppState` into screens; no service locator. `HeroApi` is constructed per screen from `state.api`.

## Extensibility

Add industrial screens under `lib/hero/` and route from the dashboard. Reuse `HeroApi` for new hub REST contracts. Keep API paths in Dart strings so `tests/frontend/test_mobile_api.py` enforces parity with `backend/api`.

## Deviations from the Phase 8 brief

The spec suggested `lib/features/{authentication,dashboard,…}`. That full restructure was **not** applied to avoid regressing the shipped TiTiSwitch UX and CI. Industrial capabilities are layered incrementally in `lib/hero/`.

## Related docs

- `mobile/README.md` — build and signing
- `PHASE_8_API_INTEGRATION.md` — endpoint map
- `PHASE_8_FINAL_REPORT.md` — acceptance checklist