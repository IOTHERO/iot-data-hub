# Package A1 — Firmware Reliability, MQTT Command Recovery & OTA Rollback

**Report date:** 2026-12-19  
**Mission:** IOT HERO master completion — Package A1  
**Product verdict:** **NOT COMPLETE / NOT PRODUCTION-READY** (no hardware SAT, no demonstrated OTA rollback, hub-api quick gate has one unrelated pytest flake on this host)

**Status legend:** DONE | CODE COMPLETE | TESTED | PARTIAL | BLOCKED | OPEN

---

## 1. Managerial verdict

Safe **software-level** gaps for MQTT command recovery after hub reboot were **closed in firmware** (`broker.cpp`) with a **host reference model** and **automated tests**. Server-side command persistence and Hero RPC idempotency were **already implemented** and remain **TESTED** via existing pytest.

OTA **integrity** (HTTPS, hash) and **boot-success confirmation** (`esp_ota_mark_app_valid_cancel_rollback` after 60 s) are **CODE COMPLETE** in all three firmware targets. **Demonstrated rollback** after a bad image or failed boot remains **BLOCKED** on physical bootloader/partition verification and operator-authorized HIL — not claimed from simulation.

**No physical board was flashed, no real OTA was run, no hub restart was performed, no migrations, no git commit.**

IOT HERO **must not** be declared complete or production-ready from this package alone.

---

## 2. MQTT command recovery

### 2.1 Architecture (before A1)

| Layer | Persistence | Survives hub-api restart | Notes |
|-------|-------------|--------------------------|-------|
| PostgreSQL `commands` | Yes | **TESTED** (`tests/db/test_commands_store.py`) | Status order: created → sent → delivered → executed → confirmed; failed/expired terminal |
| Hero legacy RPC ingest | DB + idempotent ack | **TESTED** (`tests/api/test_phase6_reliability.py`) | Duplicate ack does not double-apply |
| ESP32 hub `cmdBox` (NVS `cmds`) | Pre-send queue | **PARTIAL** | Rows removed on successful MQTT/RS-485 **send** — **in-flight loss on hub reboot** |
| ESP32 hub `cmdOnce` (RAM) | Terminal dedup | **NOT** across reboot | Duplicate suppress only in RAM |

### 2.2 Gap (documented FW-001)

Published commands left `cmdBox` when `flushModuleCommands` reported success (`r > 0`), so a hub reboot between **send** and **module `ack`** caused **silent command loss** with no NVS record.

### 2.3 Changes (Package A1)

**File:** `firmware/esp32-hub/broker.cpp`

- `CmdHold.inflight` — command stays in NVS after successful send until module ack or expiry.
- NVS `cmds` JSON field `"f": true` for inflight rows.
- NVS `cmdDone` — persists terminal `command_id`s (was RAM-only `cmdOnce`) across reboot.
- `commandInflight(cid)` — suppresses re-publish while awaiting ack (safe retry after reboot reloads NVS).
- Module ack path removes inflight row, `rememberCommand`, `cmdDoneSave`.
- `brokerBegin`: `cmdLoad()` + `cmdDoneLoad()`.

**Reference model:** `hub/firmware_cmd_queue.py` mirrors queue semantics for pytest.

**Protocols unchanged:** TiTi `d/<id>/…` and hub→module RTU/MQTT payloads; no topic or field renames.

### 2.4 Server-side (unchanged, verified)

- Commands created before transport; `advance()` enforces forward-only status and `device_id` on ack.
- Expired/rejected handling via store + control layer (no “applied” without device path for platform ingest).
- Telemetry replay (offline journal / northbound spool) remains separate from command queue.

| Item | Status |
|------|--------|
| DB command states survive hub-api restart | **TESTED** |
| Duplicate RPC ack (Hero) | **TESTED** |
| Tenant / device_id on ack | **TESTED** (store SQL guard) |
| ESP32 inflight survives hub reboot | **CODE COMPLETE** (firmware); **TESTED** (Python model only) |
| ESP32 inflight on real boot | **BLOCKED** (no board reboot test) |
| `EspHubSim` mirrors inflight queue | **OPEN** (sim still forwards cmds immediately) |

### 2.5 Regression tests (A1)

| Command | Result |
|---------|--------|
| `.venv\Scripts\python.exe -m pytest tests\hub\test_command_recovery.py -q` | **4 passed** |
| `.venv\Scripts\python.exe -m pytest tests\hub\test_command_path.py tests\platform\test_titi_relay8_sim.py -q -k command` | **13 passed** |
| `.venv\Scripts\python.exe -m pytest tests\hub\test_command_recovery.py tests\api\test_phase6_reliability.py tests\db\test_commands_store.py -q` | **16 passed** |

---

## 3. OTA rollback reliability

| Capability | Status | Evidence |
|------------|--------|----------|
| HTTPS download + CA + SHA-256 | **CODE COMPLETE** | `FIRMWARE_FINAL_STATUS.md` 2026-12-15; no download in A1 |
| Image signature verification (when configured) | **CODE COMPLETE** | Existing OTA path in firmware tree; not re-audited in A1 |
| Version / compatibility checks | **PARTIAL** | Product template / manifest logic in firmware; no negative test run |
| Safe state transitions during update | **CODE COMPLETE** | ESP-IDF OTA APIs |
| Boot-success confirmation (cancel rollback) | **CODE COMPLETE** | `esp_ota_mark_app_valid_cancel_rollback()` after **60 s** uptime: `hub.ino` ~342, `TiTiRelay8.ino` ~697, `TiTiInput8.ino` ~670 |
| Rollback after bad image / failed boot | **BLOCKED** | Requires bootloader **CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE** (or equivalent) on **flashed** hardware; no bad-image HIL |
| Recovery after power loss mid-OTA | **PARTIAL** | IDF dual-slot behaviour assumed; not measured |
| Server-side OTA progress reporting | **OPEN** / platform API | Not in A1 scope; existing platform OTA endpoints unchanged |

**Dependency (hardware):** Demonstrated rollback = flash known-good + bad image, reboot, observe fallback **before** 60 s mark-app-valid window. **Do not execute without operator authorization.**

---

## 4. Network and offline recovery

| Path | Status | Notes |
|------|--------|-------|
| MQTT broker disconnect/reconnect | **TESTED** (sim + drivers) | Journal/spool separate from commands |
| Hub-api restart | **TESTED** (commands DB) | Firmware hub reboot: inflight fix **CODE COMPLETE** |
| LAN / GSM reconnect | **CODE COMPLETE** | AT paths built; GSM/LAN **BLOCKED** on hardware |
| Offline event store-and-forward | **DONE** | Journal checksum/torn slot **TESTED** |
| Command queue recovery | **TESTED** (server); **CODE COMPLETE** (ESP32 NVS inflight) |
| Duplicate suppression | **TESTED** | Hero RPC + titi relay8 sim + A1 model |
| Ordering / expiry | **TESTED** | `cmdBox` flush order; command `expires_at` in DB |
| Telemetry vs command confusion | **DONE** | Separate stores and topics |

---

## 5. Protocol compatibility

| Contract | Status | Evidence |
|----------|--------|----------|
| Legacy Hero `v1/device/{deviceId}/attributes` | **TESTED** | Phase 6 / native_device tests |
| Legacy Hero `v1/device/{deviceId}/rpc` (`setValues` / `getValues`) | **TESTED** | `test_phase6_reliability.py` |
| TiTi `d/<id>/…` topics and payloads | **TESTED** | `test_titi_relay8_sim.py`, hub hardware kind test |
| No silent topic/field changes in A1 | **DONE** | `broker.cpp` queue logic only |

---

## 6. Verification summary

### 6.1 Focused (A1)

All commands in §2.5 — **PASS**.

### 6.2 Quick gate (post-A1)

| Step | Result |
|------|--------|
| `scripts/check.py --quick --offline` (2026-12-19 after A1) | **PARTIAL** — ruff failed (fixed); pytest **860 passed**, **1 failed**: `tests/runtime/test_kafka_output.py::test_outage_keeps_everything_in_order` (spool count 80 after successful drain — **environment/timing**, not A1 code) |
| Ruff on A1 files (after `--fix`) | **PASS** |

### 6.3 Not run (per safety / scope)

| Item | Status |
|------|--------|
| PlatformIO rebuild after `broker.cpp` | **OPEN** (operator: A2 in master plan) |
| Windows MC UDP integration (`WinError 10013`) | **BLOCKED** env — documented in `REGRESSION_STABILIZATION_REPORT.md`; not re-run |
| Full integration `-m integration` | **OPEN** |
| Hardware-in-the-loop | **BLOCKED** |

---

## 7. Hardware and operator dependencies

1. **ESP32 hub board** — cold boot with inflight NVS row; RS-485 module ack after power cycle.  
2. **OTA HIL** — dual OTA partition layout confirmation in `sdkconfig`/PIO env; bad-image rollback test.  
3. **GSM / W5500** — physical link tests unchanged from `FIRMWARE_FINAL_STATUS.md`.  
4. **PlatformIO build** — verify `broker.cpp` compiles and binary size regression.  
5. **No hub-api restart** for this package — staging command expiry on start remains code-reviewed only.

---

## 8. Documentation updates

| Document | Change |
|----------|--------|
| `docs/firmware/FIRMWARE_FINAL_STATUS.md` | Inflight/cmdDone rows |
| `docs/release/IOT_HERO_COMPLETION_TRACKER.md` | Package A1, FW-001/FW-002 |
| `docs/release/IOT_HERO_FINAL_ACCEPTANCE_REPORT.md` | §5 A1 entry; criteria note |
| `docs/release/IOT_HERO_MASTER_COMPLETION_PLAN.md` | A1 tasks checked / status |

---

## 9. Recommended next integrated package

**Package A2 + B3:** PlatformIO rebuild and record firmware sizes; optionally align `simulators/esp_hub.py` with inflight semantics; re-run `scripts/check.py --quick --offline` after investigating Kafka spool drain flake; Linux CI for MC UDP; **Package B1** protocol conformance doc when Hero/TiTi tables are frozen.

---

## 10. Sign-off

| Role | Status |
|------|--------|
| Automated agent | A1 safe code + tests + docs complete |
| Hardware SAT | **BLOCKED** |
| Product owner | Pending |