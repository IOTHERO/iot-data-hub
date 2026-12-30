# Phase 9.2 — Customer acceptance completion and mobile delivery

**Date:** 2026-12-17  
**Hub:** `http://127.0.0.1:8010` — **not** restarted; `HUB_CONTROL_ENABLED=false` — **unchanged**  
**Fixture:** `E2E819-0001` / `dx4laimefmzpbo6vwwvkp`  

---

## Executive summary

| Work package | Verdict |
|--------------|---------|
| WP-1 Chrome SAT completion | **PARTIAL** — additional real Chrome evidence; API login **rate-limited** during session |
| WP-2 CI APK delivery | **PASS** — artifact downloaded and verified; **no** Android device attached |
| WP-3 FCM staging readiness | **DOCUMENTED** — code/tests ready; production send **not** performed |
| WP-4 Regression | **PASS** — **94** pytest + **40** Flutter |

**Phase 9.2 verdict:** **CONDITIONAL** — mobile APK obtainable from CI; Chrome SAT improved but not 100%; live push/control acceptance still open.

---

## WP-1 — Chrome manual SAT (complete matrix)

**Browser:** Google Chrome (desktop). **Not** Cursor embedded browser.

### Pre-checks

| Check | Result |
|-------|--------|
| `GET /api/health` | **PASS** (`status: ok`, earlier in session) |
| Fixture on hub | **PASS** (`phase822_hero_api_smoke.py` all **PASS** before rate limit) |

### Checklist (`PHASE_8_15_WEB_MANUAL_SAT.md`)

| # | Scenario | Phase 9.2 result | Class |
|---|----------|------------------|-------|
| W1 | Login → refresh persistence | Login UI verified at `#/login?v=92sat` with fixture email field; full sign-in + hard refresh **not** completed (API `POST /api/auth/login` → **429** during 9.2 probes) | **PARTIAL** |
| W2 | IOT HERO dashboard | `#/hero` loaded in Chrome (1 device, 1 alarm — same as 9.1); tabs opened `v=91` | **PASS** |
| W3 | Devices vs API | Smoke `devices` **PASS**; dashboard count consistent | **PASS** |
| W4 | Charts preset range | `#/hero/charts` opened in Chrome (`v=91`); dedicated chart screenshot **not** captured this session | **PARTIAL** |
| W5 | Invalid / >31-day range | Chrome UI **not** exercised; client validation **PASS** in `tests/frontend/test_hero_telemetry_range.py` | **PARTIAL** |
| W6 | Unified alarms | `#/hero/alarms` tab opened; smoke `unified_alarms` **PASS** | **PASS** |
| W7 | Events | `#/hero/events` tab opened; smoke `events` **PASS** | **PASS** |
| W8 | Command center | Commands page with empty state; smoke `commands_list` **PASS** | **PASS** |
| W9 | Notification preferences UI | **No** Customer Web screen for `notification-preferences`; Flutter has push **token** API only (no prefs UI). Live API check **blocked** by login **429**; CI `test_push_tokens.py` **PASS** | **BLOCKED** (UI) / **PASS** (API via pytest) |
| W10 | SSE / alarm refetch live | Not re-run (login rate limit; no new ingest probe). Command SSE refetch shipped in 9.1 | **PARTIAL** |
| W11 | Offline / airplane | DevTools offline not executed | **NOT TESTED** |
| — | Device detail | `#/device/dx4laimefmzpbo6vwwvkp` opened in Chrome; smoke `device_view` **PASS**; no dedicated screenshot | **PARTIAL** |
| — | Navigation | Bottom nav + hero sub-routes exercised across Chrome tabs | **PASS** |

### Chrome evidence (9.2)

| File | Description |
|------|-------------|
| `docs/mobile/evidence/phase92-chrome-login-incognito.webp` | Incognito `#/login` (clean session) |
| `docs/mobile/evidence/phase92-chrome-login-v92sat.webp` | Login form with fixture email |
| `docs/mobile/evidence/phase92-chrome-commands-current.webp` | `#/hero/commands` empty state |

Phase 9.1 evidence (`phase91-chrome-*.webp`) remains valid supplementary history; 9.2 rows above cite **9.2** files where listed.

### Blocker note

Repeated API login attempts during SAT triggered **HTTP 429** on `POST /api/auth/login`. Wait or operator reset of rate limits before re-running `phase92_sat_api.py` or full W1/W9 live API checks.

---

## WP-2 — CI APK delivery

### Workflow

| Item | Value |
|------|--------|
| Workflow | `.github/workflows/mobile.yml` |
| Latest **success** | Run **49998499468** (`workflow_dispatch`, 2026-12-17T07:11:44Z) |
| Commit | `9567c611389064c1dadfd87a9185257eec58b111` |
| Flutter (CI) | **3.47.9** |
| Artifact name | `titiswitch-flutter-apk` |

### Retrieved artifact (this workstation)

| Property | Value |
|----------|--------|
| Path | `.phase85/phase92-apk/app-release.apk` |
| Size | **79,050,198** bytes (~75.4 MiB) |
| SHA-256 | `36aaa93ab899cb8ada643e0e4dec7d68d435c4d157b8afb281cfe443870cc3dc` |
| Package | `ir.titiswitch.titiswitch` |
| versionName | **1.0.0** |
| versionCode | **1** |
| Label | **TiTiSwitch** |
| Permissions (sample) | `INTERNET`, `POST_NOTIFICATIONS`, `CAMERA`, location, multicast |

### Android device

| Check | Result |
|-------|--------|
| `adb devices` | **Empty** — **NOT TESTED** install/launch |
| Local `flutter build apk --debug` | Still **FAIL** (AGP 9.1.0; unchanged from 9.1) |

**APK delivery status:** **PASS** (artifact on disk from CI). **Device SAT:** **NOT TESTED**.

---

## WP-3 — FCM staging readiness (no production send)

### Implementation inventory

| Layer | Location | Notes |
|-------|----------|--------|
| Token register/list/delete | `backend/api/push.py` | AES-GCM sealed storage via `HUB_DATA_KEY` |
| Preferences | `GET/PUT /api/platform/my/notification-preferences` | Categories in `hub/storage/push.py` |
| Delivery worker | `backend/push_delivery.py` | `FcmLegacyPushProvider` when `HUB_FCM_SERVER_KEY` set; else `NullPushProvider` |
| Flutter registration | `mobile/lib/core/push.dart` | `PUT /api/platform/my/push-tokens`; **no** `firebase_messaging` in `pubspec.yaml` yet |
| Customer Web | — | **No** push token or prefs UI |
| Logs | `hub.storage.push` delivery rows; `log.warning` on skip/failure |

### Default categories

`telemetry_alarm`, `platform_event`, `plant_alarm`, `command`, `security` (defaults in `DEFAULT_PUSH_PREFERENCES`).

### Automated tests (executed in WP-4)

`tests/api/test_push_tokens.py` — register, prefs, cross-user, mock delivery — **included in 94 pytest PASS**.

### Prerequisites for safe **staging** FCM test (not performed)

| Requirement | Status |
|-------------|--------|
| Hub DB migration **0026** applied | Required on target DB (`.phase85` assumed applied post-8.11) |
| `HUB_DATA_KEY` (32-byte) in env | Required for token storage |
| `HUB_FCM_SERVER_KEY` — **Firebase legacy server key** for a **staging** Firebase project | **Not set** in acceptance env (`.env.example` placeholder only) |
| Flutter app with FCM SDK + `google-services.json` (staging) | **Not wired** in repo (`push.dart` documents future `firebase_messaging`) |
| Physical device or emulator with Google Play services | **None** connected |
| Operator approval to send **test** notifications only | **Not requested** |

**FCM staging readiness:** **CONDITIONAL** — backend and tests ready; client FCM wiring and staging credentials **missing**. **No** real push sent in 9.2.

---

## WP-4 — Regression

| Command | Result | Log |
|---------|--------|-----|
| `pytest tests/frontend/ tests/api/test_ingest_api.py tests/api/test_platform_stream_hero.py tests/api/test_data_control.py tests/api/test_push_tokens.py -q` | **94 passed** (~179s) | `.phase85/phase92-regression.log` |
| `flutter test` (mobile/) | **40 passed** | (same as 9.1 run) |
| `phase822_hero_api_smoke.py` (early 9.2, before 429) | **all PASS** | stdout in 9.1/9.2 session |

**Not run:** full `tests/api/`, `flutter analyze` / `mobile.yml` locally, `hub-loadtest`.

---

## Remaining acceptance blockers

1. **Live applied commands** on 8010 (`HUB_CONTROL_ENABLED` + restart) — operator authorization.
2. **Chrome SAT** W5/W11 and W1 refresh; chart/device screenshots; W10 live SSE demo.
3. **API rate limit** cooldown after intensive SAT logins.
4. **ADB device** install/launch SAT for CI APK.
5. **FCM staging** project + Flutter FCM + one test device.
6. **Customer Web** push preferences UI (optional product scope).

---

## Recommended Phase 9.3 scope (await authorization)

1. **Device SAT:** `adb install` CI APK → smoke login against 8010 → hero F1–F6 checklist (`PHASE_8_14_FLUTTER_ANDROID_SAT.md`).
2. **Chrome SAT closure:** single session after rate-limit reset — W1 refresh, W4/W5 charts, W11 offline, W10 ingest alarm with hero alarms tab open.
3. **FCM staging:** staging Firebase + env vars on **non-production** hub; one manual notification; no production key.
4. **Optional:** isolated control SAT (9.0 WP-1) if operator approves hub restart + control enable.

**Do not start 9.3 without explicit approval.**

---

## Safety audit

Observed: no hub restart, no control enable, no migrations, no commits, no FCM send, no APK install (no device), no production deploy.

---

## Final verdict

**CONDITIONAL**