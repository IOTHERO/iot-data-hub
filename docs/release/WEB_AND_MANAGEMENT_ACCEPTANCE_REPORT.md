# Package C2 — Web & Management Systems Acceptance

**Date:** 2026-12-19  
**Verdict:** **CONDITIONAL** — customer Hero **browser SAT improved** (C2b); ops/maker browser **open**; manufacturer panel **CODE COMPLETE** (static). See **`WEB_BROWSER_SAT_REPORT.md`**.  
**IOT HERO:** **NOT COMPLETE**

---

## 1. Managerial summary

The product ships **four UIs on one hub**: customer smart home (`app/`), customer IOT HERO industrial suite (same `app/`, `#/hero/*`), engineering **Data Hub** (`frontend/` at `/`), and **maker** panel (`maker/` at `/maker/`). Package C2 confirms **unified customer alarms** use `GET /api/alarms/unified` with **source-aware ack** (platform telemetry vs plant); engineering alarms remain the **plant model** on `/api/alarms` and `#/alarms` — intentionally separate.

**Automated frontend tests: 59/59 PASS** (after adding hero alarm filter parity + ack-route tests). **Hub on 8010 is up** (health OK); no hub restart or env changes were made. **C2b (2026-12-19)** closed **ACTIVE alarm ack**, **invalid / >31d chart PNGs**, and **valid charts** in browser. **SSE reconnect** remains **PARTIAL**; **maker/engineering login SAT** **BLOCKED** on credentials.

**Manufacturer/product workflows** exist in **`maker/` + `backend/api/maker.py` + platform DB** (products, versions, production batches, device lifecycle, firmware jobs, support tickets). There is **no separate duplicate registry**; provisioning uses `hub-provision` and platform device records.

---

## 2. Actual changes (Package C2)

| File | Change |
|------|--------|
| `app/js/hero.js` | **Active-only filter** on unified alarms (parity with Flutter `alarms_screen.dart`) |
| `tests/frontend/test_hero_client_parity.py` | Tests for `hero.active_only` UI and **ack route by source** |
| `scripts/phase102b_api_evidence.py`, `phase102b_post_ack.py` | C2b API evidence (no secrets) |
| `docs/release/WEB_BROWSER_SAT_REPORT.md` | C2b browser matrix |

---

## 3. Customer Web (`app/`)

### Routes (hash router — `app/js/main.js`)

| Area | Routes | APIs (representative) |
|------|--------|----------------------|
| Smart home | `#/home`, devices, scenes, automations, me, access | `/api/platform/my/*` |
| IOT HERO | `#/hero`, `#/hero/alarms`, `events`, `commands`, `charts` | Unified alarms, platform events/commands, telemetry history |
| Push | `#/push-settings` | `/api/platform/my/push-tokens`, push-deliveries |
| Auth | `#/login`, signup, verify | `/api/auth/*` |

### Workflow acceptance matrix

| Workflow | Classification | Automated | Browser | Notes |
|----------|----------------|-----------|---------|-------|
| Auth / session / logout | **TESTED** | `tests/frontend/test_app.py`, static CSP | **PASS** Phase 9.7.1 F5 reload | |
| Tenant / account isolation | **TESTED** | API e2e Phase 9.7 | **PASS** API 404 cross-account | |
| Hero dashboard / summary | **CODE COMPLETE** | Parity tests | **PASS** PNG 9.7.1 | |
| Unified alarms list | **CODE COMPLETE** | `test_hero_client_parity` | **PASS** list PNG | Uses **`/api/alarms/unified` only** for list |
| Alarm **ack** (ACTIVE) | **TESTED** | Ack routes in pytest | **PASS** | C2b — `phase820` ingest + browser; `phase102b-evidence/` |
| Alarm filter active/all | **PARTIAL** | Parity test | **PARTIAL** | Toggle in DOM; hidden checkbox blocks automation |
| Plant alarm ack from customer | **CODE COMPLETE** | Routes to `/api/alarms/{id}/ack` when `source===plant` | N/A | Non-plant sources show `hero.plant_ack_web` toast |
| Events / commands | **CODE COMPLETE** | Parity | **PASS** PNG empty commands | |
| Telemetry charts (presets) | **TESTED** | `test_hero_telemetry_range` | **PASS** 24h PNG | |
| Custom date range validation | **TESTED** | JS + pytest + C2b PNGs | **PASS** | Invalid and >31d messages in browser |
| Push settings | **TESTED** | `test_push_settings.py` | Not re-run | |
| SSE live stream | **CODE COMPLETE** | `core.js` `live()` 3s reconnect loop | **PARTIAL** | C2b CDP network offline/online; event log not closed |
| SSE reconciliation | **PARTIAL** | Hero pages refetch on stream types | **NOT TESTED** | No server-side replay; refetch-on-event by design |
| i18n fa/en | **TESTED** | `test_app.py`, mobile sync | **PASS** | |
| Responsive / error states | **PARTIAL** | Static patterns | Chrome partial | |

### Alarm API separation (verified)

- **Customer unified list:** `GET /api/alarms/unified?active_only=…` (`hero.js`).
- **Platform telemetry ack:** `POST /api/platform/my/devices/{id}/alarms/{id}/acknowledge`.
- **Plant ack (when unified item is plant-sourced):** `POST /api/alarms/{id}/ack`.
- **Does not** replace engineering `#/alarms` or YAML plant alarm engine.

---

## 4. Engineer / Operations (`frontend/` at `/`)

| Workflow | Classification | Evidence |
|----------|----------------|----------|
| Plant/device monitoring | **CODE COMPLETE** | Dashboard, tags, WebSocket `/api/ws` |
| Plant alarms (ack/shelve) | **CODE COMPLETE** | `frontend/js/views/alarms.js` → plant `/api/alarms` |
| Events / history | **CODE COMPLETE** | Standard hub views |
| Device connectivity / driver status | **CODE COMPLETE** | Device status in hub model |
| Modbus/MQTT diagnostics | **PARTIAL** | Commissioning tools (`hub-commission`); UI varies by feature |
| RBAC / scopes | **TESTED** | Backend/API tests; engineering login separate from `/app/` |
| Live updates | **CODE COMPLETE** | WebSocket; separate from customer SSE stream |
| Platform monitor (`/api/system/platform`) | **CODE COMPLETE** | Documented features-and-status §6 |

**Preserved:** Operations **does not** use customer `#/hero`; plant alarm model unchanged.

---

## 5. Manufacturer / product / equipment (`maker/` + platform API)

| Workflow | Status | Implementation |
|----------|--------|----------------|
| Manufacturer org & roles | **CODE COMPLETE** | `maker/` RBAC; `backend/api/maker.py` |
| Product / model definitions | **CODE COMPLETE** | Platform templates, versions, draft→publish |
| I/O, protocols, parameters | **CODE COMPLETE** | Product editor; `hub/platform/template` |
| Device identity / serial / QR / claim | **CODE COMPLETE** | Production batches, labels; claim in customer app |
| Device ↔ product ↔ manufacturer | **CODE COMPLETE** | DB platform devices; RLS |
| Provisioning (line) | **CODE COMPLETE** | `hub-provision`, `simulators/factory_board.py` |
| Firmware versions / OTA jobs | **CODE COMPLETE** | Maker firmware UI + hub releases; device OTA separate SAT |
| Tenant ownership | **CODE COMPLETE** | Org/home model; not duplicated in maker |
| Static panel quality | **TESTED** | `tests/frontend/test_maker.py` |
| Browser SAT maker | **OPEN** | Not run in C2 |

**Unresolved product decisions (not software defects):** Subscription billing depth, iOS maker N/A, hardware modules not yet in catalog — see `docs/device_catalog.xlsx` planning note.

---

## 6. Test evidence (executed 2026-12-19)

| Command | Result |
|---------|--------|
| `pytest tests/frontend -q` | **59 passed** (~6 s) |
| `GET http://127.0.0.1:8010/api/health` | **ok**, db true, 12 devices |
| `scripts/check.py --quick --offline` | Not re-run (no backend changes in C2) |
| Package D0 integration pytest (`-m integration`) | **449 passed, 2 errors** — see `REGRESSION_STABILIZATION_REPORT.md` §3b |
| Browser Chrome SAT | **C2b** — `WEB_BROWSER_SAT_REPORT.md`, `.phase85/phase102b-evidence/` |

---

## 7. Remaining gaps (browser / service)

| Gap | Gate | Action |
|-----|------|--------|
| Acknowledge **ACTIVE** unified alarm in UI | Browser | Raise or wait for ACTIVE telemetry/plant alarm; click Ack |
| SSE offline → reconnect in Chrome | Browser | DevTools offline; confirm stream reconnect + hero refetch |
| Custom range invalid/>31d **screenshots** | Browser | Submit bad `datetime-local` on `#/hero/charts` |
| Engineering WebSocket reconnect | Browser | Optional ops SAT |
| Maker panel full browser walk | Browser | `/maker/` authenticated session |

**External:** Staging credentials for automated browser login scripts; no secrets stored in repo.

---

## 8. Recommended next package

1. **Package C2b (browser SAT window)** — one Chrome session with existing 8010 hub: ack (needs ACTIVE alarm), SSE disconnect, date-range errors; attach PNGs to `.phase85/`.
2. **Package C / C1 continuation** — Android G-build + G1–G4 FCM (blocked on CDN/Firebase/device).
3. **Cross-package** — when integration pytest completes, record exit code in tracker.

**Do not declare IOT HERO production-ready** without device FCM, fresh APK, and closed browser matrix above.

---

## 9. Phase 16 — Software readiness (2026-12-20)

| Surface | Software verification |
|---------|----------------------|
| Customer `/app/` static + i18n | **59** frontend pytest **PASS** |
| Maker `/maker/` | `test_maker.py` + maker API tests **PASS** |
| Engineering `/` | Covered by frontend suite |
| Browser SAT (C2b) | **Historical** — not re-run P16; optional SW-03 |
| Product acceptance | **NOT** claimed — EXEC stage for FCM/HIL/prod |