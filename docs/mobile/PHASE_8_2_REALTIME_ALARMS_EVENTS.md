# Phase 8.2 — Realtime alarms and events

## Backend (additive)

Module `backend/platform_live.py` publishes bus events:

| Bus `type` | SSE `event` | When |
|------------|-------------|------|
| `telemetry_alarm` | `telemetry_alarm` | Threshold alarm created / ack / resolve / close |
| `platform_event` | `platform_event` | Phase 7 `emit_event` (online, relay change, ALARM_CREATED, …) |
| `alarm` | `plant_alarm` | Plant alarm ack/shelve (existing bus publish) |
| `write` | `command` | Platform tag `control/write` outcomes |

Forwarded in `backend/api/home.py` `_events()` for `/api/platform/my/stream`.

## Clients

| Client | Wiring |
|--------|--------|
| Web | `handleHeroStream` in `hero.js` ← `main.js` live callback; alarms/events reload |
| Flutter | `HeroLiveBus` ← `AppState` live listener; hero alarms/events screens subscribe |

## Payload (telemetry_alarm)

`device_id`, `alarm_id`, `action` (`created|acknowledged|resolved|closed`), `state`, `parameter_key`, `severity`, `composite_id`, `source`.

Clients **refetch** unified alarms / events lists; no local alarm lifecycle.

## Tests

`tests/api/test_platform_stream_hero.py` — bus receives `telemetry_alarm` after MQTT threshold breach.