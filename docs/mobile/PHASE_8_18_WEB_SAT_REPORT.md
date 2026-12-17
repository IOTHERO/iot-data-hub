# Phase 8.18 — Customer Web manual SAT (execution record)

**Date:** 2026-12-17  
**Target:** `http://127.0.0.1:8010/app/?v=818#/login`  
**Hub:** port **8010** — **not** restarted  
**Database:** `.phase85/db` / `.sim/db` — **not** modified  
**Account:** Disposable customer account on `.phase85/db` (credentials **not** recorded here)  
**Prior fix:** Phase 8.17 (`hero.js` syntax + `more.js` `header` export)  
**Git:** No commit/push  

---

## Evidence layers (kept separate)

| Layer | What ran | Role in this report |
|-------|----------|---------------------|
| **A — Operator** | Peyman confirmed **real Chrome**: login + Hero routes open after 8.17 | Primary attestation for end-user browser |
| **B — Cursor embedded browser** | Authenticated SPA navigation, snapshots, screenshots, module checks | Repeatable UI evidence on same build |
| **C — Live API** | `scripts/phase83_e2e_api.py`, ad-hoc counts, stream HTTP probe | Backend contract / data shape |
| **D — Static frontend tests** | `pytest tests/frontend/` subset | Range rules, app shell rules |

No Playwright/Cypress. No device writes. No command execution to field hardware.

### API baseline (account on `.phase85/db`)

| API | Observation |
|-----|-------------|
| `GET /api/platform/my/devices` | **0** devices |
| `GET /api/platform/my/summary` | `devices: 0`, `online: 0`, `alerts: 0` |
| `GET /api/alarms/unified` (active) | **0** alarms |
| `GET /api/platform/my/events` | **0** events |
| `GET /api/platform/my/views` | **0** views |
| `GET /api/platform/my/stream` | **HTTP 200**, `Content-Type: text/event-stream` (idle stream; no events in probe window) |
| `POST /api/auth/refresh` | **PASS** (session refresh contract) |
| `scripts/phase83_e2e_api.py` | **8/8 PASS** |

Plant hub health shows other YAML devices (`devices.total: 11` on `/api/health`); they are **not** linked to this customer account — expected for an empty E2E user.

---

## Scenario results

| # | Scenario | UI (browser) | API / static | Result | Notes |
|---|----------|--------------|--------------|--------|-------|
| 1 | **Login and session handling** | Login form renders (fa); session via `app.refresh` + post-reload `#/hero/charts` **without** redirect to `#/login` | Login + `/me` **PASS** (`phase83`) | **PASS** | Operator Chrome sign-in confirmed separately. Full logout/login cycle **NOT TESTED** in automation. |
| 2 | **Customer dashboard (Hero)** | `#/hero`: stats **0 / 0 / 0**, links to alarms, events, commands, charts | Summary matches API | **PASS** | Screenshot: `docs/mobile/evidence/phase818-hero-dashboard.png` |
| 3 | **Device list and details** | `#/home`: **دستگاه‌ها** section renders; **no** device rows | Device list length **0** | **PASS** (list / empty home) · **BLOCKED** (detail) | No `device_id` to open `#/device/...` |
| 4 | **Telemetry charts and history** | `#/hero/charts`: page title + empty message **«داده‌ای در این بازه نیست»** | History API **NOT CALLED** (no device/param) | **PASS** (shell) · **BLOCKED** (history curve) | Screenshot: `docs/mobile/evidence/phase818-hero-charts-empty.png` |
| 5 | **Custom date-range validation and chart refresh** | `validateCustomRange` in browser module: invalid → `hero.range_invalid`, 32d → `hero.range_too_long`, 10d → `ok: true` | `tests/frontend/test_hero_telemetry_range.py` **PASS** | **PASS** (rules) · **NOT TESTED** (custom datetime UI + chart redraw with data) | Interactive custom range + successful history fetch needs a device/tag |
| 6 | **Unified alarms list and details** | `#/hero/alarms`: heading **هشدارها (یکپارچه)**; empty state (no rows) | Unified read **PASS**, count **0** | **PASS** (empty list) · **BLOCKED** (detail/ack UI) | Ack button only appears on **ACTIVE** rows |
| 7 | **Events list and filtering** | `#/hero/events`: **بدون رویداد** | Events list **PASS**, count **0** | **PASS** (list) · **NOT TESTED** (filtering) | Hero events view has **no filter controls** in `app/js/hero.js` |
| 8 | **Commands list and status** | `#/hero/commands`: **فرمان اخیر نیست** | Views **0** — no command rows | **PASS** (empty state) · **BLOCKED** (lifecycle rows) | No platform devices; no writes issued |
| 9 | **SSE / reconnect / UI refresh** | `live()` opens `fetch('/api/platform/my/stream')` after sign-in (code path exercised on authenticated routes) | Stream **200** `text/event-stream`; reconnect loop **3s** in `core.js` **by inspection** | **PASS** (connect) · **NOT TESTED** (live event → UI update) | No injected alarm/event to observe hero `onHeroLive` redraw |
| 10 | **Navigation Customer Web ↔ IOT HERO** | `#/me` → **سوییت IOT HERO** → `#/hero`; bottom nav **خانه** / **من**; back from hero subpages | — | **PASS** | Operator Chrome confirmed; automation matches |

---

## Failures

**None** observed for in-scope flows on this account (no console errors captured during embedded pass; operator reported clean Chrome after 8.17).

---

## Browser artifacts

| File | Description |
|------|-------------|
| `docs/mobile/evidence/phase818-hero-dashboard.png` | Hero dashboard with zeroed stats and module links |
| `docs/mobile/evidence/phase818-hero-charts-empty.png` | Telemetry history empty state |

---

## Remaining acceptance blockers (post–8.18)

1. **Platform device on test account** — required for device detail, telemetry history chart with points, command lifecycle UI, alarm ack, and SSE-driven hero refresh.
2. **Events “filtering”** — not implemented on Hero events page; out of scope unless product adds filters.
3. **Flutter / APK / device / FCM** — unchanged from Phase 8.16 (outside this Web SAT).
4. **Optional:** explicit Chrome DevTools network capture archived per run (not stored in repo).

---

## Verdict

**CONDITIONAL**

- **PASS** for Customer Web **shell**, **authentication persistence**, **IOT HERO routing**, **empty-state** alarms/events/commands/charts, **API parity** (`phase83`), and **range validation logic**.
- **BLOCKED** for data-rich paths that require at least one **platform** device on the customer account.
- **NOT TESTED** for live-stream-driven UI updates and Hero events filtering.

Customer Web is **accepted for empty-account commissioning** on `8010`; **not** closed for full industrial device workflows until blocker **#1** is cleared.

Phase 9 not started.