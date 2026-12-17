# Phase 8.1 — Web application audit

## Web surfaces in this repository

IOT HERO is served by **one hub process** (`hub-api`) but ships **two distinct web UIs** plus mobile clients:

| Root | URL (typical) | Audience | Docs |
|------|---------------|----------|------|
| **`frontend/`** | `https://hub:8000/#/overview` | Plant engineers, operators | `docs/frontend.md` |
| **`app/`** | `https://hub:8000/app/#/home` | Home / platform device owners | `mobile/README.md` (shared API) |
| **`mobile/`** | Native APK/IPA | Same as `app/` + industrial hero suite | `docs/mobile/PHASE_8_*.md` |
| **`android/`** | WebView shell | Loads **`app/`** only | `tests/frontend/test_clients_agree.py` |

Phase 8.1 treats **`app/` + `mobile/`** as the paired **IOT HERO customer platform** clients, and **`frontend/`** as the **operations / plant** web client on the same backend.

## `frontend/` — engineer dashboard

| Aspect | Detail |
|--------|--------|
| Language | Plain ES modules (no build, no npm) |
| Entry | `frontend/index.html`, `js/main.js` hash router |
| API client | `frontend/js/api.js` — Bearer, refresh in `sessionStorage`, `api('api/…')` paths |
| Auth | Same `POST /api/auth/login`, `api/auth/refresh`; MFA, idle logout |
| State | `store.js` + event bus; WebSocket live samples and alarms |
| Permissions | Menu gated by RBAC (`data.read`, `alarm.ack`, `tag.write`, …) |
| Alarms | **Plant engine only**: `GET api/alarms`, ack `POST api/alarms/{id}/ack` — **not** unified API |
| Telemetry | Plant tag model: overview, device tags, trends `api/samples`, configs |
| Commands | `POST api/control/write` with interlocks / two-person confirm |
| Design | ISA-101 calm grey, `frontend/css/app.css`, `frontend/i18n/` (~830 keys) |
| RTL | Persian default; B Yekan / Vazirmatn fallback |

## `app/` — customer web application

| Aspect | Detail |
|--------|--------|
| Language | Plain ES modules |
| Entry | `app/index.html`, `app/js/main.js` hash router |
| API client | `app/js/core.js` `api(method, path, body)` |
| Auth | `POST /api/auth/login`, `/api/auth/refresh`; refresh in `localStorage` (`app.refresh`) |
| State | In-memory access token; live via **SSE** `GET /api/platform/my/stream` |
| Devices | `GET /api/platform/my/devices`, `views`, `devices/{id}/view` |
| Control | `POST /api/control/write` (tag `platform.devices.{id}.{key}`) — same as Flutter |
| History | `GET …/devices/{id}/history?tag=&hours=24` (consumer chart, not Phase 7 `telemetry/history`) |
| Alarms (security) | `GET /api/platform/my/alerts` (PIR, smoke, …) — **not** telemetry threshold alarms |
| Groups | `GET /api/platform/organizations/{org}/groups` |
| i18n | **`app/i18n`** mirrored byte-identically to **`mobile/assets/i18n`** |
| Design | `app/css/app.css`, glass / card UI, shared accent tokens with mobile |

### Phase 8.1 addition — industrial hero on web

- **`app/js/hero.js`** — dashboard, unified alarms, events, command center (same routes as `mobile/lib/hero/`)
- Routes: `#/hero`, `#/hero/alarms`, `#/hero/events`, `#/hero/commands`
- Entry: **Me → IOT HERO suite** (mirrors Flutter Me link)

## Flutter (`mobile/`)

| Aspect | Detail |
|--------|--------|
| Package | `titiswitch` |
| Consumer UX | `lib/screens/*` — parity with `app/` |
| Industrial UX | `lib/hero/*` — parity with `app/js/hero.js` |
| API | `lib/core/api.dart` |
| Live | `lib/core/live.dart` — same SSE stream as `app/js/core.js` `live()` |
| Tests | `mobile/test/*`; route parity `tests/frontend/test_mobile_api.py` |

## Phase 8 documentation read

All `docs/mobile/PHASE_8_*.md` files were produced in Phase 8 and remain the baseline for hero mobile; this audit extends them with web alignment.

## Compatibility risks (summary)

1. **Two alarm UX models on web**: engineer `frontend` plant alarms vs customer hero **unified** list — intentional; engines not merged.
2. **History endpoints**: consumer `…/history?tag=` vs Phase 7 `…/telemetry/history?parameter_key=` — different contracts; values should match hub mapping but clients are not byte-identical.
3. **Engineer web lacks platform hero screens** — operators with only `data.read` on plant tags may use `frontend`; platform owners use `app`/mobile hero.
4. **Token storage**: `sessionStorage` (frontend) vs `localStorage` + secure store (app/mobile) — same JWT, different persistence semantics.