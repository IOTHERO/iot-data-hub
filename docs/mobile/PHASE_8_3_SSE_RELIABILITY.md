# Phase 8.3 — SSE reliability

## Stream

`GET /api/platform/my/stream` — Bearer auth, org filter, 5-minute max connection, 15s keep-alive, 3s client reconnect (web + Flutter).

## Event types (customer)

| SSE event | Source bus | Client action |
|-----------|------------|---------------|
| `samples` | hub samples | Update live tag values |
| `status` | device online/offline | Refresh views |
| `alert` | security alerts | Alerts pipeline + local notify |
| `security` | home modes | Security UI |
| `telemetry_alarm` | Phase 8.2 | Hero alarms refetch |
| `platform_event` | Phase 8.2 | Hero events refetch |
| `plant_alarm` | plant ack/shelve | Hero alarms refetch |
| `command` | control write | Optional command refresh |

## Guarantees

| Guarantee | Yes/No |
|-----------|--------|
| At-most-once delivery per connection | Yes |
| Replay after disconnect | **No** |
| Ordering across event types | Best effort |
| Duplicate events possible | Yes (clients refetch idempotently) |

## Client behaviour

- **Web**: `app/js/core.js` `live()` — 401 → refresh token; abort on stop.
- **Flutter**: `lib/core/live.dart` — same; `HeroLiveBus` filters hero-related types.
- No second transport introduced.

## Gaps

- No stale-connection UI beyond reconnect loop.
- Foreground/background: Flutter may pause HTTP stream when suspended (OS-dependent).