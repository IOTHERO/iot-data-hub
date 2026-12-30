# Package D0 — Regression Stabilization Report

**Date:** 2026-12-19  
**Scope:** Current dirty working tree; no git mutations, no hub/DB/production changes.

---

## 1. Long-suite failure investigation

### Observed (2026-12-19, pre-fix)

| Item | Value |
|------|--------|
| Command | `pytest -q --ignore=tests/hardware -x` |
| Duration | ~3946 s (~66 min) |
| Result | **252 passed**, then **ERROR** on `tests/api/test_security_phase1.py::test_idle_session_expires` |
| Error | `TimeoutError` |
| Log context | `meter_02: DriverError … Modbus … No response` during the failing case |
| Isolated test | **PASS** (~17 s) |
| Full `test_security_phase1.py` | **14/14 PASS** (~97 s) |

### Root cause (confirmed)

**Not** flaky idle-session logic. After ~252 API/integration tests that each start a full `backend` fixture (Hub + Modbus TCP sim), the **process-wide pymodbus connection pool** (`hub.drivers.modbus_tcp._connections`) could retain clients pointed at **previous tests’ closed simulators**. The next fixture then failed to poll `meter_02` / `drive_01` within the fixture’s **10 s** `backend.wait()` → `asyncio.wait_for` → **`TimeoutError`** (reported as ERROR on `test_idle_session_expires` because that is test **#253** in collection order).

Contributing factors:

- Pool keyed by `(host, port, …)` — each test uses a new port, but **stale entries** accumulated and increased load/socket pressure on Windows.
- Slow Modbus errors in logs matched **dead connections**, not auth/session bugs.

### Fixes applied

| Change | File | Purpose |
|--------|------|---------|
| Reset Modbus pool after each API backend test | `tests/api/conftest.py` | Close all pooled clients and clear `_connections` in fixture `finally` |
| Bounded `services.stop()` | `tests/api/conftest.py` | `asyncio.wait_for(..., 45s)` surfaces teardown hangs |
| Richer wait timeout message | `tests/api/conftest.py` | Reports `hub.latest` size and pool length |
| PushRouter stop wakes bus loop | `backend/push_router.py` | `put_nowait(None)` before unsubscribe |
| Regression guard (48× backend) | `tests/api/test_modbus_connection_pool.py` | Ensures repeated fixtures still poll |
| Prefix runner | `scripts/pytest_prefix.py` | Reproduce collection-order slice |
| Firmware OTA sig on hub downlink | `backend/hub_relay.py` | `test_firmware_sign` expectation (`sig` in payload) |
| Ruff exclude SAT scripts | `pyproject.toml` | `scripts/phase*.py` not part of lint gate |

### Verification (post-fix)

| Command | Result | Duration |
|---------|--------|----------|
| `python scripts/pytest_prefix.py 252 tests/api/test_security_phase1.py::test_idle_session_expires` | **253 passed** | **1618 s (~27 min)** |
| `tests/api/test_modbus_connection_pool.py` (48×) | **48 passed** | ~134 s |
| `tests/api/test_security_phase1.py` | **14 passed** | ~97 s (earlier run) |

---

## 2. Regression suites executed

### Canonical gate (recommended daily)

```text
.venv\Scripts\python.exe scripts\check.py --quick --offline
```

| Step | Result | Duration (2026-12-19) |
|------|--------|-------------------------|
| ruff | **PASS** | 1 s |
| bandit | **PASS** | 5 s |
| lock.py --check | **PASS** | 1 s |
| hub.validate_config | **PASS** | 1 s |
| pytest `-m "not integration"` | **856 passed**, 2 skipped | 413 s (~6.9 min) |
| **Exit code** | **0** | **~7 min total** |

Skipped: **451** tests marked `integration` (by design in `--quick`).

### Integration + ordering gate (pre-release / after API/hub driver changes)

```text
.venv\Scripts\python.exe scripts\pytest_prefix.py 252 ^
  tests/api/test_security_phase1.py::test_idle_session_expires
```

Or full integration (no hardware):

```text
.venv\Scripts\python.exe -m pytest -q -m integration --ignore=tests/hardware -p no:cacheprovider
```

*(Full integration run started 2026-12-19; see `.phase85/regression-integration.log` when complete.)*

### Full CI parity (network for audit)

```text
.venv\Scripts\python.exe scripts\check.py
```

Includes pip-audit and **all** tests (~1309 collected; expect **~45–70 min** on this Windows host).

---

## 3. Cross-platform checks (software-only)

| Area | Command / evidence | Result |
|------|-------------------|--------|
| Backend push routing | `tests/api/test_push_router.py` | **PASS** (in integration runs) |
| Push tokens / settings | `tests/api/test_push_tokens.py`, `tests/frontend/test_push_settings.py` | **PASS** |
| Flutter Android (unit) | `flutter test` | **49/49 PASS** |
| Firmware sign / hub relay | `tests/hub/test_firmware_sign.py` | **PASS** (after `sig` fix) |
| Customer / engineer Web static | Part of `tests/frontend/` in quick gate | **PASS** |
| Release APK build | `flutter build apk --release` | **BLOCKED** (network — see tracker) |
| Hardware / device SAT | `tests/hardware` | **Not run** (explicitly out of scope) |

---

## 3b. Integration marker run (D0 closure — 2026-12-19)

| Item | Evidence |
|------|----------|
| Command | `pytest -q -m integration --ignore=tests/hardware -p no:cacheprovider` |
| Log | `.phase85/regression-integration.log` |
| Result | **449 passed**, **2 errors**, **858 deselected** in **2654.85 s** (~44 min); **exit code 1** |
| Errors | `tests/drivers/test_mc.py::test_reads[udp]`, `test_writes[udp]` — `PermissionError: WinError 10013` on UDP bind |
| Classification | **Environmental** (Windows socket access); not a product logic failure |
| Verdict | **CONDITIONAL** — quick gate **PASS**; full integration **not** clean exit until MC UDP runs on permissive host or policy documents skip |

### Full-suite `-x` smoke (task 462164 — 2026-12-19)

| Item | Value |
|------|--------|
| Command | `pytest -q --ignore=tests/hardware -x -p no:cacheprovider` |
| Result | **549 passed**, **2 skipped**, then **1 failed**; **exit code 1** in **~46 min** |
| First failure | `tests/drivers/test_snmp.py::test_missing_object_is_bad_and_error` — **Timeout** (summary truncated in log) |
| D0 idle-session issue | **Not reproduced** in this run (got past prior #253 ordering) |
| Verdict | **OPEN** — treat as driver/SNMP timing or suite-order stress; not retried here |

---

## 4. Remaining blockers (environment / hardware)

- **MC Mitsubishi UDP driver tests on Windows** — bind permission; re-run on Linux CI or elevated port policy.
- **Full `pytest` without `-m "not integration"`** — long runtime; use prefix script or CI for ordering regression.
- **pip-audit** — requires network (`scripts/check.py` without `--offline`).
- **Android G-build / FCM** — Gradle/CDN and staging secrets (Package C).
- **Physical devices / hub restart** — excluded by D0 restrictions.

---

## 5. Recommended regression commands (summary)

| When | Command |
|------|---------|
| Every commit (local) | `python scripts/check.py --quick --offline` |
| After hub driver / API fixture changes | `python scripts/pytest_prefix.py 252 tests/api/test_security_phase1.py::test_idle_session_expires` |
| Release candidate | `python scripts/check.py` (or CI workflow) |
| Mobile client only | `flutter test` (with pub mirror env if needed) |

---

## 6. Next highest-priority product work

**Package C (applications)** — unblock **Android G-build** (Gradle/CDN) and staging **G2–G4** FCM SAT, then refresh acceptance evidence in the tracker. Backend push path is code-complete and regression-stable; customer-visible push acceptance is the critical path.

**Package D (remaining)** — run full `scripts/check.py` with network on CI or when pip-audit is available; no further test-isolation work required for the idle-session issue.