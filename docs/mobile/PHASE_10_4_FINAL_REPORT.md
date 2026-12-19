# Phase 10.4 — End-to-end push delivery implementation

**Date:** 2026-12-19  
**Scope:** Operational hub → `PushDelivery.enqueue` production path (FCM provider unchanged)  
**Real device / FCM SAT:** **NOT PASS** (still requires staging credentials, build, device)

Evidence: `.phase85/phase104-evidence/summary.txt`

---

## Verdict

| Layer | Status |
|--------|--------|
| Production event → enqueue routing | **PASS** |
| FCM provider (`FcmLegacyPushProvider`) | **PASS** (existing; env `HUB_FCM_SERVER_KEY`) |
| Mocked dispatch tests | **PASS** **12/12** |
| Flutter client (10.2) | **PASS** **49/49** |
| Frontend regression | **PASS** **2/2** |
| Real FCM to Android device | **NOT TESTED** |

---

## Architecture and dispatch flow

```mermaid
flowchart LR
  subgraph sources
    HA[HomeAlerts bus alert]
    TH[TelemetryHub bus events]
    PL[Hub alarm_listeners plant raised]
    CW[Control write applied]
  end
  subgraph router
    PR[PushRouter]
  end
  subgraph delivery
    Q[PushDelivery queue]
    W[Worker]
    P[FcmLegacyPushProvider or Null]
  end
  HA --> PR
  TH --> PR
  PL --> PR
  CW --> PR
  PR -->|per user prefs + recipients| Q
  Q --> W --> P
  W --> DB[(push_delivery_log)]
```

### Integration points (`backend/push_router.py`)

| Bus / listener | Category | When |
|----------------|----------|------|
| `type: alert` | `security` | Security sensor / offline trip (device-scoped recipients) |
| `type: telemetry_alarm`, `action: created` | `telemetry_alarm` | New platform threshold alarm |
| `type: platform_event` | `platform_event` | Selected types / warning+ severity |
| `type: write`, `action: applied` | `command` | Platform tag write applied (pref default off) |
| `alarm_listeners`, `action: raised` | `plant_alarm` | Plant alarm (scoped `data.read` / `alarm.ack` users) |

Recipients:

- **Platform devices:** `AccountsStore.user_ids_for_platform_device` — active users in orgs with `device_access`.
- **Plant alarms:** `AccountsStore.user_ids_for_scope_permission` — RBAC scope cover.

Credentials: **only** `HUB_FCM_SERVER_KEY` on the hub process (never in clients).

### Lifecycle (unchanged core, 10.4 fixes)

1. `PushRouter` calls `PushDelivery.enqueue` per user.
2. Worker checks preferences → skip / dedupe **per user** → active tokens → seal/unseal → provider `send`.
3. Status: `sent`, `failed`, `invalid_token`, `no_provider`, `skipped`; retries `RETRY_DELAYS_S = (2.0, 8.0)`.
4. Invalid FCM tokens → `mark_token_invalid` (revoke).
5. Dedupe: `push_delivery_log.dedupe_key` + **`user_id`** (10.4 fix — avoids one user blocking another).

---

## Changed files

| File | Change |
|------|--------|
| `backend/push_router.py` | **New** — bus + plant alarm routing |
| `backend/services.py` | Start/stop `PushRouter` with API |
| `backend/push_delivery.py` | `InvalidTokenPushProvider`, `FlakyPushProvider`; per-user dedupe |
| `hub/storage/push.py` | `delivery_already_sent(dedupe_key, user_id)` |
| `hub/storage/accounts.py` | Recipient resolution helpers |
| `tests/api/test_push_router.py` | **New** — production path + security/retry tests |
| `docs/mobile/PHASE_10_4_FINAL_REPORT.md` | This report |

No DB migration (dedupe semantics clarified in query only).

---

## Tests and results

| Suite | Result |
|-------|--------|
| `tests/api/test_push_tokens.py` | **7/7 PASS** |
| `tests/api/test_push_router.py` | **5/5 PASS** |
| `tests/frontend/test_push_settings.py` + `test_mobile.py` | **2/2 PASS** |
| `flutter test` | **49/49 PASS** |

**Mocked only:** `RecordingPushProvider`, `InvalidTokenPushProvider`, `FlakyPushProvider` — **not** real FCM HTTP.

Coverage highlights:

- Bus `telemetry_alarm` → `sent` for device owner.
- Security alert → owner only (not other tenant).
- Disabled `telemetry_alarm` preference → `skipped`.
- Invalid token → `invalid_token` + token revoked.
- Transient failure → `failed` then retry → `sent`.

---

## Security and reliability

| Topic | Assessment |
|-------|------------|
| Tenant isolation | **PASS** — tested cross-user; recipients from `device_access` / RBAC scope |
| Token ownership (API) | **PASS** — existing register/revoke tests unchanged |
| Preferences | **PASS** — enqueue records `skipped` when category off |
| Secrets in logs | **PASS** — no token/API key logging; delivery API omits sealed payload |
| Invalid tokens | **PASS** — FCM `NotRegistered` → revoke |
| Retries | **PASS** — flaky provider test with shortened delays |
| Dedupe | **PASS** — per-user dedupe key in DB check |

---

## Android / Firebase readiness (inspection)

| Item | Status |
|------|--------|
| Flutter FCM (10.2) | **PASS** in code; **49** tests |
| `google-services.json` | **BLOCKED** — still **absent** |
| `applicationId` | `ir.titiswitch.titiswitch` |
| Local `flutter build apk` | **NOT RE-RUN** — AGP **9.1.0** Google Maven issue (10.2/10.3) |
| APK readiness claim | **BLOCKED** until successful build with staging JSON |

---

## Remaining staging prerequisites

1. Staging `google-services.json` on build host (**G2**).
2. Release APK from 10.2+ tree (**G-build**).
3. `HUB_DATA_KEY` + `HUB_FCM_SERVER_KEY` via `.phase85/staging-push.env` + hub restart (**G3**).
4. USB device + install (**G1**).
5. One real notification (**G4**) — **not** mock provider.

---

## First real staging notification (operator)

After **G1–G3**:

1. Login on device; grant notifications; confirm push settings show registered device.
2. Ensure category enabled (e.g. `telemetry_alarm` or trigger **security** sensor on a test device).
3. **Cause a real event** (preferred):
   - **Security:** trip a watched sensor while scenario armed → `PushRouter` publishes from existing `HomeAlerts` bus `alert`.
   - **Telemetry:** threshold violation on a platform device → `telemetry_alarm` `created` on bus.
4. Alternatively (maintainer): publish a single bus event matching production shape on staging — still requires **G4** approval and a live token.
5. Verify:
   - **Foreground:** `hub_push` notification;
   - **Background:** system notification;
   - **Tap:** route opens (e.g. `/hero/alarms`);
   - **Delivery log:** `GET /api/platform/my/push-deliveries` → `sent` (not `no_provider`).
6. Confirm FCM console shows success only if operator uses Console test — hub log remains source of truth for hub-originated sends.

---

## Restrictions compliance

No hub restart, env/secret changes, real FCM send, Firebase console edits, APK install, DB migration apply, control enable, git mutations, or production deploy.

**Overall push acceptance:** still **NOT PASS** until one **real** staging FCM is received on Android.