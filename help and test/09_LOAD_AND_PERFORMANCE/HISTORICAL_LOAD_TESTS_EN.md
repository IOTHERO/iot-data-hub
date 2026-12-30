# Historical load tests (load test)

| Field | Value |
|------|-------|
| Document version | 1.0.1 |
| Documentation baseline | `efa88731331f60bf62ca605afbbe80c4acb7b641` |
| Audience | System engineer, software architect |
| Access label | ENGINEERING |
| Evidence status | TEST VERIFIED (CI) / ESTIMATE (production capacity) |
| Revision date | 1404/09/29 |

## Contents

### Tool definition

`hub-loadtest` (`simulators/loadtest.py`, entry point `hub-loadtest`) measures load with **simulated devices** (Modbus TCP, MQTT, OPC UA) against the **same real software hub** and PostgreSQL. This test is **not** a physical device or a real MQTT session with 200 field units; it is 200 **generated YAML profiles** with separate connections.

### CI evidence — Run 50011255058

| Field | Value |
|------|--------|
| GitHub Actions run ID | [50011255058](https://github.com/IOTHERO/iot-data-hub/actions/runs/50011255058) |
| Test commit | `dd3563b97d5b71ce8b4d4fefa9d9de0ba262ce63` |
| Workflow result | **success** (lint, test ubuntu/windows, **loadtest**, docker, package) |
| Command (from `.github/workflows/ci.yml`) | `python -m simulators.loadtest --devices 200 --tags 20 --seconds 120 --warmup 30 --json loadtest.json` |
| Environment | `windows-latest`, database `hub_loadtest` on the runner PostgreSQL service |

**Semantics:**

- **200** = number of **simulated** devices in the generated configuration (`--devices 200`)
- **20** = tags per device (`--tags 20`)
- **120 s** = measurement duration after warmup; **warmup 30 s**
- JSON output is stored as artifact `loadtest` (not in the local tree unless you download the artifact)

Acceptance report: `docs/mobile/PHASE_8_10_ACCEPTANCE_REPORT.md` — the phrase “200×20, 120 s, PASS” refers to this job.

### Known limitations

| Topic | Status |
|--------|--------|
| 1000-device load (GAP-B-07) | Historical target; **re-test** after optimization — SW-02 |
| Loadtest on GHA Windows with embedded pg | In Phase 8.8 sometimes `initdb Permission denied` — job table follows the Postgres service |
| Real factory capacity | **ESTIMATE** — do not claim capacity without benchmarking on the customer's target hardware |

### PASS thresholds in the tool (code reference)

`Limits` class in `simulators/loadtest.py`: online ratio ≥ 0.99, staleness, event-loop lag p99, DB write buffer, and history query p95. Numeric detail per run is authoritative only in that run's JSON file.

### Sample local test (Phase 8.8)

On a development workstation: `simulators.loadtest --devices 5 --tags 3 --seconds 8` with a separate pg path — **PASS** (not a substitute for CI 200×20).

## References

- `docs/mobile/PHASE_8_8_ACCEPTANCE_REPORT.md`
- `docs/mobile/PHASE_8_10_ACCEPTANCE_REPORT.md`
- `.github/workflows/ci.yml` job `loadtest`
- `09_LOAD_AND_PERFORMANCE/FUTURE_LOAD_TEST_PLAN_EN.md`
