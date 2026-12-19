# Phase 8 — Push notifications

## Existing mobile code

- `core/notify.dart` — local notification plugin wiring.
- `screens/notifications.dart` — in-app notification preferences.
- Live security **alerts** via SSE (`core/alerts.dart`, `live.dart` event type `alert`).

## Backend

Notification delivery (e-mail, Telegram, SMS, webhook) is configured in hub `config/notifications.yaml` and platform alert APIs (`/api/platform/my/alerts`). There is **no** documented FCM/APNs token registration endpoint wired in this Phase 8 delta.

## Status

| Capability | Status |
|------------|--------|
| Foreground SSE alerts | **Implemented** (pre-existing) |
| In-app notification settings | **Implemented** (pre-existing) |
| FCM/APNs end-to-end with hub | **Not integrated** — mobile provider abstraction not completed; do not claim production push |

## Phase 8 requirement compliance

- Permission explanation: existing flows where local notifications are used.
- No provider server keys in the app.
- Deep links from push: not applicable until server registers device tokens.

## Next steps (out of scope for Phase 8 completion claim)

1. Add hub API for push token register/revoke per user/device.
2. Implement `PushRegistration` façade in `mobile/lib/core/` calling that API.
3. Map notification categories to hero alarm severities and offline events.