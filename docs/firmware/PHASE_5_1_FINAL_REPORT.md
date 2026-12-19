# Phase 5.1 final report

Date: 2026-12-15. Software, firmware, and host tests only. Phase 6 was not started. No eFuse was burned. Flash encryption and secure boot were not activated. No board was flashed. No irreversible provisioning was performed.

Labels used below:

- **Implemented and tested** — the behavior ran in an automated test in this pass.
- **Implemented but not practically tested** — the code is in the tree and the image or host program builds, but that behavior was not executed.
- **Build verified only** — the firmware compiled. The check was not run, including not run on a chip.
- **Not implemented** — the protection is absent.
- **Blocked by an external limitation** — doing it would burn an eFuse, need a board, or need a service this pass did not have.

## Builds

| Project | Result |
|---|---|
| Hub (`pio run` in `firmware/esp32-hub`) | SUCCESS. RAM 17.6% (57,648 / 327,680). Flash 86.2% (1,524,905 / 1,769,472) |
| TiTiRelay8 (Arduino CLI, `esp32:esp32:esp32:PartitionScheme=min_spiffs`) | SUCCESS. Sketch 1,510,900 bytes (76% of 1,966,080). RAM 67,252 bytes (20%) |
| TiTiInput8 (same core and partition) | SUCCESS. Sketch 1,501,200 bytes (76% of 1,966,080). RAM 66,452 bytes (20%) |

The two Arduino compiles were run one after the other. None of the images was written to a board.

## Tests run

37 passed: `tests/hub/test_phase51_security.py`, `tests/hub/test_provision.py`, `tests/hub/test_firmware_sign.py`, `tests/hub/test_netsec.py`, `tests/hub/test_command_path.py`, `tests/hub/test_logging_service.py`.

79 passed in the same session: `tests/hub/test_phase51_security.py` together with `tests/platform/test_hub_hardware.py`, `tests/platform/test_relay8_hardware.py`, and `tests/platform/test_input8_hardware.py`.

`ruff` was clean on the Python files touched for this phase. The full pytest suite was not re-run.

## 1. Firmware signature

| Requirement | Class | Evidence and limit |
|---|---|---|
| Ed25519 over the SHA-256 digest (`sig`) | Implemented and tested | `ota_decision` in `hub/firmware_sign.py`. A matching signature is `ok`. A changed digest is `signature` |
| Missing public key refuses the image | Implemented and tested | `ota_decision("", …)` and a short key return `no_key`. All three firmwares contain `return "no_key"` when the stored key is not 64 hex characters |
| Missing signature, bad hex, wrong key, invalid signature | Implemented and tested | `tests/hub/test_phase51_security.py` |
| The same check inside the ESP32 images | Build verified only | `broker.cpp` and both `hubapi.cpp` files compile and link libsodium. `crypto_sign_ed25519_verify_detached` was not executed on a device |
| Portal application-image upload | Build verified only | Upload without `?fs=1` returns `signature` when a key is stored, otherwise `no_key`. The browser was not used. A `?fs=1` filesystem image is still accepted |
| Firmware cannot be changed without detection | Implemented but not practically tested | A digest change fails `ota_decision`. A flashed image was not modified and re-checked on a chip. USB esptool can still replace the whole flash, because secure boot is not burned |

Backward compatibility, and what it costs: a board still running the previous permissive firmware can install this image once, because that older image did not require a key. After this image is running, further OTA needs a stored public key. `hub-provision` sends `fwkey` only when `HUB_FIRMWARE_PUBLIC_KEY` is set. If that variable is absent, the line still finishes and the board refuses later OTA until a key is stored. That is intentional so the factory line and CI do not depend on a signing key. It means a board provisioned without the variable cannot take a network update.

## 2. Secrets and credentials

| Requirement | Class | Evidence and limit |
|---|---|---|
| Server log redaction of passwords, tokens, and database URLs | Implemented and tested | `tests/hub/test_logging_service.py` (included in the 37) |
| Portal backup omits passwords and the device secret | Build verified only | Hub `settingsJson(false)` and `registryJson(false)`. Modules call `toJson(..., false)`. No backup file was downloaded |
| USB `show` prints `set` or `empty`, not the secret or Wi-Fi password | Build verified only | Both module consoles. Not run on a serial port |
| Device secret stored as SHA-256 on the server | Implemented and tested | Existing store. Not replaced in this pass |
| Authorized provisioning | Implemented and tested | `hub-provision` asks for `nonce`, then sends `auth admin <nonce>`. Covered by `tests/hub/test_provision.py` against `FactoryBoard` |
| Recovery of a lost device secret from a backup | Not implemented | The backup no longer contains the secret. Production still holds the credential in the maker CSV. There is no second copy inside the backup |
| NVS encryption | Blocked by an external limitation | Encrypting flash requires burning eFuses. That was not authorized. A flash read-out still yields plaintext settings |
| New default passwords | Not introduced | Factory `admin` / `titi1234` remain for the first connection. Other portal changes stay blocked until both are replaced |

## 3. Web configuration portal

| Requirement | Class | Evidence and limit |
|---|---|---|
| Unauthenticated changes refused | Build verified only | `needAuth` / `needReady` on the hub. Modules return 403 `must_change` for routes other than settings while a default password remains. Not sent over HTTP in this pass |
| Brute-force lock | Build verified only | Five failures, then HTTP 429 for 60 seconds (`PORTAL_LOCKOUT_MS` on the modules, `lockedUntil` on the hub). Not exercised with a client |
| Session expiry | Build verified only | Hub token lifetime is 2 hours (`newToken`). Module tokens last `PORTAL_TOKEN_TTL_MS` (8 hours). Expiry was not waited out |
| Sensitive credentials on a public network | Implemented and tested for the save rule | `cleartext_url_ok` refuses `http://` unless the host is private, loopback, link-local, or `localhost`. The portal itself is still HTTP |

The portal may operate only as the setup access point, and only when the config switch was ON at power-up (or the hub has no identity yet). That network is the board's own Wi-Fi, not the plant LAN and not the Internet. HTTP on that AP has no server authentication: anyone who knows the AP password and is in radio range can talk to it. WPA2 protects the air link only as far as that password holds. Do not forward the portal to a public address. Do not send the device secret, Wi-Fi password, or admin password to any host that fails `cleartext_url_ok`.

## 4. USB command security

The hub image has no USB command console. Identity for the hub is the portal and NVS. The module consoles are the USB surface.

| Requirement | Class | Evidence and limit |
|---|---|---|
| `id`, `secret`, `wipe`, `factory`, `qr`, `serial`, `fwkey` require authorization | Implemented and tested | `FactoryBoard`: those commands answer `refused` until `nonce` and `auth admin <nonce>` |
| Wrong password | Implemented and tested | `refused: password`, and the session is cleared |
| Replayed nonce | Implemented and tested | The nonce is cleared on every `auth`. The same line fails the second time |
| Five failures | Implemented and tested on the simulator | The fifth failure is `refused: locked`, and a later correct password stays locked for that object. The firmware uses a 60 second `millis` lock. That timer was not run |
| Missing authentication | Implemented and tested | `secret` and `id` before `auth` are refused |

`show`, `led`, `help`, `wifi`, `mode`, `server`, `api`, and `save` stay open, as before. `show` does not print secret values.

## 5. GSM and MQTT

| Requirement | Class | Evidence and limit |
|---|---|---|
| Public MQTT without TLS refused | Implemented and tested | `hub/netsec.py` and `tests/hub/test_provision.py` (`test_a_public_cleartext_broker_is_refused_before_the_board_is_opened`). Hub settings return `cloud.tls`. Module `validate` returns `servers.N.tls` |
| Public HTTP for `apiUrl` refused | Implemented and tested | Same `cleartext_url_ok` rule, compiled into both modules |
| GSM has no TLS | Blocked by an external limitation | SIM800L, MC60, and EC200U paths in this tree speak AT commands and plain TCP. There is no TLS stack on that UART |
| GSM data path restricted | Build verified only | `gsm.cpp` attaches data only when `gsmData` is on, the link is down, `cloudTls` is off, and `hostIsPrivate` is true. A public broker never gets a PDP session. The modem was not powered |
| What still crosses the cellular radio | Documented limit | SMS is still clear text to the carrier. That is the modem's SMS path, not MQTT. A private clear-text broker is still allowed on Ethernet and Wi-Fi, because the building hub is on the LAN. That private address is not routed from the cellular network, so the GSM MQTT fallback has no reachable legal destination under this rule |
| MQTT command authorization | Implemented but not practically tested | Module MQTT still requires the device id and secret (or its SHA-256). That handshake was not re-run against a broker in this pass |
| MC60 / EC200U pin map | Blocked by an external limitation | AT sequences exist. The PCB pins and supply were not verified. An invalid modem name still falls back to SIM800L and sets `gsm_fault` |

## 6. OTA and recovery

| Requirement | Class | Evidence and limit |
|---|---|---|
| Digest signature before install | Implemented and tested on the host; build verified on the images | See section 1. `simulators/native_device.py` uses `ota_decision` when `HUB_FIRMWARE_PUBLIC_KEY` is set, including a missing `sig` |
| SHA-256 required | Implemented but not practically tested | Hub and both modules still abort on a digest mismatch or a short download. No truncated or corrupted image was served in this pass |
| Certificate check | Implemented but not practically tested | Hub OTA uses the stored CA (`setCACert`) and does not call `setInsecure`. A wrong certificate was not presented |
| Invalid, unauthorized, incomplete images | Implemented and tested for the signature decision; not for a live download | `no_key` and `signature` cover missing key, missing signature, and a tampered digest. The download abort paths were not fed a partial file |
| Failure leaves the running image | Implemented but not practically tested | The worker returns before `Update.end` on those errors. That path was not observed on a board |
| Automatic rollback | Implemented but not practically tested | Hub `platformio.ini` sets `CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE`. The app calls `esp_ota_mark_app_valid_cancel_rollback()` after 60 seconds. A failed image was not booted, so rollback is not a demonstrated recovery. The Arduino module images use the core's bootloader; this pass does not claim that bootloader rolls back |

## 7. Automated tests added

`tests/hub/test_phase51_security.py` covers:

- missing firmware signature and missing public key
- invalid Ed25519 signature and a modified digest
- a matching signature
- the three firmwares' `no_key` strings
- public clear-text refusal strings, including the GSM `hostIsPrivate` guard
- portal backup and `must_change` / five-failure strings
- USB without authentication, a wrong password, a replayed nonce, and five failures

Existing tests still cover public HTTP and MQTT (`tests/hub/test_netsec.py`, `tests/hub/test_provision.py`), log redaction (`tests/hub/test_logging_service.py`), and the factory provision line.

Not covered by an executed test: a real HTTP login lockout, a downloaded backup file, a partial OTA body, a bad TLS certificate, and any check that needs the chip.

## Remaining warnings

- NVS is plaintext until flash encryption is explicitly approved. That approval was not given.
- The setup portal is HTTP. It is limited to the config-switch access point. It was not opened in a browser.
- Secure boot is off, so a physical USB flash still replaces firmware without a signature.
- Rollback of a crashing image was not executed.
- GSM cannot do TLS. SMS stays clear text. MC60 and EC200U hardware pins are still unverified.
- The factory simulator's lock does not expire after 60 seconds. The firmware lock does. Only the counter was tested.
- A board that never receives `fwPub` cannot take a later network update. Provisioning without `HUB_FIRMWARE_PUBLIC_KEY` is still allowed.
