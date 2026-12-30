# Phase 8.3 — Security and RBAC audit

## Authentication

| Check | Web `app/` | Flutter | Assessment |
|-------|------------|---------|------------|
| Login | POST `/api/auth/login` | Same | **PASS** |
| Refresh rotation | Single-flight | Single-flight | **PASS** |
| Token in URLs | No | No | **PASS** |
| Refresh storage | localStorage | Secure store | **PASS** |
| Logout clears tokens | Yes | Yes | **PASS** |

## Authorization

All privileged operations hit hub-api; clients do not embed MQTT or device admin secrets. Hero alarm ack and relay writes require server approval.

| Risk | Mitigation |
|------|------------|
| Client-only UI hiding | Server RBAC on every route |
| Cross-account device access | 404 on foreign `device_id` |
| Unified alarm plant rows | `_alarm_visible` server-side |

## Logging

No access tokens logged in hero modules. API client redaction patterns unchanged.

## Tests

Static route parity (`test_clients_agree`, `test_mobile_api`), integration `test_cross_account_threshold_denied` (Phase 7).

No security regressions introduced in Phase 8.3 (custom range is read-only).