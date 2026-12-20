# Phase 8.4 — Push notification backend

## Migration

- `db/migrations/0026_push_notifications.sql`
- Tables: `push_user_preferences`, `push_device_tokens`, `push_delivery_log`
- Rollback: `db/migrations/down/0026_push_notifications.sql`

Tokens are stored **sealed** with `HUB_DATA_KEY` (`purpose=push_token`). Registration returns **no** raw token in list responses.

## REST API (authenticated, `require("self")`)

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/platform/my/push-tokens` | List caller's active tokens |
| `PUT` | `/api/platform/my/push-tokens` | Register or refresh (`platform`, `token`, optional `device_label`, `preferences`) |
| `DELETE` | `/api/platform/my/push-tokens/{token_id}` | Revoke (404 if not owned) |
| `GET` | `/api/platform/my/notification-preferences` | Category toggles |
| `PUT` | `/api/platform/my/notification-preferences` | Update categories |
| `GET` | `/api/platform/my/push-deliveries` | Recent delivery log for caller |

Categories: `telemetry_alarm`, `platform_event`, `plant_alarm`, `command`, `security`.

## Provider abstraction

- `backend/push_delivery.py`: `PushProvider`, `NullPushProvider`, `FcmLegacyPushProvider`, `RecordingPushProvider` (tests).
- **Production delivery** when `HUB_FCM_SERVER_KEY` is set (FCM legacy HTTP). Otherwise deliveries log `no_provider` / `skipped`.
- **Production enqueue:** `backend/push_router.PushRouter` (Phase 10.4) subscribes to the live bus and plant alarm listeners.
- No provider credentials in Flutter, Customer Web, or git.

## Flutter client

- `mobile/lib/core/push.dart`: `PushRegistration.registerToken`, `syncStored`, deep-link `routeFromPayload`.
- Wired after sign-in in `app_state.dart` (after notification permission ask).
- **FCM SDK** (`firebase_messaging`, `google-services.json`) not added — token must be supplied when FCM is configured. Without FCM, API registration is **CONDITIONAL** (only when a token exists).

## Tests

- `tests/api/test_push_tokens.py`: register, refresh, revoke, cross-user 404, preferences, mock delivery + delivery log.

## External requirements for real delivery

1. `HUB_DATA_KEY` (≥ 32 chars) on hub-api.
2. `HUB_FCM_SERVER_KEY` (or extend provider for FCM HTTP v1 + service account).
3. Firebase project + `google-services.json` in Android app when enabling `firebase_messaging`.
4. APNs via FCM for iOS when applicable.

**Real notification delivery:** **CONDITIONAL** until the above are configured in a target environment.