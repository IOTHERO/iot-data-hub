# Phase 8.3 — Flutter testing

## New tests

| File | Covers |
|------|--------|
| `hero_telemetry_range_test.dart` | Custom range validation |
| `hero_live_bus_test.dart` | SSE type filtering |
| `hero_telemetry_test.dart` | Point normalization (8.2) |
| `hero_models_test.dart` | Unified alarms (8.0) |

## Required CI commands

From `mobile/` with Flutter **3.47.9** (see `.github/workflows/mobile.yml`):

```
flutter pub get
dart format .
flutter analyze
flutter test
flutter build apk --release
```

## Local execution (this phase)

| Step | Result |
|------|--------|
| `flutter` on PATH (Windows dev PC) | **NOT AVAILABLE** |
| GitHub Actions **mobile** workflow | **Use for evidence** — open latest run for analyze/test/APK |

Do not treat undiscovered local SDK as a passing build.

## iOS

`flutter build ipa` on macOS + Xcode — **NOT TESTED** in Phase 8.3.