# Phase 8.1 — Shared API contract (Web `app/` ↔ Flutter `mobile/`)

Authoritative route list: **FastAPI** under `backend/api/`. Static parity tests:

- `tests/frontend/test_clients_agree.py` — all JS clients
- `tests/frontend/test_mobile_api.py` — Flutter `mobile/lib`
- `tests/frontend/test_hero_client_parity.py` — **hero industrial subset**

## Authentication

| Endpoint | Method | Web `app/` | Flutter | Auth | Notes |
|----------|--------|------------|---------|------|-------|
| `/api/auth/login` | POST | ✓ `core.js` | ✓ `api.dart` | Public | Same JSON body |
| `/api/auth/refresh` | POST | ✓ | ✓ | Refresh token | Single-flight refresh both sides |
| `/api/auth/logout` | POST | ✓ | ✓ | Bearer | |
| `/api/auth/me` | GET | ✓ | ✓ | Bearer | Profile + permissions |

**Errors**: `{"error": code, "message"}` — both clients map via i18n `errors.*`.

## Organizations / homes

| Endpoint | Method | Web | Flutter | RBAC |
|----------|--------|-----|---------|------|
| `/api/account/organizations` | GET | ✓ | ✓ | Member |
| Platform routes `?org=` | query | `home.query()` | `AppState.query()` | Org scope |

## Device registry (platform)

| Endpoint | Method | Web | Flutter | RBAC |
|----------|--------|-----|---------|------|
| `/api/platform/my/devices` | GET | ✓ | ✓ | `device.view` |
| `/api/platform/my/views` | GET | ✓ | ✓ | |
| `/api/platform/my/devices/{id}/view` | GET | ✓ | ✓ | |
| `/api/platform/my/summary` | GET | ✓ hero | ✓ hero | |
| `/api/platform/my/devices/{id}` | PATCH | ✓ settings | ✓ | Owner rules |
| Hub children/modules | various | ✓ `views.js` | ✓ | |

No second registry in clients; device_id is global.

## Telemetry

| Endpoint | Method | Web consumer | Web hero | Flutter hero | Flutter device |
|----------|--------|--------------|----------|--------------|----------------|
| Live values | SSE `/api/platform/my/stream` | ✓ | ✓ | ✓ `live.dart` | ✓ |
| `…/history?tag=&hours=` | GET | ✓ chart | — | — | ✓ chart |
| `…/telemetry/latest` | GET | — | (API ready) | ✓ `HeroApi` | — |
| `…/telemetry/history` | GET | — | — | ✓ façade | — |

**Gap**: Web hero does not yet chart Phase 7 telemetry history (mobile façade only). Consumer chart uses legacy history endpoint.

## Unified alarms (Phase 7.1)

| Endpoint | Method | Web hero | Flutter hero | RBAC |
|----------|--------|----------|--------------|------|
| `/api/alarms/unified` | GET | ✓ | ✓ | `device.view` |
| Query | | `active_only`, `limit` | same | pagination `offset` on Flutter only |

## Alarm actions (do not merge engines)

| Source | Ack route | Web hero | Flutter hero |
|--------|-----------|----------|--------------|
| Plant | `POST /api/alarms/{id}/ack` | ✓ | ✓ |
| Telemetry | `POST …/devices/{id}/alarms/{id}/acknowledge` | ✓ | ✓ |
| Telemetry resolve | `POST …/resolve` | — | ✓ API only |

Engineer **`frontend/`** uses plant routes only (`api/alarms/...`), not unified list.

## Events

| Endpoint | Method | Web hero | Flutter hero |
|----------|--------|----------|--------------|
| `/api/platform/my/events` | GET | ✓ | ✓ |

## Commands

| Endpoint | Method | Web | Flutter |
|----------|--------|-----|---------|
| `POST /api/control/write` | POST | ✓ `more.command` | ✓ | `device.view` + control policy |
| `GET …/devices/{id}/commands` | GET | ✓ device + hero | ✓ | Lifecycle from hub |

Web and Flutter check `result === "applied"` (or equivalent) before showing success.

## Platform security alerts (not unified alarms)

| Endpoint | Web | Flutter |
|----------|-----|---------|
| `GET /api/platform/my/alerts` | ✓ | ✓ |
| Seen/clear | ✓ | ✓ |

## Engineer web (`frontend/`) — separate contract

Uses plant data APIs: `api/alarms`, `api/samples`, `api/tags`, WebSocket `api/ws`, etc. Documented in `docs/frontend.md`. Not required to match `app/` paths; same **login** and **`/api/control/write`** for commands.

## Pagination / errors

- Unified alarms: `limit`/`offset` (backend max 2000).
- Events: `limit` query.
- Commands list: per-device `limit` (hero aggregates max 20 devices × 5).

## Missing endpoints (documented, not invented)

| Need | Status |
|------|--------|
| Global command feed | Not in API; clients aggregate |
| Push token register | Not in API |
| Web hero telemetry charts | Client gap; API exists on hub |