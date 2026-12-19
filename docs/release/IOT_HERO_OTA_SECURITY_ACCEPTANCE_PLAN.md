# OTA Security Acceptance Plan (Hardware — Do Not Execute Without Authorization)

**Package:** S2/D3  
**Date:** 2026-12-19  
**Status:** **PROCEDURE ONLY** — no OTA or flash in this package.

---

## Prerequisites

| Item | Evidence location |
|------|-------------------|
| ESP32 hub board (module image) | `firmware/esp32-hub/platformio.ini` env **`hub`** |
| Partition table | `firmware/esp32-hub/partitions.csv` — `app0`/`app1` **0x1B0000** each, `otadata` |
| Bootloader rollback flag | `CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE=y` in ini |
| Hub OTA HTTPS + CA + SHA-256 | `broker.cpp` `hubOtaArm` — `https://` only, `S.cloudCa` required |
| Ed25519 signature when key pinned | `S.fwPub` (64 hex), `digestProblem`, `p["sig"]` |
| Boot confirm cancel rollback | `hub.ino` — `esp_ota_mark_app_valid_cancel_rollback()` after **60 s** |
| Test bench tools | PlatformIO upload **not** run in mission; USB serial log capture |
| Known-good firmware binary | PIO build artifact + recorded SHA-256 |
| Bad / wrong-hash / wrong-sig images | Built separately; **never** deploy to production fleet |

---

## Test matrix

| # | Scenario | Steps (summary) | Pass criteria | Evidence |
|---|----------|-----------------|---------------|----------|
| OTA-1 | **Invalid SHA-256** | Offer OTA with manifest hash ≠ downloaded bytes | Hub reports `failed` / `sha256`; image not booted | Serial + `ota/status` or hub `ack` |
| OTA-2 | **Invalid signature** | Pinned `fwPub`; offer with wrong `sig` | `failed` / `signature` | Serial log |
| OTA-3 | **No signing key** | Pinned `fwPub`; image without `sig` | `failed` / `signature` or `no_key` | Serial log |
| OTA-4 | **Incompatible / oversized image** | Image larger than partition or wrong chip | `begin_update` / `end` failure | Serial log |
| OTA-5 | **Downgrade attempt** | Offer older `version` than policy allows | Server policy + device reject (**OPEN** if server does not enforce version monotonicity — document result) | API + device |
| OTA-6 | **Interrupted download** | Power-cut or disconnect mid-HTTP | No boot loop; prior app runs or rollback slot intact | Power relay + serial |
| OTA-7 | **Failed boot confirmation** | Flash bad app that crashes before 60 s | Bootloader rolls back to previous slot **(requires hardware proof)** | Serial + partition boot count |
| OTA-8 | **Successful update** | Valid HTTPS + hash (+ sig) | `done`, reboot, 60 s confirm, **cancel rollback** | Serial + version telemetry |
| OTA-9 | **Module OTA fan-out** | Hub receives `firmware` down; module `d/<id>/ota` | LAN URL + fetch path; module applies own policy | Hub + module logs |
| OTA-10 | **Reporting** | Each outcome | Server ingest `ota/status` / hub envelope consistent | DB or MQTT capture |

---

## Safety stops

- Do not run OTA-6/7 without power-control consent and recovery plan.  
- Do not enable Secure Boot / flash encryption in this plan unless separate security program approves.  
- Staging hub may use test CA; do not reuse production `HUB_DATA_KEY` on bench.

---

## Software-only gaps (no hardware)

| Gap | Action |
|-----|--------|
| Server-side version monotonicity | **OPEN** — verify `backend` firmware release policy in code review |
| Negative tests in CI | Simulator-only hash/sig paths **not** full OTA pipeline |

---

## Sign-off fields (post-HIL)

| Role | Date | Result |
|------|------|--------|
| Firmware engineer | — | — |
| Operations | — | — |
| Product owner | — | Pending |