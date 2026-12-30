# Phase 9.7 — Live Customer Web and SSE acceptance testing

**Date:** 2026-12-19  
**Hub:** `http://127.0.0.1:8010` (left running; PID **27480** listener unchanged from 9.6)  
**E2E device:** `E2E819-0001` / `dx4laimefmzpbo6vwwvkp`  
**Evidence directory:** `.phase85/phase97-evidence/` (no credentials or tokens stored)

---

## Verdict: **CONDITIONAL**

Core hero flows, live API backing, **SSE `samples` after synthetic ingest**, tenant isolation, control-disabled behaviour, and **94** automated regression tests **PASS**. **CONDITIONAL** because: PNG screenshots **BLOCKED** (hidden Cursor window), invalid custom-range **error text not visible** in browser accessibility tree, **alarm acknowledge UI** not exercised, and **SSE disconnect/reconnect in the browser** not proven (API-only SSE evidence).

---

## WP1 — Environment safety

| Check | Result |
|-------|--------|
| Hub health | **PASS** — `GET /api/health` → `status: ok`, `database: true` |
| Hub PID (8010) | **PASS** — **27480** |
| `HUB_CONTROL_ENABLED` | **PASS** — **`false`** (`Settings` + startup log; unchanged) |
| E2E device present/enabled | **PASS** — SQL/API consistent |
| Hub restart | **Not performed** |
| Schema migrations | **Not run manually** |

---

## WP2 — Browser SAT (Cursor IDE browser MCP)

**Account:** disposable customer on `.phase85/db` (`e2e85@example.com` — password not recorded). **Single login** (submit once → `#/home`).

**Tooling note:** Embedded browser exposed **interactive refs** (unlike Phase 8.14/8.16 zero-ref blocker). This is **not** a substitute for operator **Chrome** sign-off, but exercises the same SPA routes.

| ID | Scenario | Result | Notes |
|----|----------|--------|-------|
| B1 | Login → session | **PASS** | `#/login` → `#/home` after one submit |
| B2 | Hero dashboard | **PASS** | `#/hero` — داشبورد IOT HERO + links |
| B3 | Home device tile | **PASS** | `#/home` — **Phase819 Test Device** visible |
| B4 | Telemetry history UI | **PASS** | `#/hero/charts` — presets, custom start/end, stale banner |
| B5 | Invalid date range UI | **PARTIAL** | End before start entered; **no** `hero.range_*` string in a11y snapshot (logic covered by pytest) |
| B6 | Unified alarms page | **PASS** | `#/hero/alarms` mounts (list rows not in a11y tree) |
| B7 | Alarm acknowledge UI | **NOT TESTED** | No ack control exposed in snapshot; no state change attempted |
| B8 | Events page | **PASS** | `#/hero/events` heading |
| B9 | Commands empty/disabled | **PASS** | `#/hero/commands` — «فرمان اخیر نیست» |
| B10 | Navigation Home / Me / Hero | **PASS** | Bottom nav + hero sub-routes |
| B11 | Reload session recovery | **PASS** | Full navigation reload `?v=97reload#/hero/charts` — **not** sent to `#/login` |
| B12 | PNG screenshots | **BLOCKED** | `browser_take_screenshot` refused (hidden IDE window) |

Observations: `.phase85/phase97-evidence/browser-observations.json`

---

## WP3 — SSE acceptance

| ID | Scenario | Result | Notes |
|----|----------|--------|-------|
| S1 | `GET /api/platform/my/stream` HTTP 200 | **PASS** | `phase822_hero_api_smoke.py` |
| S2 | Connection + live frame after ingest | **PASS** | `phase97_live_acceptance.py` — `event: samples` ~2.2 s after ingest HTTP 200 |
| S3 | Replay guarantee | **N/A** | Documented: stream is **live hints only**; missed events are **not** replayed |
| S4 | Browser EventSource / UI refresh | **NOT TESTED** | No in-browser SSE tap this session |
| S5 | Disconnect / reconnect | **NOT TESTED** | Not exercised in browser; API reader thread may timeout after first `samples` |

Evidence: `.phase85/phase97-evidence/phase97-api-sse.json`, `phase97-api-sse-run.txt`

Synthetic ingest used device secret from `.phase85/phase819-device-secret.json` (not logged).

---

## WP4 — Data and tenant isolation

| ID | Scenario | Result |
|----|----------|--------|
| T1 | Primary account sees E2E device | **PASS** — API `devices.count=1`, `has_fixture=true` |
| T2 | Secondary account device view | **PASS** — `GET .../devices/{id}/view` → **HTTP 404** (`phase819-b8c15c55@example.com`) |
| T3 | Control write probe | **PASS** — `rejected_disabled` (no hardware command) |
| T4 | Secrets in artifacts | **PASS** — evidence files omit tokens/passwords |

---

## WP5 — Automated regression (separate from browser)

| Suite | Result | Log |
|-------|--------|-----|
| `pytest` frontend + ingest + stream + data_control + push | **94 passed** | `.phase85/phase97-evidence/pytest-phase93-parity.log` |
| Focused hero/SSE subset (9 tests) | **9 passed** | `.phase85/phase97-evidence/pytest-regression.log` |

---

## Live API scripts (non-browser)

| Script | Result |
|--------|--------|
| `scripts/phase822_hero_api_smoke.py` | **PASS** (all keys including history after ingest) |
| `scripts/phase92_sat_api.py` | **PASS** — health, 1 device + fixture, push prefs 200 |
| `scripts/phase97_live_acceptance.py` | **PASS** — isolation + SSE `samples` |

Artifacts: `phase822-smoke.json`, `phase92-api.json`

---

## Restrictions compliance

No hub restart/stop, no `HUB_CONTROL_ENABLED` enable, no real device control, no primary DB restore/migrate, no FCM, no APK, no git mutations.

---

## Blockers / follow-ups

1. **Operator Chrome SAT** — optional duplicate of B1–B11 for production attestation.
2. **Screenshots** — restore Cursor window or use manual captures into `phase97-evidence/`.
3. **Alarm ack UI** — run when an active alarm row is visible or authorized ack test.
4. **Browser SSE reconnect** — use `phase820_sse_browser_hook.js` or DevTools Network with live hub.
5. **`scripts/phase97_live_acceptance.py`** — added for this phase (local helper; not committed unless requested).

---

## Hub state after Phase 9.7

| Item | Value |
|------|--------|
| URL | `http://127.0.0.1:8010` |
| Customer Web | `http://127.0.0.1:8010/app/` |
| Control | **Disabled** |
| Hub process | **Running** (authorized to remain up) |

**STOP** — Phase 9.7 complete. Do not start Phase 9.8 without separate instruction.