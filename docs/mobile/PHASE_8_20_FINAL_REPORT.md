# Phase 8.20 — Live SSE-to-Customer-UI acceptance

**Date:** 2026-12-17 (local, UTC+3:30)  
**Hub:** `http://127.0.0.1:8010` — **not** restarted  
**Database:** **`.phase85/db`** (schema unchanged)  
**Test device:** `E2E819-0001` / `dx4laimefmzpbo6vwwvkp` (unchanged; not released)  
**Secrets:** not recorded in this report  

---

## Environment safety

| Rule | Status |
|------|--------|
| Hub 8010 running | Yes |
| `.phase85/db` only | Yes |
| `.sim/db` | Untouched |
| No hub restart | Yes |
| No migrations / schema edits | Yes |
| No device recreate | Yes |
| No control enablement | Yes |

---

## Method

1. **Browser:** Customer Web with authenticated session; secondary `live()` tap on `window.__phase820.events` (same `/api/platform/my/stream` as `app/js/core.js`).
2. **Stimulus:** `scripts/phase820_sse_sat.py` → synthetic `POST /ingest/v1/devices/dx4laimefmzpbo6vwwvkp/telemetry` (power values only).
3. **Evidence:** UTC timestamps in `.phase85/phase820-actions.jsonl`, `.phase85/phase820-sse-events-excerpt.json`, screenshots under `docs/mobile/evidence/`.

Layers are reported separately: **SSE frame in browser**, **API refetch**, **visible UI**.

---

## Scenario results

| # | Scenario | SSE connection | Event in browser | API / refetch | UI update | Result |
|---|----------|----------------|------------------|---------------|-----------|--------|
| 1 | Authenticated stream | Tap started `2026-12-17T10:35:15.879Z` | — | — | — | **PASS** |
| 2 | Initial stream behaviour | Frames received (incl. bulk `samples` on subscribe) | 8+ events | — | — | **PASS** |
| 3 | Synthetic telemetry | — | Ingest `10:36:33.510Z` **200** | View `power=7.77` | — | **PASS** |
| 4 | Telemetry event in browser | — | `samples` @ `10:36:35.568Z`, `power: 7.77` | — | — | **PASS** |
| 5 | Telemetry UI refresh | Main `live()` → `state.onLive` → device page redraw | Same frame | `GET .../view` shows 7.77 | Chart **~7.8 kW** ([`phase820-sse-telemetry-ui.png`](evidence/phase820-sse-telemetry-ui.png)) | **PASS** |
| 6 | Synthetic alarm | Ingest 9.25 kW @ `10:37:52Z` | `telemetry_alarm` `created` @ `10:36:35.599Z` (from prior over-threshold sample) | Unified API **1** active | Hero dashboard **1** active alarm ([`phase820-hero-alarm-count.png`](evidence/phase820-hero-alarm-count.png)) | **PASS** (count); see row 7 |
| 7 | Alarm list UI (`#/hero/alarms`) | `telemetry_alarm` received | `onHeroLive` → `draw()` refetch per `hero.js` | `GET /api/alarms/unified` **1** row when called from module | Page stuck **«در حال بارگذاری…»** in embedded browser | **FAIL** (list view); dashboard stat **PASS** |
| 8 | Disconnect / reconnect | `core.js` reconnect ~3s (documented) | Tap `reconnect()` attempted; state lost after full reload | — | — | **NOT TESTED** (embedded session); code path documented |
| 9 | Post-reconnect reconciliation | Ingest 4.44 kW @ `10:40:38Z` | Not re-captured after reload | Device remains online | — | **NOT TESTED** in browser tap |
| 10 | Duplicates / errors | No duplicate `telemetry_alarm` storms in tap log | No new critical JS errors captured | — | — | **PASS** (limited observation) |

**Note:** Hero **dashboard** loads summary once on paint (not subscribed to `onHeroLive`); alarm **count** on `#/hero` reflects API state after navigation, not a live SSE-driven increment witnessed in one session.

---

## Command lifecycle gate (no enablement)

| Requirement | Current state |
|-------------|----------------|
| `HUB_CONTROL_ENABLED` | **`false`** on 8010 (`.phase85/e2e.env` has no override; default per `.env.example`) |
| Probe `POST /api/control/write` | **200** with `result: rejected_disabled`, message cites `HUB_CONTROL_ENABLED` @ `10:36:39Z` |
| To test lifecycle later | Set `HUB_CONTROL_ENABLED=true` in env, **restart hub-api** (explicit approval), RBAC + tag `read_write`, run `NativeDeviceSim` HTTP — **not claimed PASS in any phase** |

No control commands were sent for execution; probe only.

---

## Regression (automated, not browser)

| Suite | Result |
|-------|--------|
| `tests/api/test_platform_stream_hero.py`, `test_phase7_telemetry.py`, `tests/frontend/` | **60 passed** |

---

## Device retention

Fixture device **kept** for later phases. Cleanup unchanged from Phase 8.19 (`release` / restore backup).

---

## Blockers / next authorization

1. **Hero alarms list** stuck loading in Cursor embedded browser — re-verify in **real Chrome**; if reproducible, debug `heroAlarms()` / `unifiedAlarms()` on `#/hero/alarms`.
2. **Command lifecycle** — requires **`HUB_CONTROL_ENABLED=true` + hub restart** (explicit user approval).
3. **SSE reconnect SAT** — repeat with stable tap across `reconnect()` + ingest without full page reload.

---

## Verdict

**CONDITIONAL**

- **PASS (evidenced):** Browser SSE `samples` with correct telemetry; device **Values** chart UI update; browser `telemetry_alarm`; hero dashboard active-alarm count; ingest/API chain.
- **FAIL:** `#/hero/alarms` list UI in embedded browser (spinner).
- **NOT TESTED:** Full disconnect/reconnect + post-reconnect UI in browser.

Phase 9 not started. No commit/push.