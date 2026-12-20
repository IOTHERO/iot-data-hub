# Phase 8.7 — CI results

Evidence applies to integration HEAD **`9567c611389064c1dadfd87a9185257eec58b111`** on branch **`platform`** unless noted.

## `ci.yml`

| Run ID | Trigger | SHA | Result | URL |
|--------|---------|-----|--------|-----|
| 49989039020 | workflow_dispatch | `0a524bf` | **FAIL** (ruff) | https://github.com/IOTHERO/iot-data-hub/actions/runs/49989039020 |
| 49990373342 | workflow_dispatch | `bfe5592` | **FAIL** (collection: missing `test_phase6_mqtt`) | https://github.com/IOTHERO/iot-data-hub/actions/runs/49990373342 |
| 49992632942 | workflow_dispatch | `e64561c` | **FAIL** (2 API tests) | https://github.com/IOTHERO/iot-data-hub/actions/runs/49992632942 |
| **49995631162** | workflow_dispatch | **`9567c61`** | **CONDITIONAL** | https://github.com/IOTHERO/iot-data-hub/actions/runs/49995631162 |

### Run 49995631162 job matrix

| Job | Conclusion |
|-----|------------|
| lint (ruff, bandit, pip-audit) | success |
| test (ubuntu-latest) | success |
| test (windows-latest) | success |
| package | success |
| docker | success |
| loadtest | **failure** — Windows `pgserver` `initdb` failed (environment); not a hero code regression |

## `mobile.yml`

| Run ID | Trigger | SHA | Result | URL |
|--------|---------|-----|--------|-----|
| 49989045716 | workflow_dispatch | `0a524bf` | **FAIL** (`flutter analyze`) | https://github.com/IOTHERO/iot-data-hub/actions/runs/49989045716 |
| 49992641255 | workflow_dispatch | `e64561c` | **PASS** | https://github.com/IOTHERO/iot-data-hub/actions/runs/49992641255 |
| **49998499468** | workflow_dispatch | **`9567c61`** | **PASS** | https://github.com/IOTHERO/iot-data-hub/actions/runs/49998499468 |

### Mobile run 49998499468

| Step | Result |
|------|--------|
| Flutter | **stable 3.47.9** (`FLUTTER_ROOT`: `stable-3.47.9-x64`) |
| `flutter pub get` | success |
| `flutter analyze` | success |
| `flutter test` | success |
| Android release APK | success (artifact `titiswitch-flutter-apk`) |

## Fix commits pushed after Release B

`239249b` → `fb9295e` → `bfe5592` → `e64561c` → `9567c61` — CI hygiene and missing Release A backend/test dependencies discovered by Actions.