# Phase 8.3 — Push notifications audit

## Backend

| Capability | Status |
|------------|--------|
| FCM/APNs device token registration API | **Missing** (no `push_token` / `fcm` routes in repo) |
| Platform e-mail/Telegram/SMS/webhook | `backend/notifications.py`, config YAML |
| In-app platform notifications | `GET /api/platform/my/notifications` |

## Customer Web

No Web Push / service-worker push for hero alarms. Security alerts use SSE + optional browser notifications in `frontend/` only.

## Flutter

| Component | Role |
|-----------|------|
| `lib/core/notify.dart` | **Local** notifications for security `alert` SSE while app runs |
| `lib/core/alerts.dart` | Drives local notify on new trips |

**Not implemented:** FCM token upload, background remote push, deep links from FCM payload.

## Phase 8.3 outcome

| Item | Status |
|------|--------|
| Push token registration | **FAIL** (no backend) |
| Push delivery e2e | **FAIL** |
| Local foreground alarms (security) | **PASS** (pre-existing) |

## Proposed backward-compatible extension (not implemented)

```
POST /api/platform/my/push-tokens   { platform, token, device_label? }
DELETE /api/platform/my/push-tokens/{id}
```

Server stores hashed tokens per user; notifier sends via FCM HTTP v1 using **server env** credentials only. Migration required.

No provider secrets were added to mobile or web sources in Phase 8.3.