# Phase 8.4 — Flutter / Android CI validation

## Configuration

| Item | Value |
|------|--------|
| Workflow | `.github/workflows/mobile.yml` |
| Flutter | **3.47.9** (stable, `subosito/flutter-action@v2`) |
| Steps | i18n `cmp`, `flutter pub get`, `analyze`, `test`, `build apk --release` |

## Previous failure (pre-Phase 8.4 fix)

| Run | Branch | Result | Root cause | Classification |
|-----|--------|--------|------------|----------------|
| [49323048393](https://github.com/IOTHERO/iot-data-hub/actions/runs/49323048393) | `platform` | **FAIL** | `flutter analyze`: `use_build_context_synchronously` in `mobile/lib/screens/add_device.dart:128` | **Pre-existing** (consumer screen, not `lib/hero/`) |

Dependency resolution and `pub get` succeeded on that run.

## Local workstation (Windows audit host)

| Step | Result |
|------|--------|
| `flutter` on PATH | **NOT TESTED** (SDK not installed) |
| `dart format` | **NOT TESTED** |
| `flutter analyze` | **NOT TESTED** locally; fix applied for known CI lint |
| `flutter test` | **NOT TESTED** locally |

## Repository fix (8.4)

- `add_device.dart`: use `context.mounted` before `ScaffoldMessenger.of(context)` after `await`.

## Fresh workflow dispatch

| Run | Commit (remote `HEAD` at dispatch) | Result |
|-----|-------------------------------------|--------|
| [49983964274](https://github.com/IOTHERO/iot-data-hub/actions/runs/49983964274) | `56f6a467` on `master` | **PASS** — `pub get`, `analyze`, `test`, APK build + artifact (8m2s) |

Local 8.4 commits (push backend, `add_device` lint, `push_registration_test.dart`) were **not** on that SHA; re-run CI after push to validate the full delta.

After pushing local changes, re-run:

```text
gh workflow run mobile.yml
gh run list --workflow=mobile.yml --limit 1
```

## i18n gate

CI requires `app/i18n/{en,fa}.json` byte-identical to `mobile/assets/i18n/{en,fa}.json`.

## iOS

**NOT TESTED** (no macOS / Xcode in CI or audit environment).