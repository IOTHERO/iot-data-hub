# Phase 13 — Firmware HIL / OTA Acceptance Report

**Date:** 2026-12-20  
**Baseline SHA:** `22ca775` / tree @ `15c114e`  
**Verdict:** **BLOCKED** (hardware/OTA execution); **build + sim + unit tests DONE**.

---

## 1. A1 implementation present

| Component | Location | Verified |
|-----------|----------|----------|
| Inflight NVS flag `"f"` | `firmware/esp32-hub/broker.cpp` | Yes (grep + source) |
| Skip resend while inflight | `trySendCommand` loop | Yes |
| Host model | `hub/firmware_cmd_queue.py` | Yes |
| Simulator | `simulators/esp_hub.py` | Yes |

---

## 2. Command lifecycle — evidence class

| Stage | Unit/sim | Hardware HIL |
|-------|----------|--------------|
| Persist pre-send | **TESTED** | **NOT RUN** |
| Mark inflight + NVS | **TESTED** (`test_command_recovery`, `test_esp_hub_cmd_inflight`) | **NOT RUN** |
| Module ack terminal | **TESTED** (sim + ingest) | **NOT RUN** |
| Hub reboot mid-inflight | **TESTED** (sim/host model) | **NOT RUN** |
| Dup ack idempotency | **TESTED** (phase 6 reliability) | **NOT RUN** |

**Simulator limitation:** RS-485 timing and real NVS wear not modeled; **not hardware proof**.

---

## 3. Firmware build (2026-12-20)

| Target | Environment | Result | Flash | RAM |
|--------|-------------|--------|-------|-----|
| esp32-hub `hub` | PlatformIO local, ~35.7 s | **SUCCESS** | **86.3%** (1,526,381 / 1,769,472 B) | **17.6%** |

| Artifact | SHA-256 | Size |
|----------|---------|------|
| `.pio/build/hub/firmware.bin` | `a4781c8546488dee563b17dc9f112ac2d3a5da1db03b2fbbc22bd4619288029f` | 1,560,256 B |

**Headroom (S1-011):** unchanged ~14% flash margin — monitor OTA growth.

TiTi module builds: not re-run in P13 (unchanged in delta); A2 report still valid.

---

## 4. OTA / rollback

| Topic | Code inspection | HIL |
|-------|-----------------|-----|
| HTTPS + SHA-256 | `broker.cpp` / docs | **NOT RUN** |
| Ed25519 when pinned | **MITIGATED** (S1-012) | **NOT RUN** |
| Boot confirm ~60 s | firmware source | **NOT RUN** |
| Rollback after bad image | bootloader support documented | **NOT DEMONSTRATED** |

Execute matrix only per **`IOT_HERO_OTA_SECURITY_ACCEPTANCE_PLAN.md`** with **authorized** bench hardware — **no flash/OTA in P13**.

---

## 5. HIL checklist status

| Test | Status |
|------|--------|
| Hub power-cycle during inflight cmd | **BLOCKED** — no board |
| Real module ack over RS-485 | **BLOCKED** |
| LAN / GSM reconnect | **BLOCKED** |
| OTA success / negative / rollback | **BLOCKED** |
| Offline queue flush after reconnect | **BLOCKED** (power-loss) |

**Prepared:** procedure in OTA plan + `docs/firmware/FIRMWARE_FINAL_STATUS.md`.

---

## 6. Regression tests (2026-12-20)

| Command | Exit | Result |
|---------|------|--------|
| `pytest test_command_recovery.py test_esp_hub_cmd_inflight.py` | 0 | **12** passed (subset in earlier 25-run) |
| PlatformIO `pio run -e hub` | 0 | **SUCCESS** |

---

## 7. Operator prerequisites for HIL

- ESP32 hub + TiTi module(s), USB, test broker or staging MQTT.  
- Non-production OTA URL and signing keys aligned with `hub/firmware_sign.py`.  
- Explicit approval for flash, OTA, and any relay load.

---

## 8. Conclusion

Firmware **CODE COMPLETE** with **fresh build evidence**; **HIL/OTA acceptance OPEN**. Do not claim rollback or reboot recovery without bench runs.