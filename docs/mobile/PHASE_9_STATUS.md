# Phase 9 — Status (living)

Last updated: 2026-12-19 (Phase 10.5 acceptance **FAIL** — gates open)

## Phase 10.5 — Final staging push acceptance — **FAIL / BLOCKED**

- [x] Gradle mirror fix (Aliyun); **fresh APK build FAILED** (exit 1); on-disk APK **stale 2026-12-15**
- [x] **G2** `google-services.json` — **absent**; **G1** device **0**; **G3** env/restart **not done**
- [x] Hub PID 27480 up; PushRouter needs **G3** restart; pytest **12/12**
- [ ] **G4** real device + delivery `sent` — **not executed** (`PHASE_10_5_FINAL_REPORT.md`)

## Phase 10.4 — Hub-to-FCM delivery implementation — **PASS** (code); device SAT **BLOCKED**

- [x] `PushRouter` — bus `alert` / `telemetry_alarm` / `platform_event` / `write` + plant `raised`
- [x] Recipient resolution — `device_access` + RBAC scope; per-user dedupe fix
- [x] Provider tests — invalid token, retry, tenant isolation, preferences
- [x] pytest push + router **12/12**; frontend **2/2**; Flutter **49/49**
- [ ] Staging JSON, hub FCM env, APK build, device, real send — **G1–G4** (`PHASE_10_4_FINAL_REPORT.md`)

## Phase 10.3 — Staging push acceptance readiness — **BLOCKED**

- [x] `google-services.json` — **absent**; package `ir.titiswitch.titiswitch` documented
- [x] Build — AGP download **BLOCKED** locally; CI **9567c61** does **not** cover 10.2 tree; no JSON in workflow
- [x] ADB **PASS**; devices **0**
- [x] Hub **PASS** (8010); `staging-push.env` **absent**; FCM key **absent** in env files
- [x] Production `enqueue` — **tests only**; one-shot send procedure documented
- [x] `PHASE_10_3_READINESS_REPORT.md` + `.phase85/phase103-evidence/`
- [ ] **G1–G4** (+ **G-build**, **G5**) — operator

## Phase 10.2 — Firebase & Android push integration — **PASS** (code); E2E **BLOCKED**

- [x] `firebase_core` **3.15.2** + `firebase_messaging` **15.2.10**; Gradle Google Services **4.4.2** (conditional)
- [x] `FcmPush` — token lifecycle, refresh, foreground/background/tap, logout `deleteToken`; 9.9 secure storage unchanged
- [x] Android `POST_NOTIFICATIONS`; `google-services.json.example` + `FIREBASE_STAGING.md`
- [x] Flutter **49** tests **PASS**; analyze **0 errors**; pytest push **9/9** **PASS**
- [x] `flutter build apk` locally **BLOCKED** (AGP download); real FCM **NOT TESTED**
- [ ] **G1–G4** device install, staging JSON, hub FCM env, one send — pending operator (`PHASE_10_2_FINAL_REPORT.md`)

## Phase 10.1 — Android & staging FCM prep — **BLOCKED** (gates G1–G4)

- [x] Code/tree audit — push 9.9/10.0 files identified; unrelated firmware/hub dirt documented
- [x] Flutter `D:\Tools\flutter` — **46** tests **PASS**; analyze **0 errors**
- [x] ADB/SDK **PASS**; devices **0**; `adb install` command prepared (**not run**)
- [x] APK verified (debug, pre-9.9); Firebase client files **absent**
- [x] Hub env procedure documented (`.phase85/staging-push.env` + authorized restart **G3**)
- [x] E2E matrix + authorization gates — `PHASE_10_1_READINESS_REPORT.md`
- [ ] **G1** install / **G2** Firebase / **G3** hub secrets+restart / **G4** one staging send — pending operator

## Phase 10.0 — Android / Firebase / push E2E readiness — **BLOCKED**

- [x] Phase 9.9 verification — secure storage, binding, logout (**PASS**); Dart 3.14 test const fix
- [x] Flutter `D:\Tools\flutter` 3.50.0 — **46** tests **PASS**; analyze **0 errors** / info deprecations **PARTIAL**
- [x] CI run **49998499468** **success** on **9567c61** only — **does not** include local 9.9+ (**NOT TESTED** for current tree)
- [x] Android SDK + ADB **PASS**; devices **0**; APK debug-signed **PARTIAL**; install **BLOCKED**
- [x] Firebase — no `firebase_messaging` / `google-services.json`; hub secrets **unset** — **BLOCKED**
- [x] pytest push + push_settings — **PASS**
- [x] E2E matrix + authorizations — `PHASE_10_0_FINAL_REPORT.md`
- [ ] Phase **10.1** device + staging FCM SAT — **not started**

## Phase 9.9 — Mobile security & integration — **PASS** (code); device/FCM SAT **BLOCKED**

- [x] Secure FCM token storage (Keystore) + legacy SharedPreferences migration
- [x] Logout / account-switch clears local push material; owner `user_id` binding
- [x] Push settings UI — Web `#/push-settings` + Flutter `PushSettingsScreen` (same APIs)
- [x] i18n `push_settings.*` fa/en + mobile asset sync
- [x] Tests: `test_push_tokens.py` **7**; frontend static **PASS**; Flutter unit tests in CI (not run locally — no `flutter` on PATH)
- [x] `PHASE_9_9_FINAL_REPORT.md`
- [ ] Real FCM / Android device SAT — **BLOCKED** (Phase 9.8 prerequisites)
- [ ] Phase **10.0** device + staging FCM — **not started**

## Phase 9.8 — Android & push readiness — **BLOCKED**

- [x] WP1 CI APK on disk — SHA-256 **PASS** (matches 9.2); package **1.0.0** / code **1**; signing **debug** (**PARTIAL**)
- [x] WP1 No newer CI artifact than run **49998499468**; **no** `mobile/` diff since commit **9567c61**
- [x] WP2 SDK **PASS** (`D:\Android\Sdk`); ADB at platform-tools (**PARTIAL** PATH); devices **0** — install SAT **BLOCKED**
- [x] WP3 FCM — no `firebase_messaging` / `google-services.json`; hub `HUB_FCM_SERVER_KEY` + `HUB_DATA_KEY` **unset**; APIs/tests **PASS**
- [x] WP4 Hero Web/Flutter parity matrix — **PASS** with noted **PARTIAL** (onboarding, alarms filter, no push UI either client)
- [x] WP5 Security review — server **PASS**; client `push_token` in SharedPreferences **PARTIAL**
- [x] Evidence `.phase85/phase98-evidence/` — `PHASE_9_8_READINESS_ASSESSMENT.md`
- [ ] Phase **9.9** device SAT + optional staging FCM — **not started** (needs device + authorizations)

## Phase 9.7.1 — Browser evidence & closure — **CONDITIONAL**

- [x] WP1 Hub **27480** on **8010**, health OK, **control=false**, no restart
- [x] WP2 Operator **Chrome** PNGs — home, hero, charts, alarms, events, commands, **F5** session (**PASS**)
- [ ] WP3 Alarm ack UI — **BLOCKED** (E2E alarm **ACKNOWLEDGED**; no **ACTIVE** row / no Ack button)
- [x] WP3 Alarm state read-only API — **PASS** (`.phase85/phase971-evidence/api-*.json`)
- [ ] WP4 Browser SSE disconnect/reconnect — **NOT TESTED** (API live `samples` **PASS** via Phase 9.7 ref)
- [x] WP5 Date range valid 24 h in Chrome — **PASS**; invalid / &gt;31 d PNGs — **PARTIAL**
- [x] Evidence `.phase85/phase971-evidence/` — `PHASE_9_7_1_FINAL_REPORT.md`
- [x] Phase 9.8 readiness — **BLOCKED** (see above)

## Phase 9.7 — Live Customer Web & SSE — **CONDITIONAL** (superseded for screenshots by 9.7.1)

- [x] WP1 Hub up, health OK, **control=false**, E2E device OK
- [x] WP2 Browser SAT — login, hero routes, charts, commands empty state, reload (**PARTIAL** range error UI; **NOT TESTED** alarm ack; IDE browser screenshots **BLOCKED** → **9.7.1 Chrome PASS**)
- [x] WP3 SSE — API **`event: samples`** after ingest (**NOT TESTED** browser reconnect)
- [x] WP4 Tenant isolation **404** on other account; control probe **rejected_disabled**
- [x] WP5 Regression **94** pytest (+ 9 focused)
- [x] Evidence `.phase85/phase97-evidence/` — `PHASE_9_7_FINAL_REPORT.md`
- [x] Operator Chrome + PNG captures — **9.7.1**

## Phase 9.6 — Controlled hub startup & health — **PASS**

- [x] Pre-start checks + **`.phase85/phase96-backups/hub-20261219-061005.dump`** (restore_test **PASS**)
- [x] Hub listening **`http://127.0.0.1:8010`** — PID **27480** (`python -m backend.server`, same flags as approved `hub-api`)
- [x] `GET /api/health` → **`status: ok`**, **`database: true`**
- [x] Migrations: **`0002_timescale` skipped**; **0026** unchanged; **no** new migrations applied
- [x] E2E device **present/enabled**; row counts unchanged
- [x] **`HUB_CONTROL_ENABLED=false`** (startup log + settings)
- [x] `PHASE_9_6_FINAL_REPORT.md`
- [x] Phase 9.7 live Web/SSE SAT — **CONDITIONAL** (hub **up** on **8010**)

## Phase 9.5 — Database backup & recovery readiness — **PASS**

- [x] Primary `.phase85/db` state documented (recovery complete; PG **ready** on **56280**; **8010** still down)
- [x] Migrations: **0026 applied**; only **`0002_timescale`** pending (skipped without Timescale)
- [x] E2E device **`dx4laimefmzpbo6vwwvkp`** present (**enabled**); **12** devices vs **11** in pre-819 dump
- [x] New backup + **`restore_test`** — `.phase85/phase95-backups/hub-20261219-060650.dump`
- [x] Historical dumps archive-verified; scratch restore proves **pre-819/pre-813 drop E2E**
- [x] `PHASE_9_5_DATABASE_RECOVERY_READINESS.md`
- [ ] **Operator:** authorize `hub-api` start (after optional fresh backup per 9.5 runbook)

**Safety:** No `hub-api` start; no primary restore; no migrations applied in 9.5.

## Phase 9.4 — Hub recovery preparation — **SUPERSEDED** by 9.6 startup

- [x] WP-1 Hub recovery assessment — **`.phase85/db`** verified; fixture **present**
- [x] WP-1 Stale/interrupted embedded PG documented (Dec 17 shutdown; recovery on next start)
- [x] WP-1 Exact startup command + health check + rollback in `PHASE_9_4_RECOVERY_ASSESSMENT.md`
- [x] WP-2 Chrome SAT minimal sequence (W1, W4, W5, W10, W11) — **not executed**
- [x] WP-3 APK SHA-256 **verified**; **adb not on PATH**; no device
- [x] WP-4 FCM prerequisites rechecked — **STOPPED**
- [x] Hub authorized and started in **9.6**

**Safety:** Hub **not** started in 9.4; `HUB_CONTROL_ENABLED` unchanged; no migrations run manually.

## Phase 9.3 — Web and mobile acceptance — **BLOCKED** (environment)

- [ ] WP-1 Chrome W1, W4, W10, W11 — **BLOCKED** (hub `8010` offline; no login spam)
- [x] WP-1 HTTP **429** behaviour documented (`login_throttled` + global rate limit)
- [ ] WP-5 W5 Chrome UI — **PARTIAL** (pytest range tests **PASS**)
- [ ] WP-2 APK device SAT — **BLOCKED** (`adb` empty); SHA-256 **verified**
- [ ] WP-3 FCM staging — **STOPPED** (prerequisites missing)
- [x] WP-4 Push parity assessed — **no** new UI (API-only today)
- [x] WP-5 Regression **94** pytest + **40** Flutter
- [x] `PHASE_9_3_FINAL_REPORT.md`
- [x] Phase 9.4 recovery assessment — `PHASE_9_4_RECOVERY_ASSESSMENT.md`
- [ ] Phase 9.4+ live SAT — **await operator authorization** (start hub + device + optional FCM)

### Tests (9.3)

| Check | Result | Log |
|-------|--------|-----|
| `pytest` (frontend + ingest + stream + control + push) | **94 passed** | `.phase85/phase93-regression.log` |
| `flutter test` | **40 passed** | — |
| `GET /api/health` on 8010 | **FAIL** (connection refused) | 9.3 report |

### Operator actions to unblock (remaining)

1. ~~Start `hub-api` on `.phase85`~~ — **done** (9.6).
2. Attach Android device or emulator for APK SAT.
3. Provide staging `HUB_FCM_SERVER_KEY` + Flutter FCM wiring for push E2E.
4. Optional: manual PNGs for range errors + DevTools **stream** offline/reconnect; safe **ACTIVE** alarm if ack UI must be proven (9.7.1 **BLOCKED** / **NOT TESTED**).

## Phase 9.2 — **CONDITIONAL** (`PHASE_9_2_FINAL_REPORT.md`)

## Phase 9.1 / 9.0

See `PHASE_9_1_FINAL_REPORT.md`, `PHASE_9_0_ASSESSMENT.md`.

## Git

Last hero acceptance push: `platform` @ **a4f3800** (2026-12-17). Phase 9.3–9.7 docs local only (no commit per phase rule).

## Safety

No hub restart in 9.3; `HUB_CONTROL_ENABLED` unchanged; no FCM send.