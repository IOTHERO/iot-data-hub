# Phase 9.1 — Hero command UX and isolated acceptance SAT

**Date:** 2026-12-17  
**Hub:** `http://127.0.0.1:8010` — **not** restarted; `HUB_CONTROL_ENABLED=false` — **unchanged**  
**Fixture device:** `E2E819-0001` / `dx4laimefmzpbo6vwwvkp` (retained)  
**Browser SAT:** **Google Chrome** (desktop), not Cursor embedded browser  

---

## Executive summary

| Work package | Result |
|--------------|--------|
| WP-1 Web command SSE + lifecycle cleanup | **PASS** — implemented and tested |
| WP-2 Chrome manual SAT | **CONDITIONAL** — core hero routes exercised in Chrome; some checklist rows partial/not run |
| WP-3 Isolated command lifecycle | **PASS** (isolated CI) — full applied lifecycle in `test_ingest_api`; live hub remains gated |
| WP-4 APK build investigation | **DOCUMENTED** — local build **FAIL**; CI `mobile.yml` is supported route |

**Phase 9.1 verdict:** **CONDITIONAL** — WP-1 and isolated command proof complete; live hub control SAT and full manual checklist still blocked by policy; APK remains CI/network dependent.

---

## WP-1 — Web command SSE integration

### Implementation

| File | Change |
|------|--------|
| `app/js/hero.js` | `heroCommands()` refactored to `draw()` on mount + `onHeroLive(() => draw())`; coalesces overlapping fetches (`inflight` / `pending`); `page.cleanup` unsubscribes SSE listener |
| `app/js/main.js` | Hero route assigns `state.cleanup` from `page.cleanup` (same pattern as `alerts`) |

Behavior matches `heroAlarms()` / `heroEvents()`: initial REST load, refetch when `handleHeroStream` receives `command` (already in watch list). No API or auth changes.

### Tests added

- `test_hero_commands_page_subscribes_to_stream_and_unsubscribes`
- `test_handle_hero_stream_includes_command_hint`

---

## WP-2 — Chrome manual SAT

**Checklist source:** `PHASE_8_15_WEB_MANUAL_SAT.md`  
**Account:** `HUB_USER` / `HUB_PASSWORD` from environment (not recorded here)  
**Health:** `GET /api/health` → `status: ok`  

| # | Scenario | Chrome / API result | Status |
|---|----------|---------------------|--------|
| W1 | Login + refresh | Session already active in Chrome when SAT started; full re-login + hard refresh **not** re-executed | **PARTIAL** |
| W2 | IOT HERO dashboard `#/hero` | Dashboard rendered: 1 device, 1 active alarm (Persian UI) | **PASS** |
| W3 | Devices vs API | Dashboard count aligned; `phase822_hero_api_smoke.py` `devices` **PASS** | **PASS** |
| W4 | Telemetry chart preset range | `#/hero/charts` opened in Chrome; visual capture limited; API `history` **PASS** (≥1 point) | **PARTIAL** |
| W5 | Invalid / >31-day range | UI error path **not** exercised in Chrome this session | **NOT TESTED** |
| W6 | Unified alarms | `#/hero/alarms` tab opened; API `unified_alarms` **PASS** | **PASS** |
| W7 | Events | `#/hero/events` tab opened; API `events` **PASS** | **PASS** |
| W8 | Command center | `#/hero/commands` — empty state «فرمان اخیر نیست» (control off / no rows); API `commands_list` **PASS** | **PASS** |
| W9 | Notification preferences | Not navigated in Me/settings | **NOT TESTED** |
| W10 | SSE / alarm refetch | Not instrumented live in Chrome; WP-1 adds command SSE refetch | **PARTIAL** |
| W11 | Offline shell | Not executed | **NOT TESTED** |
| — | Device detail `#/device/dx4laimefmzpbo6vwwvkp` | Tab opened in Chrome; API `device_view` **PASS** | **PARTIAL** (no dedicated screenshot) |

### Evidence (real Chrome)

| File | Content |
|------|---------|
| `docs/mobile/evidence/phase91-chrome-commands.webp` | Command center empty state |
| `docs/mobile/evidence/phase91-chrome-home.webp` | Signed-in home (captured during SAT) |

Prior Phase 8 screenshots remain valid for regression comparison but are **not** claimed as Phase 9.1 Chrome evidence.

### Live API correlation

`scripts/phase822_hero_api_smoke.py` (8010): **all PASS** — devices, device_view, summary, history, unified_alarms, events, commands_list, control_reject (`rejected_disabled`), stream_http.

---

## WP-3 — Isolated command lifecycle assessment

### Live acceptance hub (8010)

| Constraint | Status |
|------------|--------|
| `HUB_CONTROL_ENABLED=false` | **Kept** |
| Hub restart | **Not done** |
| Real device writes | **Not done** — smoke probe still `rejected_disabled` |

**Conclusion:** A complete **applied** lifecycle on the live acceptance hub **cannot** be validated without operator approval to enable control and restart — **explicitly out of scope** for this phase.

### Isolated environment (pytest + `NativeDeviceSim`)

| Asset | Role |
|-------|------|
| `simulators/native_device.py` | HTTP/TCP/MQTT device sim; accepts commands, confirms/fails/expires |
| `tests/api/test_ingest_api.py` | End-to-end: manufacture → claim → `POST /api/control/write` → `applied` → `confirmed` / `failed` / `expired` |

**Executed in 9.1:** `pytest tests/api/test_ingest_api.py` (included in API regression batch below) — **8 passed** in module; full lifecycle covered in `test_http_device_and_command_life` and transport variants.

**Verdict:** **PASS** for isolated software lifecycle without field hardware or live hub control enable.

---

## WP-4 — APK build investigation

| Route | Result | Notes |
|-------|--------|-------|
| **GitHub Actions** `.github/workflows/mobile.yml` | **Supported** | Ubuntu, Flutter **3.47.9**, `flutter pub get` (reachable pub.dev), analyze, test, `flutter build apk --release`, artifact `titiswitch-flutter-apk` |
| **Local workstation** `flutter build apk --debug` | **FAIL** | AGP plugin `com.android.application:9.1.0` not resolved from Google/Maven (same as Phase 8.15/8.16) |
| **Local** `flutter test` | **PASS** (40) | Flutter 3.50, offline pub cache |
| **Policy** | No mirrors, no TLS bypass, no dependency bumps for network workaround | Per phase safety rules |

**Recommendation:** Treat **CI workflow_dispatch / push to `platform`** as the authoritative APK producer; download artifact for device SAT. Restore local builds only after org network access to Google Maven and pub.dev (or approved corporate mirror documented by ops).

---

## Regression tests (executed)

| Command | Result | Log |
|---------|--------|-----|
| `node --check app/js/hero.js` | **PASS** | — |
| `node --check app/js/main.js` | **PASS** | — |
| `pytest tests/frontend/` | **57 passed** (~4s) | `.phase85/phase91-regression.log` |
| `pytest tests/api/test_ingest_api.py tests/api/test_platform_stream_hero.py tests/api/test_data_control.py` | **31 passed** (~178s) | `.phase85/phase91-api-regression.log` |
| `flutter test` (mobile/) | **40 passed** (~37s) | `.phase85/phase90-flutter-test.log` (re-run same result in 9.1) |

**Not executed in 9.1:** full `tests/api/` suite, `hub-loadtest`, device/emulator SAT, live control enable.

---

## Unresolved blockers (unchanged)

1. Live hub **applied** command lifecycle (requires `HUB_CONTROL_ENABLED=true` + restart — operator decision).
2. FCM production/staging delivery.
3. Local APK without CI artifact.
4. Chrome SAT rows W1, W4–W5, W9–W11 incomplete.
5. Flutter hero commands screen still **poll-only** (optional 9.2 parity).

---

## Security / safety audit

All Phase 9.1 constraints observed: no migrations, no hub restart, no control enable, no production deploy, no commits, unrelated dirty tree preserved.

---

## Final verdict

**CONDITIONAL**

- **Done:** Command SSE refetch on web + unsubscribe on navigation; regression green; isolated NativeDeviceSim lifecycle proven; Chrome spot-check on hero surfaces; APK path documented.
- **Not done:** Strict Phase 8 **PASS** (live control, FCM, full manual SAT, APK on this PC).

**Stop** — await explicit authorization before Phase 9.2 (e.g. live control SAT, Flutter command SSE, FCM staging, or CI APK device run).