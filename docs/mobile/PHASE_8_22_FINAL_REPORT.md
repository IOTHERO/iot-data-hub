# Phase 8.22 — Command lifecycle (safe) and SSE final verification

**Date:** 2026-12-17  
**Hub:** `http://127.0.0.1:8010` — **not** restarted  
**DB:** `.phase85/db` (schema unchanged)  
**Device:** `E2E819-0001` / `dx4laimefmzpbo6vwwvkp` (retained)  
**Control:** `HUB_CONTROL_ENABLED=false` — **unchanged**  

---

## Executive summary

| Area | Verdict | Notes |
|------|---------|-------|
| Command lifecycle (mocked CI) | **PASS** | `test_ingest_api` + `test_data_control` |
| Command lifecycle (live 8010) | **BLOCKED** | Only `rejected_disabled` verified |
| SSE (live browser) | **PARTIAL** | Connection + `samples` on device route; no replay claim |
| Hero functional (API + embedded UI) | **PASS** | All primary routes render |
| Automated regression | **PASS** | **93** pytest + smoke scripts |
| Phase 8 software acceptance | **CONDITIONAL** | See §7 |

---

## 1. Command lifecycle — safe verification

### Mocked / isolated (real code paths, no physical devices)

| Test module | Result | Coverage |
|-------------|--------|----------|
| `tests/api/test_ingest_api.py` | **8 passed** (~103s) | Native sim HTTP/MQTT: applied → confirmed / failed / expired; RBAC; command list API |
| `tests/api/test_data_control.py` (subset run with frontend batch) | **PASS** | `test_control_disabled_globally` → `rejected_disabled` + message; validation, interlocks, outcomes in suite |

**Not claimed:** execution on plant hardware or on live **8010** with control enabled.

### Live hub (8010, software probe only)

| Check | Command | Result |
|-------|---------|--------|
| Control reject | `scripts/phase822_hero_api_smoke.py` | `control_reject`: **PASS** (`result: rejected_disabled`) |
| Command list API | same | `commands_list`: **PASS** (empty list — no applied commands) |
| UI command center | Browser `#/hero/commands` | **PASS** — «فرمان اخیر نیست» (expected with control off + no rows) |

**Required for live applied lifecycle (explicitly not done):** `HUB_CONTROL_ENABLED=true`, hub restart, `NativeDeviceSim` — **out of Phase 8.22 scope**.

---

## 2. SSE final verification

| Scenario | Layer | Result | Evidence |
|----------|-------|--------|----------|
| Initial connection | HTTP | **PASS** | `stream_http` in `phase822_hero_api_smoke.py` (200, stream opened, not drained) |
| Initial connection | Browser tap | **PASS** | `window.__p822` `live()` started during hero regression |
| `samples` after telemetry | Browser | **PASS** | `samples` frame @ `2026-12-17T11:03:04.422Z` on `#/device/...` (ingest @ `11:03:02Z`) |
| Refetch on hint — alarms | UI | **PASS** | `heroAlarms()` + `draw()` (8.21); list shows rows without waiting for SSE |
| Refetch on hint — events | UI | **PASS** | `heroEvents()` mounts with `draw()`; browser shows `DEVICE_RECONNECTED`, `ALARM_CREATED`, … |
| Refetch on hint — commands | UI | **PASS** | Empty state renders (no SSE subscription on commands page — API poll on mount only) |
| Refetch on hint — charts | UI | **PASS** | Device/param selectors populated; history from API |
| Page reload → new stream | Browser | **PASS** (8.21) | Re-login + alarms refetch; **no event replay** |
| Disconnect/reconnect loop | Browser | **PARTIAL** | `core.js` 3s backoff documented; explicit abort/reconnect not fully instrumented in 8.22 |
| Guaranteed delivery / replay | — | **NOT IMPLEMENTED** | Not claimed |

Telemetry ingest during 8.22 used existing `phase820_sse_sat.py` (synthetic HTTP ingest only).

---

## 3. Hero functional regression

### Live API (`scripts/phase822_hero_api_smoke.py`)

```text
devices, device_view, summary, history, unified_alarms, events,
commands_list, control_reject, stream_http → ALL PASS
```

`scripts/phase83_e2e_api.py` → **8/8 PASS**.

### Embedded browser (single session, `?v=822`)

| Route | Result | Snippet |
|-------|--------|---------|
| `#/hero` | **PASS** | devices 1, alarms 1 |
| `#/home` | **PASS** | 1 active home alert |
| `#/device/dx4laimefmzpbo6vwwvkp` | **PASS** | Phase819 Test Device, online |
| `#/hero/alarms` | **PASS** | telemetry ACKNOWLEDGED row |
| `#/hero/events` | **PASS** | event types listed |
| `#/hero/commands` | **PASS** | empty state |
| `#/hero/charts` | **PASS** | power + presets |

Prior screenshots: `phase821-hero-alarms-fixed.png`, `phase820-sse-telemetry-ui.png`, `phase819-hero-one-device.png`.

**Real Chrome:** not re-run in 8.22 (embedded evidence only).

---

## 4. Regression tests (executed)

| Command | Result |
|---------|--------|
| `node --check app/js/hero.js` `app/js/main.js` | **PASS** |
| `pytest tests/frontend/ tests/api/test_data_control.py tests/api/test_platform_stream_hero.py tests/api/test_phase7_telemetry.py tests/api/test_phase71_unified_alarms.py tests/api/test_telemetry_history_range.py` | **85 passed** (~265s) — log: `.phase85/phase822-pytest.log` |
| `pytest tests/api/test_ingest_api.py` | **8 passed** (~103s) — log: `.phase85/phase822-ingest.log` |

**Total automated:** **93 passed**. Unrun suites (e.g. full `tests/api/`, Flutter, loadtest) are **not** reported as PASS.

---

## 5. Safety constraints

All Phase 8.22 restrictions observed: no hub restart, no control enable, no DB migration, device retained, no secrets in this report, no commit/push.

---

## 6. Mock vs real coverage

| Capability | Mocked / CI | Live 8010 + fixture |
|------------|-------------|---------------------|
| Command confirmed/failed/expired | **Yes** (`test_ingest_api`) | **No** (control disabled) |
| Control rejected when disabled | **Yes** (`test_data_control`) | **Yes** (smoke probe) |
| Telemetry ingest + history | **Yes** (`test_phase7_*`) | **Yes** |
| SSE alarm bus | **Yes** (`test_platform_stream_hero`) | **Partial** (browser samples) |
| FCM push delivery | — | **NOT TESTED** |
| Android/iOS app | — | **NOT TESTED** |
| Physical relay/PLC | — | **NOT TESTED** |

---

## 7. Phase 8 acceptance recommendation

**Recommend: CONDITIONAL closure of Phase 8 (software on `.phase85`)**

**Met (software):**

- Customer Web mounts; Hero routes; fixture device; telemetry/history/alarms/events APIs; SSE `samples` in browser; global control gate; alarm list fix (8.21); automated command lifecycle in CI.

**Not met / deferred:**

1. **Live applied command lifecycle** on 8010 (requires control enable + restart — operator decision).
2. **FCM** real delivery (`HUB_FCM_SERVER_KEY`, device tokens).
3. **Flutter/Android APK** offline build (AGP cache — Phase 8.15/8.16).
4. **Real Chrome** formal sign-off (embedded browser used; operator spot-check advised).
5. **SSE** — reconnect stress and command SSE hints not fully observed live.

**Do not start Phase 9** until product owner accepts CONDITIONAL scope or completes blockers above.

---

## Final verdict

**CONDITIONAL**

A strict **PASS** would require live command **applied** lifecycle on the acceptance hub and production-adjacent mobile/FCM evidence — explicitly excluded by safety rules and prior phase gates.