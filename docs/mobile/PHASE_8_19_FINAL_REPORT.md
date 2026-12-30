# Phase 8.19 — Disposable platform device fixture and E2E acceptance

**Date:** 2026-12-17  
**Hub:** `http://127.0.0.1:8010` — **not** restarted (PID **29644**, `--embedded-db .phase85/db`)  
**Database:** **`.phase85/db`** only; **`.sim/db` not touched**  
**Migrations:** none applied  
**Git:** no commit/push  

---

## 1. Discovery summary

| Item | Finding |
|------|---------|
| Live DB path | Confirmed via process command line: `--embedded-db .phase85\db` |
| PostgreSQL URL (embedded) | `postgresql://postgres:@127.0.0.1:56495/postgres` (port from pgserver while hub runs) |
| Customer test account | Disposable `e2e85@example.com` on `.phase85/db` (password not stored here) |
| Plant YAML devices | `devices` table **11** rows — **not** customer platform devices |
| Platform devices (before) | **0** |
| Supported provisioning | Maker: product draft/publish → `POST .../products/{id}/devices` → labels CSV → `POST /api/platform/claim` → owner `PATCH /api/platform/my/devices/{id}` (`enabled`, `connection`) |
| Synthetic telemetry | `POST /ingest/v1/devices/{device_id}/telemetry` with device bearer secret (no hardware) |
| Simulator | `simulators.native_device.NativeDeviceSim` for native HTTP transport (tests; not physical gear) |
| Reversibility | Owner `POST /api/platform/my/devices/{id}/release` or maker reset; no existing devices deleted in this phase |

**Application workflow used:** `hub-admin create-maker` (adds `manufacturer_admin` on disposable org) + live **HTTP API** on 8010 — same contract as `tests/api/test_claims_api.py` / `test_ingest_api.py`.

---

## 2. Database safety gate

| Step | Result |
|------|--------|
| DB identity | **`.phase85/db`** verified on running hub |
| `.sim/db` | **Not used** |
| Backup before mutation | **PASS** — `hub-maintenance.backup_database` → `.phase85/backups-pre-819/hub-20261217-102615.dump` (**261 007** bytes) while hub stayed up |
| Prior backup (8.13) | `.phase85/backups-pre-813-20261217-125224/` still present |
| Rollback | Restore dump with hub **stopped** (`hub-admin restore-backup … --yes`) per runbook |
| Schema changes | **None** |
| Existing devices | **Not deleted or overwritten** (new product + one new registration) |

---

## 3. Test fixture created

| Field | Value |
|-------|--------|
| Maker org | `e2e819_mk` (disposable manufacturer) |
| Product code | `E2E819-NAT` (`product_id` `778b7e62-cec6-4306-aebc-96a919ca81e9`) |
| Identifier | **`E2E819-0001`** |
| Platform `device_id` | **`dx4laimefmzpbo6vwwvkp`** |
| Owner | E2E customer account (personal org) |
| Protocol | **native** / HTTP transport |
| Display name | Phase819 Test Device |
| Device secret | Written to **`.phase85/phase819-device-secret.json`** (gitignored; not in this report) |
| Automation script | `scripts/phase819_fixture.py` (idempotent register/claim; optional `--provision-only`) |
| Summary JSON | `.phase85/phase819-fixture.json` |

**Note:** `e2e85@example.com` now also holds **`manufacturer_admin`** on `e2e819_mk` (for provisioning only).

---

## 4. End-to-end results

Evidence classes: **API/live**, **simulator**, **embedded browser**, **pytest (isolated Postgres)** — kept separate.

| # | Workflow | API / sim | Customer Web UI | Result |
|---|----------|-----------|-----------------|--------|
| 1 | Device list & detail | `GET /api/platform/my/devices`, `/view` — **PASS** | Hero dashboard **1** device / **1** online (`docs/mobile/evidence/phase819-hero-one-device.png`) | **PASS** |
| 2 | Telemetry ingest + history chart data | Ingest **PASS**; history ≥1 point | Charts route not re-shot; data present in API/view | **PASS** (API); UI chart **NOT TESTED** this pass |
| 3 | Custom date range | Hub API accepts long window (**200** for 40d — hub allows >31d); Hero UI cap **31d** covered by `tests/frontend/test_hero_telemetry_range.py` | Module `validateCustomRange` (8.18) | **PASS** (split: API vs Hero client rules) |
| 4 | Command create + lifecycle | `HUB_CONTROL_ENABLED=false` on 8010 → `POST /api/control/write` → **`rejected_disabled`**; `GET .../commands` **[]** | Hero commands: «فرمان اخیر نیست» | **BLOCKED** (env; restart required to enable control) |
| 5 | Command acknowledgement (device) | N/A without applied command | — | **BLOCKED** (same) |
| 6 | Alarm create + ack | Threshold + ingest **9.0 kW** → unified alarm **PASS**; acknowledge **PASS** | Active alarm count **0** on dashboard (likely ack/cleared) | **PASS** (API) |
| 7 | SSE + UI refresh | Stream **HTTP 200** `text/event-stream`; no framed event captured in 2s idle probe | Live alarm-driven hero redraw **NOT TESTED** | **NOT TESTED** |
| 8 | Tenant isolation | Random signup → `GET .../view` → **404** | — | **PASS** |

**Correction:** First `phase819_fixture.py` run marked `command_lifecycle` PASS on HTTP 200 only; re-check showed **`rejected_disabled`** — classified **BLOCKED** above.

---

## 5. Regression (automated)

| Suite | Result |
|-------|--------|
| `tests/frontend/` + `test_phase7_telemetry.py`, `test_telemetry_history_range.py`, `test_platform_stream_hero.py`, `test_push_tokens.py` | **67 passed** |
| `scripts/phase83_e2e_api.py` @ 8010 | **8/8 PASS** |

---

## 6. Cleanup (not executed)

Fixture left in place for continued SAT. To remove later (owner session):

1. `POST /api/platform/my/devices/dx4laimefmzpbo6vwwvkp/release` (fresh claim code for maker shelf).
2. Optionally maker `POST /api/platform/devices/{id}/reset` and retire product `E2E819-NAT`.
3. Revoke `manufacturer_admin` on `e2e819_mk` via admin tooling if the account should be customer-only again.

**Restore DB:** stop hub → `hub-admin --embedded-db .phase85/db restore-backup .phase85/backups-pre-819/hub-20261217-102615.dump --yes`

---

## 7. Remaining blockers

1. **Command lifecycle UI/API** — need `HUB_CONTROL_ENABLED=true` and hub restart (explicitly out of scope for 8.19).
2. **SSE → Hero UI refresh** — manual or instrumented test with live stream event.
3. **Hero telemetry chart screenshot** — optional follow-up in Chrome with device `power` series.
4. **FCM / APK / Phase 9** — unchanged.

---

## Verdict

**CONDITIONAL**

- **PASS:** Disposable platform device on `.phase85/db`, backup, telemetry/history, alarms/ack, tenant isolation, dashboard with real counts, API regression.
- **BLOCKED:** Command creation/lifecycle on **8010** (`HUB_CONTROL_ENABLED=false`, no restart).
- **NOT TESTED:** SSE-driven Customer Web refresh; full chart UI SAT.

Phase 9 not started.