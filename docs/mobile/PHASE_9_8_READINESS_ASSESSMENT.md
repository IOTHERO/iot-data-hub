# Phase 9.8 — Android and push acceptance readiness

**Date:** 2026-12-19  
**Type:** Preparation and assessment only (no APK install, no FCM send, no config changes)  
**Hub:** `http://127.0.0.1:8010` — PID **27480** (verified)  
**Database:** `.phase85/db` (not modified)  
**Prior art:** Phase 9.7.1 Customer Web evidence **CONDITIONAL**; Phase 9.2 APK/FCM inventory **CONDITIONAL**

---

## Verdict: **BLOCKED** for end-to-end Android SAT and live push acceptance

**PASS:** CI APK on disk matches Phase 9.2 hash; metadata aligned; no newer `mobile/` commit since CI build; hub push APIs and tests exist.  
**BLOCKED:** No Android device/emulator; no FCM client wiring or Firebase project files; hub `HUB_FCM_SERVER_KEY` / `HUB_DATA_KEY` unset in this environment.  
**Recommended next phase:** **9.9** — operator-authorized device SAT (install + hero smoke) and optional **staging** FCM E2E (credentials + `firebase_messaging` + one test device; still no production send).

Evidence: `.phase85/phase98-evidence/verification.txt`

---

## WP1 — Android build artifact

| Check | Status | Evidence |
|-------|--------|----------|
| Locate release APK | **PASS** | `.phase85/phase92-apk/app-release.apk` |
| Size | **PASS** | **79,050,198** bytes (~75.4 MiB) |
| SHA-256 vs Phase 9.2 | **PASS** | `36aaa93ab899cb8ada643e0e4dec7d68d435c4d157b8afb281cfe443870cc3dc` (matches `PHASE_9_2_FINAL_REPORT.md`) |
| Package name | **PASS** | `ir.titiswitch.titiswitch` (`aapt dump badging`) |
| versionName / versionCode | **PASS** | **1.0.0** / **1** (matches `mobile/pubspec.yaml` `1.0.0+1`) |
| Signing certificate | **PARTIAL** | **Android Debug** (`CN=Android Debug, O=Android`); cert SHA-256 `7d0140e7a7bc178280bc3cd44d688ed1147eb384e0339548eeacc51b3f198738` — CI built **without** `ANDROID_KEYSTORE_*` secrets (`mobile.yml` lines 38–48) |
| Build metadata (CI) | **PASS** | Workflow **49998499468** (`workflow_dispatch`, 2026-12-17T07:11:44Z); commit **`9567c611389064c1dadfd87a9185257eec58b111`**; Flutter **3.47.9**; artifact `titiswitch-flutter-apk` |
| Newer authoritative CI artifact | **PASS** | `gh run list --workflow=mobile.yml --limit 5` — **no** successful run after **49998499468**; `git diff 9567c611..HEAD -- mobile/` is **empty** — on-disk APK remains authoritative for current `mobile/` |
| Local rebuild | **NOT TESTED** | Not required; prior reports note local `flutter build apk` pain (AGP); avoided per restrictions |

**WP1 summary:** Artifact integrity **PASS**; **production release signing FAIL** for Play/production update chains (debug-signed release APK is acceptable for lab SAT only).

---

## WP2 — Android device availability

| Check | Status | Notes |
|-------|--------|-------|
| Android SDK | **PASS** | `ANDROID_HOME=D:\Android\Sdk` |
| ADB on PATH | **PARTIAL** | Not on PATH; **`D:\Android\Sdk\platform-tools\adb.exe`** present (v1.0.41) |
| Connected devices | **BLOCKED** | `adb devices -l` → **empty** |
| Emulator / AVD | **BLOCKED** | `emulator.exe` not present under SDK (no AVD list) |
| APK install / runtime SAT | **BLOCKED** | No device; install **not authorized** this phase |
| Model / Android version | **NOT TESTED** | N/A |

**Authorization required for 9.9:** USB debugging device or emulator with Google Play services; explicit **`adb install`** approval.

---

## WP3 — Firebase / FCM readiness

| Item | Status | Location / notes |
|------|--------|------------------|
| `firebase_messaging` in Flutter | **BLOCKED** | **Absent** from `mobile/pubspec.yaml` |
| `google-services.json` | **BLOCKED** | **Not** in repo (glob search **0** files); no Gradle `google-services` plugin references |
| Firebase project identity (client) | **BLOCKED** | Not configured in tree |
| Flutter push client code | **PARTIAL** | `mobile/lib/core/push.dart` — `PUT /api/platform/my/push-tokens`, `syncStored` on login (`app_state.dart`); expects future FCM token |
| `flutter_local_notifications` | **PASS** | In `pubspec.yaml` (local alarms; not FCM) |
| Hub token API | **PASS** | `backend/api/push.py` — register/list/delete; prefs; delivery log |
| Hub FCM provider | **PARTIAL** | `backend/push_delivery.py` — `FcmLegacyPushProvider` when `HUB_FCM_SERVER_KEY` set; else `NullPushProvider` (logged skips) |
| `HUB_FCM_SERVER_KEY` (env) | **BLOCKED** | **Unset** on this workstation (`.env.example` placeholder only) |
| `HUB_DATA_KEY` (env) | **BLOCKED** | **Unset** — required to seal tokens (`push.py` → `push_not_configured` without it) |
| DB migration 0026 (push tables) | **PASS** | Applied on `.phase85/db` (Phase 9.5) |
| Automated API tests | **PASS** | `tests/api/test_push_tokens.py` (register, prefs, cross-user 404, mock delivery) in **94** pytest suite |
| Real FCM send | **NOT TESTED** | Forbidden this phase |

**Staging prerequisites (do not invent):**

1. Staging Firebase project + **legacy server key** (or migrate hub to HTTP v1 — out of scope here) in env as `HUB_FCM_SERVER_KEY`.  
2. **`HUB_DATA_KEY`** (32-byte) on hub process.  
3. **`google-services.json`** (staging) + `firebase_messaging` + Android Gradle wiring in `mobile/`.  
4. Physical device/emulator with Play services to obtain an FCM registration token.  
5. Operator approval for **one** test notification to a test account (not production users).

**Customer Web:** **BLOCKED** for push — no token registration or notification-preferences UI in `app/` (inbox notifications only via `/api/platform/my/notifications`).

---

## WP4 — Web / Flutter functional parity (IOT HERO)

Assessment is **code/API contract** review; runtime Flutter SAT **NOT TESTED** (no device).

| Feature | Customer Web (`app/js/hero*`) | Flutter (`mobile/lib/hero/`) | Parity |
|---------|------------------------------|------------------------------|--------|
| Hero dashboard | `hero.js` stats + links | `dashboard_screen.dart` + `HeroApi.summary()` | **PASS** |
| Device list / details | `#/home`, `#/device/...` (broader product) | `home.dart`, `device.dart` (same API family) | **PASS** (hero scope); web has richer device UX |
| Telemetry history / charts | `hero_telemetry.js` | `telemetry_chart_screen.dart` + `telemetry_range.dart` | **PASS** — shared 31-day cap (`heroMaxCustomRange` / `MAX_CUSTOM_MS`) |
| Unified alarms list | `hero.js` alarms route | `alarms_screen.dart` | **PASS** |
| Alarm acknowledge | Active **ACTIVE** telemetry/plant only | Same rule (`alarms_screen.dart`) | **PASS** (both **BLOCKED** on current data per 9.7.1) |
| Events | `hero.js` events | `events_screen.dart` | **PASS** |
| Commands | `hero.js` commands | `commands_screen.dart` | **PASS** |
| Live stream (SSE) | `core.js` `live()` → hero bus | `core/live.dart` → `HeroLiveBus` | **PASS** pattern; browser reconnect SAT **NOT TESTED** (9.7.1) |
| Hero onboarding | Web entry via `#/hero` | `onboarding_screen.dart` + `hero_onboarding_done` flag | **PARTIAL** — Flutter-only first-run UX |
| Alarms filter `active_only` | Web unified query | Flutter `FilterChip` on alarms screen | **PARTIAL** — Flutter exposes toggle; web uses default unified params |
| Push registration UI | None | None (only `PushRegistration` API helper) | **PASS** (both lack product UI) |
| Push preferences UI | None | None | **PASS** (both lack UI; APIs exist server-side) |
| Push delivery log UI | None | None | **PASS** (API `GET /api/platform/my/push-deliveries` only) |
| Registration status display | N/A | N/A | **NOT TESTED** |

**API mismatches:** None identified for hero paths; Flutter `HeroApi` uses same unified alarms, platform events, telemetry history, and acknowledge routes as web.

---

## WP5 — Security and readiness

| Topic | Status | Findings |
|-------|--------|----------|
| Token storage (server) | **PASS** | Tokens AES-GCM sealed; API returns metadata only (no raw token) |
| Tenant ownership | **PASS** | `require("self")` on push routes; cross-user revoke → **404** (tested) |
| Push preferences auth | **PASS** | Same principal scope; unknown category keys rejected |
| Delivery-log privacy | **PASS** | `delivery_log` returns category, status, attempt, error, timestamp — **no** sealed token or provider secrets |
| Disabled provider | **PASS** | `NullPushProvider` when no `HUB_FCM_SERVER_KEY`; deliveries recorded as skipped/failed in tests |
| Token invalidation | **PASS** | FCM `InvalidRegistration` / `NotRegistered` → `mark_token_invalid` |
| Client token storage | **PARTIAL** | `push_token` in **SharedPreferences** (`Store.set`), not secure storage — should move to `setSecret` before production FCM |
| Refresh token storage | **PASS** | `flutter_secure_storage` for secrets (`store.dart`) |
| Retry / backoff (stream) | **PASS** | Web `live()` 3 s reconnect loop; Flutter `Live` equivalent in `core/live.dart` |
| Rate limits (login) | **PARTIAL** | Documented **429** risk during SAT (Phase 9.2); avoid login spam on device SAT |

---

## Blockers and required authorizations

| Blocker | Severity | Unblock |
|---------|----------|---------|
| No ADB device/emulator | **BLOCKED** | Attach device or install emulator; add `adb` to PATH optional |
| Debug-signed CI APK | **PARTIAL** | For Play/production: configure `ANDROID_KEYSTORE_*` in GitHub Actions and rebuild |
| No FCM SDK / `google-services.json` | **BLOCKED** | Product + DevOps supply staging Firebase; implement `firebase_messaging` |
| `HUB_FCM_SERVER_KEY` unset | **BLOCKED** | Operator sets staging key in hub env (never commit) |
| `HUB_DATA_KEY` unset on running hub | **BLOCKED** | Required for any real token registration against this hub |
| No push prefs UI (web/mobile) | **PARTIAL** | Optional product work; APIs ready |
| Alarm ack SAT | **BLOCKED** | Same as 9.7.1 — need **ACTIVE** alarm or authorized synthetic raise |
| APK install | **BLOCKED** | Explicit operator authorization (Phase 9.9) |

---

## Recommended next phase — **9.9**

1. **Device SAT (authorized):** `adb install -r` CI APK → login once → hero F1–F6 (`PHASE_8_14_FLUTTER_ANDROID_SAT.md` / dashboard, charts, alarms, events, commands, stream refresh).  
2. **Optional staging FCM:** Wire Flutter FCM → `PushRegistration.registerToken` → verify row in `push_device_tokens` (no secret logging) → **one** approved test push → check `push_delivery_log` via API.  
3. **Optional:** Release signing secrets in CI for production-track APK.  
4. **Do not** enable hardware control or send production notifications without separate approval.

---

## Restrictions compliance

No hub restart/stop, no control enable, no device commands, no FCM send, no token registration, no Firebase project changes, no DB/migration changes, no APK install, no git mutations, no production deploy.

---

## Status legend (this document)

| Label | Meaning |
|-------|---------|
| **PASS** | Requirement met or evidence complete |
| **PARTIAL** | Implemented but incomplete, weak signing, or env missing |
| **BLOCKED** | External prerequisite or authorization missing |
| **FAIL** | Contradicts requirement (e.g. hash mismatch) |
| **NOT TESTED** | Not run this phase by design |