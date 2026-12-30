# Phase 9.7.1 — Browser evidence and acceptance closure

**Date:** 2026-12-19  
**Hub:** `http://127.0.0.1:8010` (not restarted)  
**Listener:** PID **27480** (`python.exe` → `python -m backend.server`, verified via `Get-NetTCPConnection -LocalPort 8010`)  
**Database:** `.phase85/db` (read-only API/SQL probes only; no migrations)  
**E2E device:** `E2E819-0001` / `dx4laimefmzpbo6vwwvkp`  
**Control:** `HUB_CONTROL_ENABLED=false` (unchanged)  
**Browser:** Operator-visible **Google Chrome** (Windows 11), driven via Computer Use + manual session already signed in  
**Evidence:** `.phase85/phase971-evidence/` (PNG + read-only JSON; no credentials or tokens)

---

## Verdict: **CONDITIONAL**

Phase 9.7 gaps on **real Chrome PNG evidence**, **home/hero routes**, and **session reload** are **closed**. **Alarm acknowledge through the UI** remains **BLOCKED** (no `ACTIVE` alarm). **Custom date-range error PNGs** and **in-browser SSE disconnect/reconnect** remain **PARTIAL** / **NOT TESTED** (see below). No replay support is claimed.

---

## WP1 — Environment safety

| Check | Status | Notes |
|-------|--------|-------|
| Hub health | **PASS** | `GET /api/health` → `status: ok`, `database: true`, `devices.total: 12` |
| PID on 8010 | **PASS** | **27480** |
| Hub stop/restart | **PASS** | Not performed |
| Migrations / schema | **PASS** | Not run |
| E2E fixture | **PASS** | Device visible in Chrome; API alarms for `dx4laimefmzpbo6vwwvkp` |
| `HUB_CONTROL_ENABLED` | **PASS** | Unchanged (`false`) |
| Git mutations | **PASS** | None |

---

## WP2 — Real Chrome PNG evidence

Captures are genuine full-desktop PNG exports from Chrome (WebP → PNG via `.phase85/phase971_capture.py`). Cursor IDE may appear at the edge of the frame; application content is unedited.

| ID | Scenario | Status | Artifact |
|----|----------|--------|----------|
| E1 | Home with E2E device / alarm indicator | **PASS** | `00-home-with-device-alarm.png`, `01-home-phase819-device.png` |
| E2 | Hero dashboard | **PASS** | `02-hero-dashboard.png` |
| E3 | Telemetry charts (valid 24 h preset) | **PASS** | `03-telemetry-charts-valid-range.png` |
| E4 | Unified alarms list | **PASS** | `04-alarms-list.png` |
| E5 | Device events | **PASS** | `05-events-page.png` |
| E6 | Commands (empty / no recent) | **PASS** | `06-commands-empty.png` |
| E7 | Session after reload (F5, still on `#/hero/charts`) | **PASS** | `07-session-persistence-after-f5.png` (`?v=971reload#/hero/charts`, not `#/login`) |

---

## WP3 — Alarm acknowledgement UI

| ID | Scenario | Status | Notes |
|----|----------|--------|-------|
| A1 | Locate active E2E alarm in UI | **PASS** | `#/hero/alarms` shows **telemetry** / **phase819** for `dx4laimefmzpbo6vwwvkp` |
| A2 | Acknowledge via Customer Web | **BLOCKED** | Card state **ACKNOWLEDGED**; no **Ack** control (`hero.js` renders ack only when `state === "ACTIVE"`) |
| A3 | API read-only verification | **PASS** | `api-unified-alarms.json`: `state: ACKNOWLEDGED`, `composite_id: telemetry:2`, `acknowledged_at` set |
| A4 | Platform telemetry API | **PASS** | `api-alarms-readonly.json`: alarm `id` 2 **ACKNOWLEDGED**; id 1 **RESOLVED** |
| A5 | Create new alarm for ack test | **NOT TESTED** | Not performed (would be synthetic/production-like data; not required for closure) |

**Conclusion:** Ack UI path is **not exercisable** on current data without raising a new **ACTIVE** alarm (out of scope per restrictions).

---

## WP4 — Browser SSE reconnect and refetch

| ID | Scenario | Status | Notes |
|----|----------|--------|-------|
| S1 | SSE transport | **PASS** (code + session) | `app/js/core.js` `live()` opens `GET /api/platform/my/stream` with bearer token; started once after sign-in (`main.js`) |
| S2 | Live frame after ingest (API) | **PASS** | Reference: `.phase85/phase971-evidence/phase97-api-sse-reference.json` (Phase 9.7 `event: samples` ~2 s after ingest) |
| S3 | Event replay | **N/A** | Stream is **live hints only**; missed events are **not** replayed |
| S4 | DevTools: stream request visible | **NOT TESTED** | Network panel not reliably reachable in split-screen automation (Console opened; no `stream` row capture) |
| S5 | Controlled disconnect → auto reconnect | **NOT TESTED** | Offline/throttle not applied in Chrome this session |
| S6 | UI refetch after reconnect vs replay | **NOT TESTED** | Hero handlers (`handleHeroStream`, page `onHeroLive`) refetch on live event types; not observed in browser after forced disconnect |

**Conclusion:** Behaviour matches Phase 9.7 API evidence and documented client loop (3 s backoff on error); **browser-level reconnect SAT incomplete**.

---

## WP5 — Date-range UI (Chrome)

| ID | Scenario | Status | Notes |
|----|----------|--------|-------|
| D1 | Valid preset (24 h) | **PASS** | `03-telemetry-charts-valid-range.png` |
| D2 | Custom range picker opens | **PASS** | Observed modal «بازه زمانی» with «بازه دلخواه» during session (not saved as separate PNG) |
| D3 | Invalid / reversed range | **PARTIAL** | `datetime-local` editing via automation corrupted input; **no** PNG showing `hero.range_invalid` («پایان باید بعد از شروع باشد») |
| D4 | Range &gt; 31 days | **PARTIAL** | Same automation limit; **no** PNG for `hero.range_too_long` («بازه بیش از ۳۱ روز مجاز نیست») |
| D5 | Logic parity | **PASS** | `tests/frontend/test_hero_telemetry_range.py` mirrors `validateCustomRange` in `hero_telemetry.js` |

---

## WP6 — Restrictions compliance

No hub restart, no control enable, no device commands, no `.sim/db` changes, no E2E fixture reset, no FCM, no git operations, no new alarms raised.

---

## Acceptance matrix (Phase 9.7.1 scope)

| Item | Status |
|------|--------|
| Chrome PNG — home / hero / charts / alarms / events / commands | **PASS** |
| Chrome PNG — session persistence after reload | **PASS** |
| Alarm acknowledge UI | **BLOCKED** |
| Alarm state API/DB alignment (read-only) | **PASS** |
| SSE live samples (API, non-replay) | **PASS** |
| SSE disconnect/reconnect in Chrome | **NOT TESTED** |
| Date range — valid in Chrome | **PASS** |
| Date range — invalid / &gt;31 d in Chrome | **PARTIAL** |
| Hub PID / health / control off | **PASS** |

---

## Hub state after Phase 9.7.1

| Item | Value |
|------|-------|
| URL | `http://127.0.0.1:8010` |
| PID | **27480** |
| Control | **disabled** |
| Phase 9.8 | **not started** (per stop instruction) |

---

## Follow-ups (optional, out of 9.7.1)

1. Operator manually captures `hero.range_invalid` / `hero.range_too_long` in custom mode (two PNGs).
2. Operator runs DevTools Network → `stream` → Offline → Online and notes second `stream` request (reconnect, not replay).
3. If ack UI must be proven: raise a safe **ACTIVE** test alarm on the E2E device in a controlled window, then ack once.