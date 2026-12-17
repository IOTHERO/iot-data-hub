# Phase 8.21 — Hero alarms loading fix and SSE reconnect

**Date:** 2026-12-17  
**Hub:** `http://127.0.0.1:8010` — **not** restarted  
**Database:** `.phase85/db` unchanged  
**Device:** `E2E819-0001` / `dx4laimefmzpbo6vwwvkp` (retained)  

---

## 1. Root cause (Hero alarms spinner)

**Symptom (Phase 8.20):** `#/hero/alarms` stayed on `loading()` («در حال بارگذاری…») while `GET /api/alarms/unified` returned data and the dashboard alarm count was correct.

**Cause (frontend, not API):** `heroAlarms()` in `app/js/hero.js` registered `onHeroLive(() => draw())` but **never called `draw()` on mount**. The page only left the loading state when a live `telemetry_alarm` / related bus event arrived. Navigating directly to alarms (no prior SSE hint) left the UI stuck indefinitely.

**Contrast:** `heroEvents()` already calls `draw()` before `onHeroLive`.

Authentication, tenant context, and unified API response shape were **not** at fault (same `unifiedAlarms()` as the working dashboard).

---

## 2. Fix

**File:** `app/js/hero.js`  

**Change:** one line — `draw();` immediately before `onHeroLive(() => draw());` in `heroAlarms()`.

**Preserved:** unified alarm API contract, ack paths, error handling (`catch` → `errorText`), empty state (`hero.no_alarms`), SSE-driven refresh.

**Test guard:** `tests/frontend/test_hero_client_parity.py::test_hero_alarms_page_fetches_on_mount`.

---

## 3. Automated regression

| Suite | Result |
|-------|--------|
| `node --check app/js/hero.js` | **PASS** |
| `tests/frontend/` | **55** pass (incl. `test_hero_alarms_page_fetches_on_mount`) |
| `test_platform_stream_hero.py` + `test_phase71_unified_alarms.py` | **PASS** (with frontend run in Phase 8.21 session) |
| `tests/frontend/test_hero_client_parity.py` | **PASS** (incl. mount test) |

---

## 4. Browser evidence (embedded)

| Check | Result | Notes |
|-------|--------|-------|
| `#/hero/alarms` after fix | **PASS** | Renders telemetry alarm (`phase819`, ACTIVE → later ACKNOWLEDGED), ack button |
| Screenshot | [`evidence/phase821-hero-alarms-fixed.png`](evidence/phase821-hero-alarms-fixed.png) | `10:46:55` UTC session |
| Full page reload + re-login | **PASS** | New session; alarms list refetched via `draw()` — not stuck on loading |
| Post-reload alarm state | **PASS** | API refetch shows **ACKNOWLEDGED** row (prior ack); proves refetch not replay |
| SSE after reload | **PARTIAL** | New `live()` tap `sseStart` `2026-12-17T10:47:16.598Z`; idle window **0** frames in 3s (no replay claim) |
| Ingest `5.55 kW` @ `10:47:09Z` | **API PASS** | `scripts/phase820_sse_sat.py`; browser tap did not capture `samples` in short window |

**Layers:** UI list fix verified in browser; SSE **connection** re-established after reload via app `live()` + optional tap; **event replay not claimed**.

### Manual Chrome checklist (if embedded ≠ production)

1. Hard refresh `http://127.0.0.1:8010/app/?v=821#/hero/alarms` (signed in).
2. Confirm list loads **without** waiting for a new alarm event.
3. Reload tab; confirm list still loads and counts match `/api/alarms/unified?active_only=true`.
4. DevTools → Network: `fetch` to `/api/platform/my/stream` **200**, reconnect after tab reload.

---

## 5. Command / control gate (unchanged)

- `HUB_CONTROL_ENABLED=false` — **not** changed; hub **not** restarted.
- No control commands sent.

---

## 6. Remaining blockers

1. **Real Chrome** confirmation of alarms list (recommended; embedded **PASS** after fix).
2. **Command lifecycle** — still requires control enable + restart (Phase 8.19/8.20).
3. **FCM / APK** — out of scope.

---

## Verdict

**CONDITIONAL → upgrades Hero alarms to PASS in embedded browser**

- **PASS:** Root-cause fix, automated tests, alarms UI renders, post-reload API refetch.
- **PARTIAL:** SSE live frames after reload not captured in short observation (expected without replay).
- **BLOCKED (unchanged):** Command lifecycle.

Phase 9 not started. No commit/push.