# Phase 8.1 — Authentication and RBAC alignment

## Same account model

All clients authenticate against **one user store** (PostgreSQL via `hub-api`):

- Username/password (+ MFA when enabled)
- JWT access + rotating refresh tokens
- Organization membership for platform devices (`/api/account/organizations`)

A user **cannot** gain plant `tag.write` or `config.edit` by using the mobile app instead of the web app, or vice versa. Each HTTP request is authorized by `backend/deps.require(...)` and `backend/rbac.py`.

## Client session differences (behavioral, not security boundaries)

| Client | Access token | Refresh storage | Tab/app close |
|--------|--------------|-----------------|---------------|
| `frontend/` | Memory | `sessionStorage` | Session ends when tab closes |
| `app/` | Memory | `localStorage` `app.refresh` | Persists across browser restarts |
| `mobile/` | Memory | Secure store `refresh` | Persists until logout |

Idle timeout and admin session revoke apply on the server regardless of client.

## Permission surfaces

### Customer (`app/` + `mobile/`)

- Device list/write: platform RBAC on org membership and levels (`screens/members`, `levels.js`).
- `POST /api/control/write`: server checks tag enablement, range, rate, interlocks.
- Unified alarms read: `device.view` on platform devices (+ plant rows filtered by `_alarm_visible` for users with plant scope).
- Plant alarm ack via unified: requires same rights as `POST /api/alarms/{id}/ack` (typically `alarm.ack` / plant visibility).
- Telemetry alarm ack: platform route checks device ownership.

### Engineer (`frontend/`)

- Menu built from permissions in `main.js` (`data.read`, `alarm.ack`, `tag.write`, …).
- No `/api/platform/my/*` in primary flows — different job role.

## Verification checklist

| Check | Result |
|-------|--------|
| Same login endpoint | **PASS** (`test_clients_agree`) |
| Same control write endpoint | **PASS** (`test_customer_surfaces_share_the_write_and_device_routes`) |
| Refresh rotation single-flight | **PASS** (implemented both clients) |
| Client-only “admin” flags | **PASS** — none found in hero modules |

## Risks

| Risk | Severity | Mitigation |
|------|----------|------------|
| Unified alarm read with weak plant visibility | Low | Server filters `plant_to_unified` with `_alarm_visible` |
| Showing ack button when server will 403 | Low | Show error toast/snackbar on failure; no optimistic ack in hero web/mobile |
| Local LAN write bypassing hub | By design | Signed local keys; still not MQTT credentials in app |