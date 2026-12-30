# Phase 8.1 — Cross-platform test plan

## Test layers

| Layer | What runs | Phase 8.1 result |
|-------|-----------|------------------|
| **Static route parity** | pytest `test_clients_agree`, `test_mobile_api`, `test_hero_client_parity` | **PASS** (executed) |
| **Translation parity** | `test_mobile.py`, `test_customer_web_and_flutter_share_translations` | **PASS** |
| **Mock/unit** | Flutter `mobile/test/*` | **NOT RUN** (no Flutter SDK on audit host) |
| **Backend integration** | Manual against `hub-sim` + `hub-api` | **NOT TESTED** this session |
| **E2E Web + Mobile** | Same account, two browsers/emulator | **NOT TESTED** this session |

## Automated scenarios (static)

1. Login route shared — **PASS** (`test_the_four_signed_in_clients_share_login`)
2. Control write + devices route — **PASS** (`test_customer_surfaces_share_the_write_and_device_routes`)
3. Hero industrial routes web ↔ Flutter — **PASS** (`test_hero_client_parity.py`)
4. All app JS API paths exist on hub — **PASS** (`test_engineer_maker_and_customer_web_call_only_hub_routes`)

## Manual integration scenarios (required for PASS e2e)

Use one hub, one platform user with at least one relay device.

| # | Scenario | Steps | Pass criteria |
|---|----------|-------|---------------|
| 1 | Same account login | Sign in on `/app/` and mobile | Same org/devices visible |
| 2 | Device rename web → mobile | PATCH name on web, reopen device on mobile | Name matches |
| 3 | Device rename mobile → web | PATCH on mobile | Web shows new name after refresh/SSE |
| 4 | Relay mobile → web | Toggle on mobile | Web state matches after SSE |
| 5 | Relay web → mobile | Toggle on web | Mobile matches |
| 6 | Ack alarm web → mobile | Ack telemetry alarm on `#/hero/alarms` | Gone or acked on mobile hero |
| 7 | Ack alarm mobile → web | Ack on Flutter hero | Same on web |
| 8 | Telemetry | Compare device reading web vs mobile | Same value/unit/timestamp |
| 9 | Events | Trigger device event | Appears on both hero event lists |
| 10 | Command log | Write relay | Same lifecycle string on device command log |
| 11 | RBAC | User without write tries relay | 403 both clients |
| 12 | Logout | Logout one client | Other session independent (refresh until revoke) |

Record environment (hub version, device ids) when executing.

## Suggested CI follow-up

- Optional Playwright on `app/` hero routes against `hub-api` in dev mode.
- Keep Flutter integration tests mocked; label clearly in reports.

## Separation of claims

- **Static verification** ≠ live hub test.
- **hub-sim** tests driver behavior; mobile E2E still needs API process + login.