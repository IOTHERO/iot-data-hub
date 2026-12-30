# Phase 8 — Final report (IOT HERO Flutter)

Date: 2026-12-17  
Author: Phase 8 implementation (repository agent)

---

## 1. Executive summary

Phase 8 delivers an **IOT HERO-branded industrial layer** inside the existing Flutter app (`mobile/`, package `titiswitch`). New screens under `lib/hero/` connect to **real** Phase 7 REST APIs (unified alarms, platform events, telemetry façades, plant/telemetry alarm acknowledge) without mock data or a second device registry. The broader mobile product (auth, devices, relays, charts, scenes, offline cache, fa/en RTL) was already implemented for TiTiSwitch and remains the primary UX for home and device detail flows.

**This workstation did not have Flutter on PATH**; Python parity tests passed. **Android/iOS build and `flutter test` should be taken from CI** (`.github/workflows/mobile.yml`, Flutter 3.47.9) unless Flutter is installed locally.

**Explicit confirmations**

| Question | Answer |
|----------|--------|
| Android builds successfully? | **Conditional** — CI workflow builds release APK; not executed locally here |
| iOS builds successfully? | **No** — Windows environment; requires Mac/Xcode (`flutter build ipa`) |
| Real backend integration tested? | **Not in this session** — routes verified statically; manual hub-sim test recommended |
| Push notifications end-to-end? | **No** — no hub push-token API integrated |
| Persian RTL tested? | **Conditional** — fa JSON + existing RTL; hero screens use same i18n stack |
| All major features implemented? | **Partial** — hero suite is additive; spec’s full feature matrix spans pre-existing + hero + documented gaps |
| Critical security issues? | **None identified** in Phase 8 delta (no secrets added, writes still via hub API) |

---

## 2. Architecture implemented

See `PHASE_8_ARCHITECTURE.md`. Pattern: **ChangeNotifier `AppState` + `Api` + feature screens**; `HeroApi` as thin REST façade.

---

## 3. Application project structure

```
mobile/lib/
  core/          api, auth session, live SSE, store, i18n, local control
  screens/       shell, home, device, login, me, …
  hero/          Phase 8 industrial suite (new)
  ui/            kit, theme, chart, outputs
mobile/test/
  hero_models_test.dart (new)
app/i18n/        en.json, fa.json (source; synced to mobile/assets/i18n/)
docs/mobile/     Phase 8 documentation (new)
```

---

## 4. Features completed (Phase 8 delta)

- IOT HERO onboarding gate and dashboard
- Unified alarms list with plant and telemetry acknowledge
- Platform events timeline
- Command center (aggregated recent commands)
- Branding and `hero.*` localization
- API route parity enforced in CI via pytest

## 5. Features partially completed

| Feature | Notes |
|---------|--------|
| Main dashboard | Hero dashboard + existing home dashboard |
| Historical charts | Device screen 24 h chart; `HeroApi.telemetryHistory` ready, no standalone hero chart screen |
| Hub management | Edge/hub flows exist; no dedicated hero hub registry page |
| Device grouping | Home groups in `screens/group*.dart` |
| Telemetry monitoring | Live SSE + device view; hero latest/history API wrapper |
| Notifications | SSE alerts + settings; no FCM/APNs e2e |
| Command lifecycle | Shown from device log + hero list; states from backend JSON |

## 6. Files created

- `mobile/lib/hero/api.dart`, `models.dart`, `hub_screen.dart`, `onboarding_screen.dart`, `dashboard_screen.dart`, `alarms_screen.dart`, `events_screen.dart`, `commands_screen.dart`
- `mobile/test/hero_models_test.dart`
- `docs/mobile/PHASE_8_*.md` (nine documents)

## 7. Files modified

- `mobile/lib/main.dart` — title IOT HERO
- `mobile/lib/screens/me.dart` — link to hero suite
- `mobile/lib/core/api.dart` — cache unified alarms
- `app/i18n/en.json`, `app/i18n/fa.json` — `app.title`, `hero.*`
- `mobile/assets/i18n/en.json`, `fa.json` — synced copies

## 8. Backend endpoints integrated (hero façade)

- `GET /api/alarms/unified`
- `POST /api/alarms/{alarm_id}/ack`
- `GET /api/platform/my/summary`
- `GET /api/platform/my/events`
- `GET /api/platform/my/views` (commands screen)
- `GET /api/platform/my/devices/{id}/commands`
- `GET /api/platform/my/devices/{id}/telemetry/latest`
- `GET /api/platform/my/devices/{id}/telemetry/history`
- `POST /api/platform/my/devices/{id}/alarms/{alarm_id}/acknowledge`
- `POST /api/platform/my/devices/{id}/alarms/{alarm_id}/resolve`

Plus pre-existing auth, control, stream, alerts, device view APIs across `lib/screens/` and `lib/core/`.

## 9. New backend endpoints

**None** — Phase 8 is mobile-only.

## 10. Security implementation

Secure token storage, no passwords at rest, no MQTT admin secrets, TLS trust store, control via hub only. See `PHASE_8_AUTH_SECURITY.md`.

## 11. Localization

English and Persian keys for hero flows; RTL via existing `AppState` language. `tests/frontend/test_mobile.py` ensures asset parity.

## 12. Notification integration status

SSE + local notification hooks only; push provider not wired to hub. See `PHASE_8_NOTIFICATIONS.md`.

## 13. Offline behaviour

Cached GETs for platform paths and unified alarms; banner on hero dashboard. No offline relay commands. See `PHASE_8_OFFLINE_MODE.md`.

## 14. Automated test results

| Suite | Result (this session) |
|-------|------------------------|
| `tests/frontend/test_mobile_api.py` | **PASS** |
| `tests/frontend/test_mobile.py` | **PASS** |
| `flutter test` | **NOT RUN** (Flutter not on PATH) |
| `flutter analyze` | **NOT RUN** |

## 15. Flutter analyze results

Not run locally; CI step in `mobile.yml`.

## 16. Android build result

Not run locally; CI produces `titiswitch-flutter-apk` artifact.

## 17. iOS build result

**NOT TESTED** (requires macOS).

## 18. Known limitations

- Hero command center is O(devices) HTTP fan-out (capped).
- Plant alarm resolve/close beyond ack not exposed in hero UI.
- No dedicated telemetry chart screen in hero module.
- Full clean-architecture folder layout from spec not adopted.
- TiTiSwitch copy still appears outside hero/me branding.

## 19. Remaining technical debt

- Hub push registration API + mobile façade
- Paginated global commands endpoint (optional backend)
- Hero hub detail screen (modules, limits)
- Widget/integration tests for hero screens with mocked `Api`
- Optional rebrand pass on legacy strings
- Run `dart format` / `flutter analyze` before merge if editing on Windows without SDK (CI catches issues)

## 20. Phase 8 acceptance checklist

| # | Criterion | Status |
|---|-----------|--------|
| 1 | Flutter architecture | **CONDITIONAL** — hero layer on existing structure |
| 2 | Android application structure | **PASS** — unchanged standard `mobile/android/` |
| 3 | iOS application structure | **PASS** — unchanged standard `mobile/ios/` |
| 4 | Authentication | **PASS** — pre-existing |
| 5 | Localization | **PASS** — hero keys added |
| 6 | Persian RTL | **CONDITIONAL** — not UI-tested this session |
| 7 | Dashboard | **CONDITIONAL** — hero + legacy home |
| 8 | Device management | **PASS** — pre-existing screens |
| 9 | Hub management | **CONDITIONAL** — partial |
| 10 | Relay control | **PASS** — pre-existing + hub API |
| 11 | Telemetry monitoring | **CONDITIONAL** — live + history APIs |
| 12 | Historical charts | **CONDITIONAL** — device chart exists |
| 13 | Alarm management | **CONDITIONAL** — unified list + ack; not full plant resolve UI |
| 14 | Event history | **PASS** — hero events screen |
| 15 | Command center | **CONDITIONAL** — aggregated list |
| 16 | Device grouping | **PASS** — pre-existing groups |
| 17 | Push notification integration | **FAIL** — no e2e |
| 18 | Offline behavior | **CONDITIONAL** — cache + banners |
| 19 | Security | **PASS** — no regressions in delta |
| 20 | Unit tests | **CONDITIONAL** — hero_models + pytest parity |
| 21 | Widget tests | **NOT TESTED** — no new hero widget tests |
| 22 | Integration tests | **NOT TESTED** |
| 23 | Android build | **CONDITIONAL** — CI only |
| 24 | iOS build | **NOT TESTED** |
| 25 | Backend compatibility | **PASS** — static route parity |

---

## Stop condition

Phase 8 documentation and hero suite code are delivered. **Phase 9 not started.** Await explicit authorization before Phase 9 or production deployment.