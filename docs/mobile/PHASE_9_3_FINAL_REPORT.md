# Phase 9.3 — Web and mobile acceptance completion

**Date:** 2026-12-19  
**Planned hub:** `http://127.0.0.1:8010` — **not reachable** this session (see §Environment)  
**Fixture (when hub up):** `E2E819-0001` / `dx4laimefmzpbo6vwwvkp`  
**Safety:** No hub start/restart, no `HUB_CONTROL_ENABLED` change, no commits, no FCM send.

---

## Executive summary

| WP | Result |
|----|--------|
| WP-1 Chrome SAT (W1, W4, W5, W10, W11) | **BLOCKED** — acceptance hub offline; no extra login probes |
| WP-1 — HTTP 429 analysis | **DOCUMENTED** — throttle behaviour in code; reset on hub process restart only |
| WP-2 Android APK SAT | **BLOCKED** — no device/emulator; APK hash **verified** |
| WP-3 FCM staging | **STOPPED** — prerequisites missing (no staging Firebase / no `firebase_messaging`) |
| WP-4 Push settings parity | **DOCUMENTED** — no Web UI; **no** new UI implemented |
| WP-5 Regression | **PASS** — **94** pytest + **40** Flutter |

**Phase 9.3 verdict:** **BLOCKED** (environment) / acceptance **CONDITIONAL** overall product state unchanged.

---

## Environment (session blocker)

| Check | 2026-12-19 |
|-------|------------|
| `GET http://127.0.0.1:8010/api/health` | **FAIL** — connection refused |
| Hub start/restart | **Not performed** (phase safety rule) |
| `adb devices` | **Empty** |
| CI APK on disk | **PASS** — `.phase85/phase92-apk/app-release.apk` |

Live Customer Web SAT, SSE demos, ingest-backed W10, and APK login against 8010 **require operator to start `hub-api` on `.phase85`** without changing safety constraints — explicitly **not** done in 9.3.

---

## WP-1 — Chrome SAT completion

### HTTP 429 investigation (no weakening, no login spam)

Two independent mechanisms return **429** on login traffic:

| Mechanism | Config (defaults) | Behaviour | Reset |
|-----------|-------------------|-----------|--------|
| **Login IP throttle** | `HUB_LOGIN_IP_MAX_FAILURES=20`, `HUB_LOGIN_IP_WINDOW_S=300` | After **20 failed** logins from one client IP within **300 s**, further logins get `login_throttled` with `retry_after_s` until the oldest failure ages out of the window | In-memory per hub **process**; **clears on hub restart** |
| **Global API rate limit** | `HUB_RATE_LIMIT_PER_MIN=600` | Sliding **60 s** window per client IP on `/api/*`; `rate_limited` + `Retry-After` | Same — in-memory per process |

Source: `backend/auth.py` (`_check_throttle`, `TooManyRequests` / `login_throttled`), `backend/guards.py` (`RateLimiter`), `backend/app.py` middleware.

**Phase 9.2 cause (inferred):** Intensive SAT scripts and repeated `POST /api/auth/login` from one workstation likely hit **login IP throttle** and/or the **global** limiter — not a config bug. **Remediation:** wait for `retry_after_s` / window expiry, or **one** hub restart (clears memory counters) — restart was **disallowed** in 9.2–9.3.

**9.3 action:** **No** login requests sent (hub offline + instruction to avoid repeated login).

### Remaining checklist rows (live Chrome)

| # | Scenario | 9.3 | Class |
|---|----------|-----|-------|
| W1 | Login + refresh | Not executed (hub down) | **BLOCKED** |
| W4 | Chart preset + rendered chart | Not executed | **BLOCKED** |
| W5 | Invalid range UI | Not in Chrome; `test_hero_telemetry_range.py` **PASS** in WP-5 | **PARTIAL** |
| W10 | SSE live update | Not executed | **BLOCKED** |
| W11 | Offline recovery | Not executed | **NOT TESTED** |
| W2–W3, W6–W8 | (completed 9.1–9.2) | Carried **PASS** from prior Chrome + smoke while hub was up | **PASS** (historical) |

**New Chrome evidence (9.3):** none — hub unavailable.

---

## WP-2 — Android APK SAT

| Step | Result |
|------|--------|
| SHA-256 verify | **PASS** — `36aaa93ab899cb8ada643e0e4dec7d68d435c4d157b8afb281cfe443870cc3dc` (matches Phase 9.2) |
| Package / version | `ir.titiswitch.titiswitch` **1.0.0** (code 1) |
| `adb devices` | **Empty** |
| Install / launch / hero flows | **NOT TESTED** |

**Blocker:** No USB device or running emulator.

---

## WP-3 — FCM staging

Inspection only — **stopped** before any send.

| Prerequisite | Status |
|--------------|--------|
| Staging Firebase project + legacy server key in env | **Not present** on workstation (`.env.example` placeholders only) |
| `HUB_DATA_KEY` for sealed tokens | Required; not validated live (hub down) |
| DB migration **0026** | Assumed on `.phase85` when hub last ran; not re-verified |
| `firebase_messaging` in `mobile/pubspec.yaml` | **Absent** — only `mobile/lib/core/push.dart` stub |
| `google-services.json` (staging) | **Not in repo** |
| Test device with Play services | **None** |

**No** staging credentials configured; **no** notifications sent. Resume FCM when operator supplies staging env + Flutter FCM wiring.

---

## WP-4 — Push settings parity

| Surface | Push token | Notification **preferences** UI |
|---------|------------|----------------------------------|
| Customer Web `app/` | **No** | **No** — API exists on hub only |
| Flutter `mobile/` | `push.dart` → `PUT /api/platform/my/push-tokens` | **No** UI for `notification-preferences` |
| Backend | `backend/api/push.py` | Single preferences API (categories in `hub/storage/push.py`) |

**Product / prior phases:** Phase 8.8 marked push prefs UI **NOT TESTED**; Phase 9.2 **BLOCKED** Web UI. No new requirement discovered in codebase mandating Customer Web prefs in 9.3.

**Decision:** **Do not implement** a second preference UX in 9.3. Future work: one shared design (Web + Flutter) calling existing `GET/PUT /api/platform/my/notification-preferences` when product approves.

---

## WP-5 — Regression (executed)

| Command | Result | Log |
|---------|--------|-----|
| `node --check app/js/hero.js app/js/main.js` | **PASS** | — |
| `pytest tests/frontend/ tests/api/test_ingest_api.py tests/api/test_platform_stream_hero.py tests/api/test_data_control.py tests/api/test_push_tokens.py -q` | **94 passed** | `.phase85/phase93-regression.log` |
| `pytest tests/frontend/test_hero_telemetry_range.py tests/frontend/test_hero_client_parity.py tests/api/test_push_tokens.py -q` | **13 passed** (subset, includes W5 client logic) | — |
| `flutter test` | **40 passed** | — |

**Not run:** live `phase822_hero_api_smoke.py` (hub down).

---

## PASS / PARTIAL / BLOCKED / NOT TESTED matrix (9.3 scope)

| Item | Status |
|------|--------|
| W1 login + refresh (Chrome) | **BLOCKED** |
| W4 charts (Chrome) | **BLOCKED** |
| W5 invalid range (Chrome UI) | **PARTIAL** (pytest only) |
| W10 SSE live | **BLOCKED** |
| W11 offline | **NOT TESTED** |
| Android APK install/SAT | **BLOCKED** |
| FCM staging E2E | **BLOCKED** (prerequisites) |
| Push prefs Web UI | **NOT TESTED** / not required in 9.3 |
| Automated regression | **PASS** |

---

## Remaining acceptance blockers

1. Start acceptance **hub-api** on `.phase85` (operator action — not a code change).
2. Complete Chrome W1, W4, W5 (UI), W10, W11 in **one** SAT session with minimal logins.
3. Android device/emulator + CI APK install.
4. FCM staging project + Flutter `firebase_messaging` + env secrets.
5. Live applied commands (still needs control enable + restart — out of scope).

---

## Recommended next steps (Phase 9.4 — not started)

1. Operator starts hub on 8010; wait 5+ minutes or note hub restart clears 429 memory state once (if policy allows **one** restart for SAT only).
2. Single Chrome session: W1 → hero routes → W4/W5 → W10 (ingest alarm) → W11 (DevTools offline).
3. `adb install -r` CI APK → hero checklist on device.
4. Optional FCM staging after credentials delivered.

---

## Safety audit

Observed: no hub start/restart, no control enable, no migrations, no commits, no FCM, no APK install, no production deploy.

---

## Final verdict

**Phase 9.3:** **BLOCKED** (hub offline + no Android + no FCM staging).  
**Product (IOT HERO):** **CONDITIONAL** — unchanged from Phase 9.2; software regression green offline.