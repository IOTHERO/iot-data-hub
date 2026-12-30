# Firmware build report

Date: 2026-12-15. No board was flashed.

## Hub (`firmware/esp32-hub`)

| Item | Value |
|---|---|
| Tool | PlatformIO 6.2.0, `pio run -t clean` then `pio run` |
| Platform | pioarduino Espressif 32 (55.3.312), Arduino core 3.3.12 |
| Board | esp32dev |
| Partition file | `partitions.csv`: nvs 64 KB, otadata, app0 = app1 = 0x1B0000, LittleFS 512 KB |
| Libraries | ArduinoJson 7.4.3, PicoMQTT 1.3.0, plus the core's HTTPClient, Update, Ethernet, LittleFS |
| Result | SUCCESS, 350 s |
| RAM | 17.6 % (57,624 / 327,680 bytes) |
| Flash | 85.1 % (1,505,105 / 1,769,472 bytes) |

`board_build.arduino.custom_sdkconfig` asks for `CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE`. The prebuilt ESP32 sdkconfig already sets that flag. This build did not boot a bad image.

## Output board (`firmware/TiTiRelay8`)

| Item | Value |
|---|---|
| Tool | Arduino CLI 1.6.0 |
| Core | esp32:esp32 3.3.10 |
| FQBN | `esp32:esp32:esp32:PartitionScheme=min_spiffs` |
| Script | `tools/build_release.ps1` (release image; not required for the compile check) |
| Result | Compiles. `TiTiRelay8.ino.bin` is 1,488,832 bytes |
| Program storage | 1,488,680 bytes (75% of 1,966,080) |
| RAM | 67,044 bytes (20% of 327,680) |

Hardware macros in `config.h` were not changed to make the compile succeed. Default `HAS_LAN` stays 0.

## Input board (`firmware/TiTiInput8`)

Same core, FQBN, and partition scheme as the output board. A paired `--clean` with the output build was stopped because the two compiles contended. A later single compile of the current sources succeeded.

| Item | Value |
|---|---|
| Result | `TiTiInput8.ino.bin` is 1,479,072 bytes |
| Program storage | 1,478,920 bytes (75% of 1,966,080) |
| RAM | 66,252 bytes (20% of 327,680) |

## What was not a mock

The three images are the sketch sources. Simulators under `simulators/` are for host tests. They are not substituted into the firmware binaries.
