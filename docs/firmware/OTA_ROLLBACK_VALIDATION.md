# OTA and rollback validation

## Layout

`firmware/esp32-hub/partitions.csv` has `otadata`, `app0`, and `app1` of equal size (0x1B0000). The previous application slot is what the bootloader can return to. `tests/platform/test_hub_hardware.py::test_ota_has_two_slots_and_the_page_does_not_claim_rollback_is_proven` checks that table and that this page's claim stays limited. The test passed.

The output and input sketches use Arduino `PartitionScheme=min_spiffs`, which is the scheme their `sketch.yaml` names because the image is larger than the default 1.25 MB app.

## Hub update from the server

Down message `hub_firmware` (`firmware/esp32-hub/broker.cpp`, `hubOtaArm`):

- URL must start with `https://`.
- `S.cloudCa` must be set. `setInsecure` is not used.
- The body is hashed with SHA-256 while it is written.
- A missing or non-matching 64-character hash calls `Update.abort()`.
- A short body (`left > 0`) is rejected.
- Success reports `ack` status `done` and restarts.
- Portal upload (`portal.cpp`, `/api/ota`) is unchanged.

No update was downloaded in this review. There is no host simulation of `hubOtaArm`.

## Boot confirmation

All three sketches call `esp_ota_mark_app_valid_cancel_rollback()` once after 60 s and log a non-OK result.

The prebuilt classic-ESP32 sdkconfig used by PlatformIO (`framework-arduinoespressif32-libs/esp32/sdkconfig`) and by Arduino core 3.3.10 (`esp32-libs/3.3.10/sdkconfig`) both contain `CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE=y`. That is the configuration of the bootloader image those packages flash. It is not a boot of a deliberately bad image.

## What is not claimed

Automatic rollback is not complete. A bad image was not booted, and the previous image was not observed to return. Previous-slot preservation follows from the two OTA partitions plus that bootloader flag, and it still needs a board.
