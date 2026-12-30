# Phase 8 — Authentication and security

## Tokens

- Access + refresh tokens stored via `Store` (platform secure storage where available).
- Passwords are **not** persisted after login.
- `Api` attaches Bearer token; on 401 attempts refresh; on failure clears session.
- Logs must not print tokens (existing redaction patterns in hub; mobile avoids logging headers).

## Session lifecycle

- Logout clears tokens and cached sensitive data (`api.logout`).
- Expired session returns user to login (`screens/login.dart`).

## Authorization

- All writes go through hub APIs (`control/write` with RBAC).
- Hero alarm acknowledge calls server routes; failures surface as SnackBar — no optimistic “success”.
- Client-side UI hiding is **not** a security boundary; server enforces RBAC.

## MQTT and device secrets

- Mobile does **not** embed MQTT broker credentials or device provisioning secrets.
- Local Wi‑Fi control uses per-device keys already provisioned (`local.dart`), separate from MQTT.

## TLS

- User-approved hub certificates via `TrustedCerts` (`core/tls.dart`).

## Phase 8 additions

- No new secrets in `lib/hero/`.
- Unified alarms read uses same JWT as the rest of the app.