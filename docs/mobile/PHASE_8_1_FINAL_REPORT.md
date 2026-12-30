# Phase 8.1 — Final report (Web + Flutter alignment)

Date: 2026-12-17

## 1. Web application location and technology

| Surface | Path | Stack |
|---------|------|-------|
| **Customer IOT HERO web** | `app/` | HTML + ES modules, hash router, no build step |
| **Engineer operations web** | `frontend/` | Same pattern; served at `/` |
| Served by | `backend/server.py` (`hub-api`) | FastAPI + static mounts |

## 2. Web architecture summary

- **Routing**: `location.hash` (`#/home`, `#/hero/alarms`, …).
- **API**: `app/js/core.js` centralized client with refresh coalescing.
- **State**: Page-local + `live()` SSE; no Redux.
- **UI**: `h()` DOM builder, `app/css/app.css`, sections/cards/chips aligned with mobile kit concepts.
- **Industrial add-on**: `app/js/hero.js` (Phase 8.1).

## 3. Flutter architecture summary

- **Package**: `titiswitch` in `mobile/`.
- **State**: `ChangeNotifier` `AppState`.
- **Consumer**: `lib/screens/` (parity with `app/`).
- **Industrial**: `lib/hero/` (parity with `app/js/hero.js`).
- **API**: `lib/core/api.dart`.

## 4. Shared Backend architecture

Single **hub-api** process: auth, RBAC, platform registry, plant data plane, Phase 7 telemetry hub, unified alarm **read** API, control-safety layer for writes. PostgreSQL + TimescaleDB. No client-side registries.

## 5. Existing API compatibility

| Area | Web `app/` | Flutter | Assessment |
|------|------------|---------|------------|
| Auth / refresh | ✓ | ✓ | **PASS** |
| Platform devices | ✓ | ✓ | **PASS** |
| Control write | ✓ | ✓ | **PASS** |
| Hero unified alarms | ✓ (8.1) | ✓ | **PASS** |
| Hero events/commands | ✓ (8.1) | ✓ | **PASS** |
| Telemetry Phase 7 history | — | façade only | **CONDITIONAL** |
| Engineer plant alarms | `frontend/` only | — | **PASS** (separate role) |

## 6. Authentication and RBAC compatibility

**PASS** — same endpoints and server enforcement; storage semantics differ by client (see `PHASE_8_1_AUTH_RBAC.md`).

## 7. Device-management compatibility

**PASS** — shared `PATCH` name, room, hub children; SSE refreshes views. Groups via org groups API on both.

## 8. Telemetry compatibility

**CONDITIONAL** — live values consistent via SSE/view; consumer charts use `history?tag=`; Phase 7 `telemetry/history` not yet in web hero UI.

## 9. Alarm and event compatibility

**CONDITIONAL** — hero web/mobile share unified read + ack paths; security **alerts** remain separate from telemetry alarms; engineer web uses plant alarm API only.

## 10. Command compatibility

**PASS** — same `POST /api/control/write` and per-device `commands` log; success gated on hub `result`.

## 11. Realtime synchronization status

**CONDITIONAL** — device/security alert SSE **PASS**; hero alarms/events rely on REST refresh (**gap** documented).

## 12. Design-system alignment

| Element | Alignment |
|---------|-----------|
| Brand | **IOT HERO** `app.title` + mobile + hero suite naming |
| Colors / accent | Shared accent picker pattern (web `setAccent`, mobile theme) |
| Typography | Vazirmatn + Arial/B Yekan (`test_web_and_flutter_share_b_yekan_and_arial`) **PASS** |
| i18n | Byte-identical `app/i18n` ↔ `mobile/assets/i18n` **PASS** |
| Status chips | Web `chip` / mobile `WebChip` — similar semantics |
| RTL | `dir=rtl` on fa **PASS** (not visually QA’d this session) |
| Engineer UI | ISA-101 grey (`frontend/`) — intentional divergence for control room |

## 13. Tests executed and results

| Test | Result |
|------|--------|
| `tests/frontend/test_clients_agree.py` | **PASS** |
| `tests/frontend/test_hero_client_parity.py` | **PASS** |
| `tests/frontend/test_mobile_api.py` | **PASS** (implicit via clients_agree) |
| Manual e2e cross-platform | **NOT TESTED** |
| `flutter test` | **NOT TESTED** on audit host |

## 14. Files created or modified

**Created**

- `app/js/hero.js`
- `tests/frontend/test_hero_client_parity.py`
- `docs/mobile/PHASE_8_1_*.md` (7 files)

**Modified**

- `app/js/main.js` — `#/hero` routes
- `app/js/views.js` — Me → IOT HERO suite link

## 15. Remaining gaps

- Web/mobile hero: telemetry charts on `telemetry/history`
- Realtime unified alarms/events
- Engineer `frontend` exposure to unified API (optional product decision)
- Push notifications e2e
- Manual cross-client validation checklist

## 16. Recommended next steps

1. Run manual e2e scenarios (12-item table in `PHASE_8_1_CROSS_PLATFORM_TESTS.md`).
2. Add telemetry history charts to `app/js/hero.js` and mobile hero (shared time ranges).
3. Extend SSE with alarm/event hints (additive backend).
4. Keep pytest parity tests green when adding hero API calls.

---

**Stop**: Phase 8.1 audit and alignment deliverables complete. Phase 9 not started. Await authorization for the next implementation increment.