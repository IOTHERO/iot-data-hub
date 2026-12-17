# Phase 8 — UI/UX (IOT HERO)

## Branding

- Application title: **IOT HERO** (`app.title` in `app/i18n/en.json` and `fa.json`, synced to `mobile/assets/i18n/`).
- `MaterialApp.title` in `main.dart` set to IOT HERO.
- Legacy TiTiSwitch strings remain for scene/automation copy where not yet rebranded.

## Design system

Reuses the existing industrial dashboard kit:

- `ui/kit.dart` — `WebCard`, `WebChip`, `ChipTone`, `WebButton`, typography via `Tk.of(context)`.
- `ui/theme.dart` — light/dark, accent colour from Me settings.
- `ui/widgets.dart` — layout helpers.

Status colours: `Tk.warn`, `Tk.accent`, `Tk.muted`, chip tones `ok | warn | danger | accent`.

## Hero screens

| Screen | Purpose |
|--------|---------|
| Onboarding | First-run explanation; key `hero_onboarding_done` in `Store` |
| Dashboard | Summary stats, pull-to-refresh, links to alarms/events/commands |
| Alarms | Unified list; ack plant (`POST /api/alarms/{id}/ack`) and telemetry (platform route) |
| Events | `GET /api/platform/my/events` |
| Commands | Aggregated per-device command rows |

## Localization

- Source of truth: `app/i18n/{en,fa}.json`.
- Runtime: `core/i18n.dart` loads bundled JSON; RTL when language is `fa`.
- Hero keys under `hero.*` (suite, dashboard, alarms, events, onboarding, offline hint).

## Accessibility

Touch targets follow existing `WebButton` / list tile patterns. No location permission added in Phase 8 hero flow.