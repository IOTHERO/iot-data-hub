# Phase 8.2 — Cross-platform tests

## Executed (this phase)

| Test | Result |
|------|--------|
| `tests/frontend/test_clients_agree.py` | PASS |
| `tests/frontend/test_hero_telemetry_normalize.py` | PASS |
| `tests/frontend/test_hero_client_parity.py` | PASS |
| `tests/frontend/test_mobile.py` | PASS |
| `tests/api/test_phase7_telemetry.py::test_telemetry_history_api` | PASS |
| `tests/api/test_platform_stream_hero.py` | PASS |

## Flutter

| Test | Result |
|------|--------|
| `mobile/test/hero_telemetry_test.dart` | NOT RUN locally (no Flutter SDK on PATH) |
| CI mobile workflow | Use GitHub Actions for authoritative run |

## Manual e2e (20 scenarios)

**NOT TESTED** in this session — requires simultaneous browser + emulator against `hub-sim` + `hub-api --dev`. Follow checklist in Phase 8.1 doc; add chart comparison steps 5–8 from Phase 8.2 brief.