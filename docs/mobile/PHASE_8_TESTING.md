# Phase 8 — Testing

## Repository tests (Python, no Flutter SDK required)

| Test | Purpose |
|------|---------|
| `tests/frontend/test_mobile_api.py` | Every `/api/...` in `mobile/lib` matches a hub route |
| `tests/frontend/test_mobile.py` | `app/i18n` ↔ `mobile/assets/i18n` byte parity |
| `tests/frontend/test_clients_agree.py` | Web/mobile API normalization consistency |

Run:

```text
.venv\Scripts\python.exe -m pytest tests/frontend/test_mobile_api.py tests/frontend/test_mobile.py -q
```

## Flutter tests (`mobile/test/`)

| File | Phase 8 |
|------|---------|
| `hero_models_test.dart` | `UnifiedAlarm`, `dashboardFromSummary` |
| `i18n_test.dart`, `screens_test.dart`, `widgets_test.dart` | Regression |
| `security_test.dart`, `local_test.dart` | Tokens / local signing |

CI (`.github/workflows/mobile.yml`) runs:

```text
flutter pub get
flutter analyze
flutter test
flutter build apk --release
```

## Local environment note

If `flutter` / `dart` are not on `PATH` (common on Windows dev PCs), run the same commands on a machine with Flutter 3.47.9 or rely on CI artifacts.

## Integration tests against live hub

Not automated in Phase 8 PR checks. Manual validation:

1. `hub-sim` + `hub-api --dev`
2. Sign in on emulator/device, open Me → IOT HERO suite
3. Verify dashboard summary, unified alarms, events, commands

Do not claim real-backend integration in reports without executing this flow.