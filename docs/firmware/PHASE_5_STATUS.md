# Phase 5 status

Date: 2026-12-15. Updated by Phase 5.1. Phase 6 was not started. No eFuse was burned and no board was flashed.

Phase 5 left one hole: a device with no pinned public key still accepted an image that only matched SHA-256. Phase 5.1 closes that hole. The current rule and the evidence are in `PHASE_5_1_FINAL_REPORT.md`.

## Current rule

| Item | Class |
|---|---|
| Ed25519 signature of the SHA-256 digest (`sign_digest`, offer field `sig`) | IMPLEMENTED AND TESTED on the host (`ota_decision`) |
| A device with no 64-hex `fwPub` refuses the image (`no_key`) | The host decision is tested. The same string is in all three firmwares, and those images compiled. The check was not executed on a chip |
| A missing, invalid, or non-matching signature is `signature` | IMPLEMENTED AND TESTED on the host. Firmware compiled |
| Clear-text HTTP and MQTT only for a private, loopback, or link-local address, or `localhost` | IMPLEMENTED AND TESTED in `hub/netsec.py` and `hub-provision`. Compiled into the hub and both modules |
| GSM data is not attached for a public broker or a TLS broker | BUILD VERIFIED in `gsm.cpp`. The modem was not exercised |
| Default `admin` / `titi1234` block every other portal change until both are replaced | BUILD VERIFIED in source. Not exercised in a browser |
| Portal login locks after five failures (60 s) | BUILD VERIFIED in source. Not exercised over HTTP |
| Backups omit passwords and the device secret | BUILD VERIFIED in source. A backup file was not downloaded |
| USB `id`, `secret`, `factory`, `wipe`, `qr`, `serial`, `fwkey` need `nonce` then `auth <password> <nonce>` | IMPLEMENTED AND TESTED against the factory-board simulator. The 60 s device timer was not run; the simulator stays locked for that object |
| Server backup files | Already encrypted with `HUB_DATA_KEY`. Not re-tested in Phase 5.1 |
| Flash encryption and secure boot | NOT IMPLEMENTED as an activated feature. See `PHASE_5_FLASH_ENCRYPTION.md` |
| Automatic rollback of a bad image | NOT PRACTICALLY TESTED. The hub bootloader flag is set. A bad image was not booted |

## Host tests executed in Phase 5.1

`tests/hub/test_phase51_security.py`, `tests/hub/test_provision.py`, `tests/hub/test_firmware_sign.py`, `tests/hub/test_netsec.py`, `tests/hub/test_command_path.py`, `tests/hub/test_logging_service.py`: 37 passed.

`tests/platform/test_hub_hardware.py`, `tests/platform/test_relay8_hardware.py`, `tests/platform/test_input8_hardware.py` passed in the same session (79 passed together with `test_phase51_security.py`).

## Builds after Phase 5.1

| Project | Result |
|---|---|
| Hub, PlatformIO | SUCCESS. RAM 17.6% (57,648 / 327,680). Flash 86.2% (1,524,905 / 1,769,472) |
| TiTiRelay8, Arduino CLI 3.3.10, `min_spiffs` | SUCCESS. Sketch 1,510,900 bytes (76% of 1,966,080). RAM 67,252 bytes (20%) |
| TiTiInput8, same core and partition | SUCCESS. Sketch 1,501,200 bytes (76% of 1,966,080). RAM 66,452 bytes (20%) |

None of the three images was flashed.
