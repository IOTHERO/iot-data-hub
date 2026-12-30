# Phase 9.0 — IOT HERO operational readiness and product completion (assessment)

**Date:** 2026-12-17  
**Branch (reference):** `platform` @ `f9284b3` (remote); Phase 8.17–8.22 fixes local on `app/js/` (+ scripts/tests)  
**Acceptance hub (unchanged this phase):** `http://127.0.0.1:8010`, `.phase85/db`, `HUB_CONTROL_ENABLED=false`  
**Scope:** Assessment and roadmap only — no feature implementation, no hub restart, no migrations, no commits.

---

## 1. Executive summary

IOT HERO is a **real, shared-backend product slice**: industrial monitoring and light control for platform devices, exposed through **Customer Web** (`app/`, hash router, ES modules) and **Flutter** (`mobile/lib/hero/`), both talking to the same FastAPI hub. **Operations Web** (`frontend/`) remains a separate engineer contract (plant alarms, tags, WebSocket). Phase 8 delivered unified alarms (plant + telemetry), platform events, SSE live samples, telemetry history charts on web, aggregated command visibility, RBAC-shaped APIs, and strong **static parity tests**.

**Phase 8.22 software acceptance was CONDITIONAL** (documented blockers: live applied commands, FCM, APK/device SAT, formal Chrome, SSE stress). Phase 9.0 confirms that the **core architecture is sound** and CI-friendly, but **operational readiness for customer rollout** still depends on closing acceptance gaps, mobile build/delivery, and a small set of **client parity and UX** items—not on redesigning backend or protocols.

**Phase 9.0 verdict:** **CONDITIONAL** — assessment complete; product ready for phased hardening (9.1+) once authorized. Not **PASS** until live control SAT, mobile artifact + device evidence, and agreed parity items are closed.

---

## 2. Current architecture and verified capabilities

### 2.1 Logical architecture

```mermaid
flowchart LR
  subgraph clients
    CW[Customer Web app/]
    FL[Flutter mobile/]
    OW[Operations frontend/]
  end
  subgraph hub_api[hub-api FastAPI]
    AUTH[auth / RBAC]
    PLAT[platform / my]
    TEL[telemetry_hub]
    UAL[unified_alarms]
    CTL[control safety]
    PUSH[push tokens]
    SSE["SSE /api/platform/my/stream"]
  end
  subgraph data
    PG[(PostgreSQL / TimescaleDB)]
  end
  subgraph field
    DRV[drivers MQTT Modbus OPC UA …]
    ING[native device ingest]
  end
  CW --> AUTH
  FL --> AUTH
  OW --> AUTH
  CW --> SSE
  FL --> SSE
  CW --> PLAT
  FL --> PLAT
  CW --> UAL
  FL --> UAL
  CW --> CTL
  FL --> CTL
  FL --> PUSH
  PLAT --> PG
  TEL --> PG
  UAL --> PG
  DRV --> PG
  ING --> PG
  OW --> PG
```

### 2.2 Customer Web — IOT HERO (`app/js/hero.js`, `hero_telemetry.js`)

| Capability | Status | Evidence |
|------------|--------|----------|
| Hero dashboard (summary + alarm count) | **Verified** | Phase 8.22 embedded browser + smoke |
| Unified alarms list + ack (plant / telemetry) | **Verified** | 8.21 `draw()` fix; live list on 8010 |
| Platform events timeline | **Verified** | 8.22 regression |
| Command center (aggregate per-device API) | **Verified** | Empty state with control off; API PASS |
| Telemetry charts (Phase 7 history API) | **Verified** | `hero_telemetry.js`; 8.18–8.22 charts route |
| SSE fan-in (`handleHeroStream`) | **Partial** | Alarms/events refetch; `samples` on device route; no replay |
| Consumer app (home, devices, scenes, local LAN) | **Pre-existing** | Not re-audited in 9.0; separate from hero suite |

Entry: **Me → IOT HERO**; routes `#/hero`, `#/hero/alarms|events|commands|charts`.

### 2.3 Flutter — IOT HERO (`mobile/lib/hero/`)

| Capability | Status | Evidence |
|------------|--------|----------|
| Hero hub, onboarding, dashboard | **Implemented** | Code + `flutter test` 40/40 |
| Alarms (unified, ack, active-only filter) | **Implemented** | Richer than web (filter, resolve API unused in UI parity doc) |
| Events | **Implemented** | Live bus + pull-to-refresh |
| Commands aggregate | **Implemented** | Pull-to-refresh; no SSE refresh |
| Telemetry chart screen + custom range | **Implemented** | `telemetry_chart_screen.dart`, unit tests |
| Push token registration | **Implemented** | `push.dart` → `/api/platform/my/push-tokens` |
| SSE live bus | **Implemented** | `live.dart` + `HeroLiveBus` |

### 2.4 Backend (preserved contracts)

| Area | Notes |
|------|--------|
| Platform registry | `/api/platform/my/devices`, `views`, `summary` — org scope via `?org=` |
| Telemetry | `telemetry/latest`, `telemetry/history` (UTC range, limit); legacy device history retained for consumer charts |
| Alarms | **Two engines** (plant + telemetry) + **unified** `GET /api/alarms/unified` |
| Events | `GET /api/platform/my/events` |
| Commands | `POST /api/control/write` (safety layer); `GET …/devices/{id}/commands` |
| SSE | `GET /api/platform/my/stream` — `samples`, `status`, hints (`telemetry_alarm`, `platform_event`, `command`, …) |
| Push | `push.py` — token CRUD + preferences (requires migration 0026 on DB) |
| Tenant isolation | Foreign `device_id` → **404** (ingest, platform, unified alarms) |

TiTi / Hero **MQTT ingest and topic shapes** were not modified in Phase 8; Phase 9 must not change them without a written compatibility note.

---

## 3. Phase 8.22 CONDITIONAL acceptance — carried limitations

These remain **open product risks** entering Phase 9:

| # | Limitation | Impact |
|---|------------|--------|
| L1 | **Live applied command lifecycle** not exercised on acceptance hub (`HUB_CONTROL_ENABLED=false`) | Operators cannot sign off “command works” on 8010 |
| L2 | **FCM / real push** not tested (`HUB_FCM_SERVER_KEY`, device tokens) | No production-grade mobile alerting |
| L3 | **Debug APK / physical Android SAT** blocked (Gradle AGP 9.1.0 resolve, pub.dev 403 on workstation) | No device-native evidence on this host |
| L4 | **Formal Chrome** SAT optional; embedded browser used for 8.18–8.22 | Residual browser-specific risk |
| L5 | **SSE reconnect stress** and command-hint refresh on hero commands (web) **partial** | UX under flaky networks unproven |
| L6 | **No SSE replay** (by design) | After long offline gap, lists need manual navigation or REST poll |

Phase 8 **met** for software: mounting, fixture device, telemetry/history/alarms/events APIs, global control gate, CI command lifecycle (`test_ingest_api`), 93-test regression batch (8.22).

---

## 4. Incomplete customer-facing workflows

### 4.1 Customer Web

| Workflow | Gap | Severity |
|----------|-----|----------|
| Send control from hero command center | Commands page is **read-only** aggregate; writes only via device/scene flows | Low (by design) |
| Ack all alarm types | Web warns on unsupported plant ack paths (`hero.plant_ack_web`) | Medium |
| Resolve telemetry alarm | **Flutter API only**; web has acknowledge, not resolve | Low–Medium |
| Alarm list filters | Web: active-only fixed; Flutter: **active-only chip** | Low |
| Command list live update | Web **no** `onHeroLive` on `heroCommands()`; Flutter has manual refresh only | Medium |
| Push notifications | **No** web push registration in `app/` | Medium (if web push required) |
| Offline / session recovery | `core.js` refresh + 3s SSE backoff; no hero-specific offline queue | Low |
| Claim / onboard industrial device | Consumer claim flows exist; hero onboarding is informational | Low |

### 4.2 Flutter

| Workflow | Gap | Severity |
|----------|-----|----------|
| Command list live update | No subscription to `command` SSE hint on commands screen | Medium |
| FCM delivery | Registration code present; **e2e delivery NOT TESTED** | High for ops |
| iOS build / TestFlight | Windows dev host; **not assessed here** | Medium |
| Notifications in widget tests | `LateInitializationError` logged (Firebase not init in test) | Low (test hygiene) |
| Hero vs home navigation | Industrial suite nested under Me; not default landing | Product (not defect) |

### 4.3 Shared operational gaps

| Area | Gap |
|------|-----|
| Device management | Rename/settings via PATCH; no hero-specific fleet admin (maker panel separate) |
| Telemetry | Latest API used on mobile; web device view uses SSE + legacy history where applicable |
| Alarms | Pagination: Flutter supports `offset`; web single page `limit=200` |
| Events | Web `limit=100`; Flutter `150` — minor inconsistency |
| Audit visibility | No customer-facing audit log screen (engineer web has audit) |
| Multi-org | Org switch via home; hero queries use `home.query()` / `AppState.query()` — must stay tested |

---

## 5. API consistency and Web / Flutter parity

**Enforced in CI (this phase re-run):**

- `tests/frontend/test_clients_agree.py` — five clients vs FastAPI routes
- `tests/frontend/test_mobile_api.py` — every Flutter `/api` path exists on hub
- `tests/frontend/test_hero_client_parity.py` — hero subset + alarms mount test

**Documented behavioral deltas (not route mismatches):**

| Topic | Web | Flutter |
|-------|-----|---------|
| Unified alarms query | `active_only=true`, `limit=200` | `activeOnly`, `offset`, filters |
| Telemetry alarm resolve | Not exposed | `resolveTelemetryAlarm()` |
| Events limit | 100 | 150 |
| Commands refresh | Mount only | `RefreshIndicator` |
| Push | Not implemented | `PUT/DELETE …/push-tokens` |
| Hero charts | `hero_telemetry.js` | `telemetry_chart_screen.dart` + shared range validation tests |

**Stale doc note:** `PHASE_8_1_SHARED_API_CONTRACT.md` states web hero charts as a gap; **Phase 8.2+ implemented** `hero_telemetry.js` — contract doc should be updated in a later docs-only pass (not done in 9.0).

---

## 6. Localization (`app/i18n` ↔ `mobile/assets/i18n`)

| Check | Result |
|-------|--------|
| fa/en key parity within each tree | **PASS** — 975 keys each, symmetric |
| Web vs mobile file identity | **PASS** — SHA256 identical for fa and en |
| Automated guard | **PASS** — `tests/frontend/test_mobile.py::test_mobile_translations_are_the_apps` |
| hero.* keys | **38** on both sides, zero diff |

**Process risk:** Mobile copies must stay byte-equal to `app/i18n/` on every string change; only one file is edited (`app/i18n`), then copy to `mobile/assets/i18n/`.

---

## 7. UX reliability review (error, loading, empty, reconnect, session)

| Pattern | Customer Web | Flutter |
|---------|--------------|---------|
| Loading | `loading()` placeholder on hero pages | `CircularProgressIndicator` |
| Empty states | i18n `hero.no_*` | Same keys |
| Errors | `errorText` + inline `err` / toast | SnackBar / inline |
| SSE reconnect | `live()` loop, 3s delay, 401 → refresh | `Live._loop`, 10s wait if no token |
| Hero refetch on hint | Alarms/events **yes**; commands **no** | Alarms/events **yes**; commands **no** |
| Session recovery | `/api/auth/me` on route; failed non-0 clears session | Same via `Api` |
| Page reload | Full REST refetch; **no event replay** | Same |

**Severity:** Medium for **commands** and **long disconnect** scenarios until refresh hooks or explicit polling policy are aligned.

---

## 8. Security, tenant isolation, RBAC, auditability

| Control | Assessment |
|---------|------------|
| Writes only via `ControlService` / `POST /api/control/write` | **PASS** — architecture unchanged; `test_data_control` |
| No secrets in clients | **PASS** — tokens in storage only |
| RBAC on APIs | **PASS** — server `require(...)`; clients cannot bypass |
| Cross-tenant device access | **PASS** — 404 pattern (`test_ingest_api`, `test_home_api`, Phase 8.19 live) |
| Unified alarm visibility | **PASS** — server-side filtering (`_alarm_visible`) |
| Push tokens | Per-user; tests in `test_push_tokens.py` |
| Audit trail | Hub `hub.audit` for control; **not surfaced in hero UI** |
| SSE auth | Bearer header (fetch/http), not query string — **PASS** |

**Compatibility risks:** Enabling control on a shared acceptance hub without isolated devices increases blast radius — Phase 9.1 SAT must use **disposable sim + explicit operator window**.

---

## 9. Test inventory and missing coverage

### 9.1 Executed in Phase 9.0 (this assessment)

| Command | Result | Log |
|---------|--------|-----|
| `node --check app/js/hero.js main.js hero_telemetry.js` | **PASS** | — |
| `pytest tests/frontend/` | **55 passed** | `.phase85/phase90-frontend-pytest.log` |
| `pytest tests/frontend/test_hero_client_parity.py tests/frontend/test_clients_agree.py tests/frontend/test_mobile_api.py` | **12 passed** (subset of above) | `.phase85/phase90-parity-pytest.log` |
| `flutter test` (mobile/, Flutter 3.50) | **40 passed** | `.phase85/phase90-flutter-test.log` |

### 9.2 Strong existing coverage (not re-run in 9.0)

| Suite | Role |
|-------|------|
| Phase 8.22 batch (**93 passed**) — frontend + control + stream + telemetry + alarms + ingest | Hero regression |
| `tests/api/test_platform_stream_hero.py` | SSE contract |
| `tests/api/test_ingest_api.py` | Native command lifecycle |
| `mobile/test/hero_*` | Telemetry range, live bus, models |
| `tests/frontend/test_app.py` | Static rules, i18n usage |

### 9.3 Missing or weak automation

| Gap | Priority |
|-----|----------|
| Browser E2E (Playwright) for hero routes in **real Chrome** | High for 9.1 SAT |
| SSE disconnect/reconnect integration test (timed abort → refetch) | Medium |
| Web hero commands `onHeroLive` behavior | Medium (unit/parity test) |
| Flutter hero widget tests (alarms/events screens) | Medium |
| Live hub E2E with control **enabled** (guarded script, not CI default) | High for PASS |
| FCM delivery integration (mock + optional staging key) | High |
| Full `pytest tests/api/` on every release | Medium (CI already broad) |
| Load test after SSE/client changes | Low unless hot path changes |

---

## 10. Security and compatibility risks (summary)

| Risk | Severity | Mitigation in Phase 9 |
|------|----------|------------------------|
| Control enabled on shared hub | **High** | Isolated SAT window, sim device, operator approval |
| FCM misconfiguration / key leakage | **High** | Env-only keys; staging project; no prod in 9.x |
| Client parity drift | **Medium** | Extend `test_hero_client_parity` for query/limit conventions |
| pub.dev / Maven blocks local APK | **Medium** | CI `mobile.yml` as source of truth; fix workstation mirror policy |
| SSE perceived “data loss” after offline | **Low** | UX copy + pull-to-refresh on web commands; document no-replay |
| MQTT protocol change without ADR | **High** if attempted | Forbidden unless compatibility doc + firmware plan |

---

## 11. Prioritized Phase 9 work packages

### WP-1 — Acceptance closure (operational SAT) — **P0**

**Goal:** Turn Phase 8 CONDITIONAL into operator-agreed PASS for software on a disposable hub.

| Item | Dependencies | Acceptance criteria |
|------|--------------|---------------------|
| Hub restart + `HUB_CONTROL_ENABLED=true` on **isolated** env | Operator approval, backup, `NativeDeviceSim` | Live command: applied → confirmed on 8010 or staging |
| Formal Chrome SAT checklist | Disposable account, fixture device | Signed checklist matching 8.15 manual doc |
| Document SSE reconnect probe | Optional script | One recorded disconnect/reconnect with refetch |

**Does not:** production deploy, physical flash.

---

### WP-2 — Mobile release and device evidence — **P0**

| Item | Dependencies | Acceptance criteria |
|------|--------------|---------------------|
| APK from CI (`mobile.yml`) or fixed local Gradle | Network/mirror policy | Installable debug/release APK artifact |
| `adb` device SAT F1–F6 | Device/emulator | `PHASE_8_14_FLUTTER_ANDROID_SAT.md` rows filled |
| Align Flutter CI pin vs local 3.50 analyze noise | Optional version pin | `flutter analyze` exit 0 on agreed SDK |

---

### WP-3 — Push notifications end-to-end — **P1**

| Item | Dependencies | Acceptance criteria |
|------|--------------|---------------------|
| Staging FCM + `HUB_FCM_SERVER_KEY` | Secrets in `.env` only | Alarm category delivers to test device |
| Verify migration 0026 on target DB | Migration allowed in **staging** only | No 500 on push preferences |

Web push remains **optional** unless product requires it.

---

### WP-4 — Client parity and hero UX hardening — **P1**

| Item | Dependencies | Acceptance criteria |
|------|--------------|---------------------|
| Web `heroCommands`: `onHeroLive` for `command` hint + manual refresh pattern | None | Parity test; browser spot-check |
| Align events `limit` (100 vs 150) or document intentional | None | Test or doc |
| Web: optional active-only toggle OR document Flutter-only | Product call | Consistent UX spec |
| Resolve alarm: expose on web OR hide on Flutter | Product call | Single behavior |
| Web pull-to-refresh equivalent (button) on hero lists | None | Operator feedback |

**Does not:** new backend services.

---

### WP-5 — SSE reliability and observability — **P2**

| Item | Dependencies | Acceptance criteria |
|------|--------------|---------------------|
| Integration test for reconnect backoff | pytest + TestClient or sim | Deterministic pass |
| Operator doc: no replay, refetch model | None | `docs/mobile/` update |

**Does not:** SSE replay protocol (unless new ADR).

---

### WP-6 — Test expansion and CI gates — **P2**

| Item | Dependencies | Acceptance criteria |
|------|--------------|---------------------|
| Hero Web E2E smoke in CI (optional job) | Playwright or continued script-based | Non-flaky on Linux agent |
| Flutter hero screen widget tests | None | Cover ack + empty states |

---

### WP-7 — Documentation and ops handoff — **P2**

| Item | Dependencies | Acceptance criteria |
|------|--------------|---------------------|
| Refresh `PHASE_8_1_SHARED_API_CONTRACT.md` (charts, push) | Docs only | Matches code |
| Persian operator notes for hero flows | `docs/fa/` sync policy | If requested by plant |

---

## 12. Recommended Phase 9.1 scope (await authorization)

**Start only after review of this document.**

Phase **9.1** should be limited to **WP-1 + WP-4 (commands SSE refresh + limits doc)** + **automated SAT scripts** where hub policy allows:

1. Operator-approved isolated **control SAT** (sim, not field hardware).
2. **Chrome** execution of `PHASE_8_15_WEB_MANUAL_SAT.md` hero section with fixture `E2E819-0001`.
3. Implement **minimal parity**: web hero commands listen for `command` SSE hint (mirror alarms/events pattern).
4. Add **one** pytest or frontend test locking commands refresh behavior.
5. **No** production deployment, **no** protocol changes, **no** mandatory FCM (can run parallel as WP-3).

Defer **WP-2 APK** to parallel track if workstation network remains blocked; use **CI artifact** for device SAT.

---

## 13. Findings by severity

| Severity | Finding |
|----------|---------|
| **Critical** | None in code assessment; **operational** critical path is unsigned live control + mobile push/device SAT. |
| **High** | Live applied commands unverified on acceptance hub; FCM e2e not tested; local APK build fails (network). |
| **Medium** | Hero commands lack SSE-driven refresh on web; events limit mismatch; web lacks push; SSE stress incomplete. |
| **Low** | Web lacks Flutter alarm filters/resolve; stale API contract doc; Flutter analyze deprecation infos on 3.50. |

---

## 14. Phase 9.0 completion verdict

| Dimension | Verdict |
|-----------|---------|
| Assessment deliverable complete | **PASS** |
| Product operational readiness | **CONDITIONAL** |
| Safe to start Phase 9.1 implementation | **Await explicit authorization** |

**Overall Phase 9.0:** **CONDITIONAL**

---

## 15. References

- `docs/mobile/PHASE_8_22_FINAL_REPORT.md` — Phase 8 closure
- `docs/mobile/PHASE_8_ARCHITECTURE.md` — layering
- `docs/mobile/PHASE_8_1_SHARED_API_CONTRACT.md` — API matrix (partially stale on charts)
- `docs/mobile/PHASE_8_15_WEB_MANUAL_SAT.md` — manual SAT
- `docs/mobile/PHASE_8_14_FLUTTER_ANDROID_SAT.md` — device SAT prep
- `.phase85/phase822-pytest.log`, `.phase85/phase822-ingest.log` — 8.22 regression