# Package A2/B3 — Firmware Build Verification, Simulator Alignment & Protocol Conformance

**Report date:** 2026-12-19  
**Verdict:** Safe software work **COMPLETE** for this package. **NOT** production-ready / **NOT** IOT HERO complete.

---

## 1. Managerial verdict

- **Hub firmware** rebuilt successfully after A1 `broker.cpp` (PlatformIO **SUCCESS**, sizes within partition).
- **`EspHubSim`** aligned with inflight `cmdBox` / `cmdDone` semantics; **6** new regression tests **PASS**.
- **Kafka spool flake** root cause: test/async race (assertion before disk `ack` visible); fixed synchronization + thread-safe `DiskQueue.count`.
- **Protocol conformance matrix** published with test pointers.
- **MC UDP**: full CI runs integration tests on **ubuntu-latest** and **windows-latest**; Windows socket error is environmental, not product PASS on Windows.

No hardware flash, OTA, hub restart, DB migration, or git operations.

---

## 2. PlatformIO build results

| Item | Value |
|------|--------|
| PlatformIO Core | **6.2.0** |
| Environment | **`hub`** (production hub image per `firmware/esp32-hub/platformio.ini`) |
| Platform | pioarduino **espressif32 55.3.312** (stable zip URL in ini) |
| Framework | **arduino 3.3.12** (libs 5.5.5) |
| Board | **esp32dev** |
| Command | `pio run -e hub` (from `firmware/esp32-hub/`) |
| Exit code | **0** |
| Build time | ~108 s |
| **Flash (app0)** | **1,526,381 B used** / **1,769,472 B** (**86.3%**) — within `partitions.csv` `app0` size `0x1B0000` |
| **RAM** | **57,648 B** / **327,680 B** (**17.6%**) |
| `firmware.bin` on disk | **1,560,256** bytes (includes image headers/padding vs ELF metric) |
| Bootloader rollback | `CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE=y` in ini (unchanged) |
| A1-affected compile | `broker.cpp.o` **recompiled** — no new compiler warnings in summary output |
| TiTiRelay8 / TiTiInput8 | **Not rebuilt** — A1 touched **hub only** |

**Baseline comparison:** `docs/firmware/FIRMWARE_FINAL_STATUS.md` (2026-12-15) recorded sketch ~75% flash; current **86.3%** reflects post-A1 hub binary growth — still below partition ceiling.

**Blockers:** None for this build. Network needed for first-time platform zip fetch (satisfied on this host).

---

## 3. Simulator alignment

**Implementation:** `simulators/esp_hub.py` uses `hub/firmware_cmd_queue.py` for `cmdBox`, inflight (`f`), `cmdDone`, hold/flush, NVS save/load (`cmd_nvs_load`).

**Hardware-only (not simulated):** RS-485 `rtuSend` timing, NVS wear, MQTT `PicoMQTT` reconnect jitter, true async gap between RS-485 send and ack over wire.

| Scenario | Result |
|----------|--------|
| Inflight persists across NVS reload | **PASS** |
| No duplicate publish while inflight | **PASS** |
| Offline queue + online flush | **PASS** |
| Duplicate down `command_id` | **PASS** |
| `cmdDone` blocks re-execution | **PASS** |
| Duplicate terminal ack | **PASS** |
| Existing `test_esp_hub_sim.py` | **9/9 PASS** |

**Commands:**  
`.venv\Scripts\python.exe -m pytest tests\platform\test_esp_hub_cmd_inflight.py tests\platform\test_esp_hub_sim.py -q` → **15 passed**

---

## 4. Kafka failure analysis

**Test:** `tests/runtime/test_kafka_output.py::test_outage_keeps_everything_in_order`

**Symptom (A1 quick gate):** `len(kafka.received)==80` but `pub.spool.count==80`.

**Root cause:** **Timing / synchronization defect in the test** (and minor observability race). `wait_until` waited only for Kafka delivery; under full-suite load, assertions could run before `DiskQueue.ack()` finished updating `count`. Isolated runs passed consistently (8/8). **Not** data loss: ordering assertion on `received` values was already correct.

**Fixes:**
1. `wait_until` also requires `pub.spool.count == 0`.
2. `DiskQueue.count` / `size_bytes` read under the same lock as `_ack`.

**Product defect:** **None demonstrated.**

**Verification:** `pytest tests/runtime/test_kafka_output.py -q` → **5 passed**

---

## 5. Protocol conformance

**Artifact:** `docs/release/IOT_HERO_PROTOCOL_CONFORMANCE_MATRIX.md`

Covers Hero `v1/device/...`, TiTi `d/...`, hub `h/...`, command lifecycle, identity rules, and **OPEN** items (`getValues` MQTT, RS-485).

---

## 6. MC UDP — Linux CI

| Item | Finding |
|------|---------|
| CI workflow | `.github/workflows/ci.yml` job **`test`**: `python -m pytest -q` on **`ubuntu-latest`** and **`windows-latest`** |
| Quick gate | `scripts/check.py --quick --offline` uses **`-m not integration`** — **excludes** `tests/drivers/test_mc.py` |
| `test_mc.py` UDP | Parametrized `tcp` + **`udp`**; Windows failures **`WinError 10013`** = socket permission / exclusion on host |
| Linux expectation | Same tests **should PASS** on ubuntu CI (no documented Linux UDP failure) |
| Proposal | No workflow change required; optional: add CI step comment or `REGRESSION_STABILIZATION_REPORT.md` cross-link (already notes MC UDP). Re-run failed job on **ubuntu** matrix leg for evidence when authorized |

**Do not** classify Windows UDP integration errors as product PASS.

---

## 7. Verification summary

| Suite | Exit | Notes |
|-------|------|-------|
| `pio run -e hub` | **0** | See §2 |
| `pytest tests/platform/test_esp_hub_cmd_inflight.py` | **0** | 6 tests |
| `pytest tests/platform/test_esp_hub_sim.py` | **0** | 9 tests |
| `pytest tests/runtime/test_kafka_output.py` | **0** | 5 tests |
| `scripts/check.py --quick --offline` | **0** (after ruff fix) | **867 passed**, 2 skipped; lint was **1** until import/line fixes |

---

## 8. Hardware / operator dependencies

- Boot test with inflight NVS on ESP32.
- OTA / rollback HIL.
- `getValues` Hero MQTT if required for conformance sign-off.

---

## 9. Recommended next package

**Package B1 closure + D0 re-gate:** Run authorized **ubuntu** CI or local `pytest -m integration` for MC UDP evidence; **A3** hardware SAT checklist; address hub flash headroom (86%) before next feature growth.

---

## 10. Documentation updates

- `IOT_HERO_PROTOCOL_CONFORMANCE_MATRIX.md` (new)
- `IOT_HERO_COMPLETION_TRACKER.md`
- `IOT_HERO_FINAL_ACCEPTANCE_REPORT.md`
- `docs/firmware/FIRMWARE_FINAL_STATUS.md` (build row 2026-12-19)

---

## 11. Phase 15 firmware status (2026-12-20)

| Item | P15 status |
|------|------------|
| PIO hub build | **Not re-run** — P13 evidence valid (`a4781c85…`, 86.3% flash) |
| HIL / OTA rollback | **BLOCKED** — `PHASE_13_FIRMWARE_HIL_OTA_ACCEPTANCE_REPORT.md` |
| Acceptable for product sign-off | **NO** until HIL-02/03 close |

See `PHASE_15_REQUIREMENT_EVIDENCE_MATRIX.md` §A.