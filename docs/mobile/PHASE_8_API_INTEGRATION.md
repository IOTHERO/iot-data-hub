# Phase 8 — API integration

All paths are validated by `tests/frontend/test_mobile_api.py` against FastAPI routers.

## Authentication (existing)

| Method | Path | Use |
|--------|------|-----|
| POST | `/api/auth/login` | Sign-in |
| POST | `/api/auth/refresh` | Token refresh (`core/api.dart`) |
| POST | `/api/auth/logout` | Sign-out |
| GET | `/api/auth/me` | Profile, RBAC hints |

## Platform / devices (existing + hero)

| Method | Path | Use |
|--------|------|-----|
| GET | `/api/platform/my/summary` | Hero dashboard device counts |
| GET | `/api/platform/my/views` | Device list; command center fan-out |
| GET | `/api/platform/my/devices/{id}/view` | Device detail |
| GET | `/api/platform/my/devices/{id}/commands` | Command lifecycle |
| POST | `/api/platform/my/control/write` | Relay writes (`/api/control/write` wrapper in app) |
| GET | `/api/platform/my/stream` | SSE live updates |
| GET | `/api/platform/my/events` | Hero events screen |
| GET | `/api/platform/my/devices/{id}/telemetry/latest` | `HeroApi.telemetryLatest` |
| GET | `/api/platform/my/devices/{id}/telemetry/history` | History (façade; charts in `device.dart`) |
| POST | `/api/platform/my/devices/{id}/alarms/{alarm_id}/acknowledge` | Telemetry alarm ack |
| POST | `/api/platform/my/devices/{id}/alarms/{alarm_id}/resolve` | Telemetry alarm resolve |

## Unified alarms (Phase 7.1)

| Method | Path | Use |
|--------|------|-----|
| GET | `/api/alarms/unified` | Hero alarms list (`active_only`, `source`, `device_id`, pagination) |
| POST | `/api/alarms/{alarm_id}/ack` | Plant alarm acknowledge |

State changes for telemetry alarms use **platform** routes; plant alarms use **data** routes — not merged on the server.

## Org / home query

Most platform calls append `?org=` from `AppState.query()` when a home is selected. `HeroApi._orgQuery` mirrors this for telemetry and events.

## Offline cache

`Api._cached` includes `/api/alarms/unified` and `/api/platform/my/` prefixes so last successful GET responses can be shown with `api.offline` banner (hero dashboard shows `hero.offline_cached`).

## Gaps (not invented)

- Dedicated **hub registry** REST UI mapping (module limits, omitted modules): partial — use device views and edge hub flows in `screens/edge_add.dart`.
- **Server-managed device groups** beyond existing home groups: no new group API in Phase 8.
- **Push token registration** to hub: see `PHASE_8_NOTIFICATIONS.md`.
- Global command list endpoint: mobile aggregates per-device `commands` (N+1 capped at 20 devices).