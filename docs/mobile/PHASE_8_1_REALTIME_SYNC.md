# Phase 8.1 — Realtime synchronization

## Mechanisms on the hub

| Mechanism | Used by | Purpose |
|-----------|---------|---------|
| **WebSocket** `api/ws` | `frontend/` | Plant tag samples, alarm stream, command status |
| **SSE** `GET /api/platform/my/stream` | `app/`, `mobile/` | Platform device updates, `alert` events, view refreshes |
| MQTT → hub drivers | Backend only | Field devices; **clients do not subscribe to MQTT** |

## Customer clients (`app/` + `mobile/`)

### Live stream

- **Web**: `app/js/core.js` `live()` — `fetch` stream with `Authorization: Bearer`.
- **Flutter**: `lib/core/live.dart` — same URL and event framing.
- Events drive: home tiles, device outputs, **security alerts** (`alert` type → `alerts.js` / `Alerts` class).

### What updates automatically without polling

| Data | SSE | Manual refresh |
|------|-----|----------------|
| Device output states | ✓ | Pull-to-refresh on some screens |
| Security alerts | ✓ | |
| Unified alarms (hero) | **Not on stream** | Hero screens refresh on open / pull |
| Platform events list | **Not on stream** | Open screen / revisit |
| Command lifecycle | Partial via view updates | Command log on device screen |

**Gap**: Phase 7 telemetry alarms and `platform/my/events` are not pushed as dedicated SSE types today. Hero dashboards use REST on load. Documented; not claimed as full realtime for alarms/events.

### Offline

- `app/`: `offline` class on body; `local.js` cache for views and local write.
- `mobile/`: `Api.offline` + cached GET prefixes including unified alarms (Phase 8).

## Engineer dashboard (`frontend/`)

- WebSocket pushes samples and alarm list changes → `store.js` → bus events.
- Horn and desktop notifications on new unacked alarms.

## Cross-client consistency after an action

| Action | Seen on other client |
|--------|----------------------|
| Relay write via mobile | Web home/device after SSE `view` update or refresh |
| Relay write via web | Mobile after SSE |
| Ack plant alarm on web hero | Mobile hero list on next load |
| Ack on engineer `frontend` | Plant alarm state on WS; unified list on next GET |

**Do not** claim instantaneous cross-client alarm list sync without SSE on unified endpoint.

## Recommended extension (not implemented in 8.1)

- Add SSE event types `telemetry_alarm` / `platform_event` mirroring existing `alert` pattern, or invalidate hero cache on stream tick — backward-compatible additive change.