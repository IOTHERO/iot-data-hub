# Phase 10.3 — Staging push acceptance readiness

**Date:** 2026-12-19  
**Based on:** Phase 10.1, 10.2 reports + live inspection (no install, no hub change, no FCM send)  
**Hub:** PID **27480**, `http://127.0.0.1:8010` — health **200**  
**Evidence:** `.phase85/phase103-evidence/summary.txt`

---

## Executive verdict: **BLOCKED** for first real staging notification

In-repo FCM wiring (10.2) is ready for build and device SAT, but **every external gate** remains closed: staging Firebase file, build artifact from current tree, physical device, hub FCM secrets + restart, and an **authorized** hub-originated send path.

---

## Readiness matrix

| Area | Status | Notes |
|------|--------|--------|
| Flutter FCM code (10.2) | **PASS** | `FcmPush`, Gradle conditional Google Services, 9.9 storage |
| Staging `google-services.json` | **BLOCKED** | **Not present** on disk |
| Package name alignment | **PARTIAL** | Expected `ir.titiswitch.titiswitch`; file absent — cannot validate Firebase project |
| Local release APK build | **BLOCKED** | AGP **9.1.0** could not download from Google Maven (10.2) |
| CI APK for **current** tree | **NOT TESTED** | Last green **mobile** run is **pre–9.9/10.2** (see below) |
| ADB / device | **BLOCKED** | ADB **PASS**; **0** devices |
| Hub process up | **PASS** | Same `.phase85/db`, `--dev`, port **8010** |
| `HUB_DATA_KEY` in env files | **BLOCKED** | Not in `.phase85/e2e.env`; dev JWT fallback may seal tokens in process (**NOT VERIFIED** live) |
| `HUB_FCM_SERVER_KEY` | **BLOCKED** | No env file key; `NullPushProvider` in running process |
| Token register API | **PASS** | Tests + implementation; live FCM token **NOT TESTED** |
| Preferences / delivery log API | **PASS** | UI + tests |
| Hub → FCM send (production path) | **BLOCKED** | `PushDelivery.enqueue` used **only in tests** — no alarm/automation hook yet |
| Foreground / background / tap (device) | **NOT TESTED** | Requires install + send |
| Overall staging acceptance | **BLOCKED** | Gates **G1–G4** + send procedure |

---

## 1. Firebase staging configuration

### Inspection

| Check | Result |
|-------|--------|
| `mobile/android/app/google-services.json` | **Absent** |
| `mobile/android/app/google-services.json.example` | **Present** (placeholders only) |
| Glob under `mobile/` | **0** `google-services.json` files |

### Operator must supply (no fabrication)

1. **Staging** Firebase project (not production).
2. Register Android app with package name **`ir.titiswitch.titiswitch`** (must match `applicationId` in `mobile/android/app/build.gradle.kts`).
3. Download official `google-services.json` →  
   `mobile/android/app/google-services.json`  
   (gitignored; never commit).
4. Staging **legacy server key** for hub env as **`HUB_FCM_SERVER_KEY`** (server-side only).

**Authorization gate G2:** Operator places real Console file + server key in secure env store.

---

## 2. Android build readiness

### Toolchain (repository)

| Item | Value |
|------|--------|
| AGP | **9.1.0** (`settings.gradle.kts`) |
| Gradle | **9.3.1** (wrapper) |
| Kotlin | **2.4.0** |
| Google Services plugin | **4.4.2** (applied only if `google-services.json` exists) |
| Flutter (local, 10.2) | **3.50.0** |
| Flutter (CI workflow) | **3.47.9** |

### Previous local failure (10.2)

`flutter build apk --release` failed: Gradle could not resolve  
`com.android.application:com.android.application.gradle.plugin:9.1.0` from Google/Maven (network/reachability).  
**Does not** prove CI will fail — GitHub runners typically reach Google Maven.

### CI vs current working tree

| Item | Value |
|------|--------|
| Last **success** `mobile` workflow | Run **49998499468** |
| Commit | **`9567c611389064c1dadfd87a9185257eec58b111`** |
| Date | 2026-12-17 |
| Validates uncommitted 9.9 / 10.2 FCM? | **No** |
| Workflow includes `google-services.json`? | **No** — CI builds without staging Firebase unless a secret step is added later |
| APK artifact name | `titiswitch-flutter-apk` |
| APK path in job | `mobile/build/app/outputs/flutter-apk/app-release.apk` |

### Build commands (when authorized; **not executed** in 10.3)

```text
cd mobile
flutter pub get
flutter test
flutter build apk --release
```

**Output:** `mobile/build/app/outputs/flutter-apk/app-release.apk`

**G5 (optional):** `workflow_dispatch` **mobile** on a branch that includes 10.2 + commit SHA recorded for audit.

**On-disk legacy APK** (`.phase85/phase92-apk/app-release.apk`) is **debug-signed** and **predates** FCM integration — **not** suitable for 10.3 SAT.

**Authorization gate G-build:** Operator approves build (local with Google Maven access, or CI).

**Authorization gate G1:** Operator approves `adb install` (prepared command below; **do not run** without approval):

```text
D:\Android\Sdk\platform-tools\adb.exe install -r "d:\Peyman Project\1405\Yaser Mahdiyan - IOT\0. OPC Server\mobile\build\app\outputs\flutter-apk\app-release.apk"
```

---

## 3. Device readiness

| Check | Status |
|-------|--------|
| `D:\Android\Sdk\platform-tools\adb.exe` | **PASS** (v **1.0.41**, platform-tools **37.0.3**) |
| `adb devices` | **BLOCKED** — empty list |
| Model / Android version | **N/A** — no device |

**Operator:** Enable USB debugging (or emulator with Google Play), confirm one line shows `device`.

---

## 4. Hub staging readiness

### Effective configuration (inspected, no secrets printed)

| Source | Contents |
|--------|----------|
| Process **27480** | `python -m backend.server --config-dir config --env-file .phase85\e2e.env --dev --embedded-db .phase85\db --port 8010` |
| `.phase85/e2e.env` | `HUB_SIGNUP_ENABLED`, `HUB_EMAIL_VERIFICATION`, `HUB_PUBLIC_URL` only |
| `.phase85/staging-push.env` | **Does not exist** |
| Shell `HUB_*` | **Unset** |

### Secret availability

| Variable | Env file | Running process (expected) |
|----------|----------|----------------------------|
| `HUB_DATA_KEY` | **Absent** | `--dev` may use ephemeral / JWT-derived sealing (**live encrypt test not run**) |
| `HUB_FCM_SERVER_KEY` | **Absent** | **`NullPushProvider`** — deliveries `no_provider` |

### Safe merge procedure (documentation only — **not performed**)

1. Create **gitignored** `.phase85/staging-push.env` with non-empty `HUB_DATA_KEY` (≥ 32 chars) and staging `HUB_FCM_SERVER_KEY`.
2. Copy non-secret lines from existing `.phase85/e2e.env`; explicitly keep **`HUB_CONTROL_ENABLED=false`** (or unset).
3. **Stop** hub PID **27480** (operator-approved maintenance window).
4. **Start** with **both** env files (order: base then secrets):

```text
.venv\Scripts\python.exe -m backend.server --config-dir config ^
  --env-file .phase85\e2e.env ^
  --env-file .phase85\staging-push.env ^
  --dev --embedded-db .phase85\db --port 8010
```

5. Smoke: login, push settings load, **no** secrets in logs.

**Authorization gate G3:** Operator approves stop/start with new env.

### Rollback procedure

1. Stop hub.
2. Rename/remove `.phase85/staging-push.env` (keep backup offline).
3. Restart with **only** `.phase85\e2e.env` and same `--embedded-db .phase85\db --port 8010` as today.
4. Tokens sealed with a **different** `HUB_DATA_KEY` may become undecryptable — plan key stability before first real token registration in staging.

---

## 5. Push delivery prerequisites

### Server

| Component | Status |
|-----------|--------|
| `FcmLegacyPushProvider` | **PASS** — `HUB_FCM_SERVER_KEY` + legacy HTTP API (`backend/push_delivery.py`) |
| Client registration | **PASS** — `PUT /api/platform/my/push-tokens` + AES-GCM seal |
| Preferences | **PASS** — categories in `DEFAULT_PUSH_CATEGORIES` |
| Delivery log | **PASS** — `GET /api/platform/my/push-deliveries` |
| **Production enqueue** | **BLOCKED** | `PushDelivery.enqueue` appears **only** in `tests/api/test_push_tokens.py` |

For hub-originated SAT, operator needs **G4** plus an **approved one-shot enqueue** (e.g. maintainer script calling `services.push.enqueue(...)` with `data={"route":"/hero/alarms"}`, mirroring the integration test) until product code wires alarms → push.

### Client (10.2)

| Scenario | Code | Device |
|----------|------|--------|
| Token → secure storage + hub | **PASS** | **NOT TESTED** |
| Token refresh / logout cleanup | **PASS** | **NOT TESTED** |
| Foreground → `Notify.hubPush` | **PASS** | **NOT TESTED** |
| Background → system notification + handler | **PASS** | **NOT TESTED** |
| Tap → `openPushRoute` | **PASS** | **NOT TESTED** |

Payload: hub sends `notification` + `data` (optional `route` per `PushRegistration.routeFromPayload`).

---

## 6. One-notification acceptance procedure (when gates open)

Prerequisites: **G2** JSON on build machine, **G-build** APK, **G1** install, **G3** hub secrets, test user on `.phase85/db`.

1. **Login** on device; set hub URL to reachable `http://<host>:8010` (optional `adb reverse tcp:8010 tcp:8010`).
2. **Grant** notification permission when prompted.
3. **Verify registration** — Me → push settings: device row appears (platform/label only; **not** the raw token).
4. **Preferences** — ensure target category (e.g. `telemetry_alarm`) is **on**.
5. **Send (G4)** — authorized one-shot hub enqueue for that `user_id` with title/body and `data: {"route": "/hero/alarms"}`.
6. **Background test** — app in background: notification in shade; tap opens hero/alarms route.
7. **Foreground test** — app open: local `hub_push` notification (no duplicate storm).
8. **Delivery log** — push settings shows row **`sent`** (not `no_provider` / `failed`).
9. **Logout** — token cleared locally; optional revoke on server.

**Authorization gate G4:** Operator approves exactly **one** staging send.

---

## 7. Authorization gates (summary)

| Gate | Requirement |
|------|-------------|
| **G2** | Staging `google-services.json` + Firebase server key in vault |
| **G-build** | Build APK from 10.2+ tree (with JSON present for real FCM) |
| **G1** | `adb install -r` |
| **G3** | Hub restart with `.phase85/staging-push.env` |
| **G4** | One hub-originated FCM (enqueue) or approved equivalent |
| **G5** | Commit + CI `mobile` for auditable artifact (recommended) |

---

## 8. Remaining operator actions (ordered)

1. [ ] Add staging `google-services.json` to `mobile/android/app/`.  
2. [ ] Build release APK (local or CI **G5**).  
3. [ ] Connect Android device; verify `adb devices`.  
4. [ ] Create `.phase85/staging-push.env`; approve **G3** hub restart.  
5. [ ] Approve **G1** install of **new** APK (not phase92 artifact).  
6. [ ] Login, register token, confirm push settings.  
7. [ ] Approve **G4** one-shot enqueue + verify foreground, background, tap.  
8. [ ] Document pass/fail for Phase 10.4 acceptance report.

---

## Restrictions compliance

No APK install, hub restart/env edit, FCM send, Firebase console changes, secret disclosure, DB migration, control enable, device commands, or git mutations.