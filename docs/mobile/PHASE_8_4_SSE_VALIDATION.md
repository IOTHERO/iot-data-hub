# Phase 8.4 — SSE validation (`/api/platform/my/stream`)

## Implementation (unchanged contract)

- Endpoint: `GET /api/platform/my/stream` (`backend/api/home.py`).
- Events: `samples`, `status`, `alert`, `security`, `telemetry_alarm`, `plant_alarm`, `platform_event`, `command`.
- Stream lifetime: **~5 minutes** then ends (client must reconnect with a fresh bearer token).
- **No `Last-Event-ID` / server replay buffer** in this release.

## Guarantees

| Guarantee | Supported? |
|-----------|------------|
| Live hints while connected | **Yes** |
| Ordered delivery across reconnect | **No** |
| At-least-once after disconnect | **No** — clients must refetch |
| Duplicate suppression on client | **Recommended** (refetch lists; optional event id if added later) |

## Client behaviour

**Customer Web (`app/js/hero.js`, `main.js`):** on hero SSE events, refetch unified alarms / events / commands as appropriate.

**Flutter (`mobile/lib/hero/live_bus.dart`):** dispatches SSE types; alarm/event screens refetch on signal.

**Auth expiry:** EventSource cannot send headers; web uses query token pattern where configured; on 401 / stream end, re-login and reconnect.

## Verification

| Check | Result | Evidence |
|-------|--------|----------|
| SSE event types emitted | **PASS** | `tests/api/test_platform_stream_hero.py` |
| Reconnect after 5 min | **NOT TESTED** | Manual / long-run |
| Network drop recovery | **NOT TESTED** | Manual |
| Flutter foreground/background | **NOT TESTED** | Emulator |
| Replay after gap | **N/A** | Not implemented by design |

## Phase 8.4 decision

Preserved **refetch-on-hint** model; documented limitations rather than adding replay without a durable cursor store.