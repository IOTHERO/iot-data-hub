# Phase 8 — Offline mode

## Detection

`Api.offline` (`ValueNotifier`) reflects connectivity; hero dashboard shows `hero.offline_cached` when true.

## Cached reads

Prefixes in `Api._cached`:

- `/api/auth/me`
- `/api/account/organizations`
- `/api/platform/my/`
- `/api/alarms/unified` (Phase 8)

Last successful GET bodies are served when offline; UI must treat them as stale (hero dashboard banner).

## Not allowed offline

- Relay / control writes (`control/write`) — not queued in hero flow.
- Alarm acknowledge — requires network; errors shown to user.
- No silent command queue for dangerous operations.

## Local LAN control

When on home Wi‑Fi, `local.dart` may send signed commands directly to supported devices — orthogonal to hero REST, still not MQTT from the phone.

## Sync on reconnect

Pull-to-refresh on hero screens and standard app refresh on reconnect restore live data.