# Firmware final status

Date: 2026-12-15 (build rows); 2026-12-19 (Package A1 command recovery); 2026-12-20 (Phase 16 software readiness). No board was flashed.

| Item | Class |
|---|---|
| Hub firmware clean build | BUILD VERIFIED (2026-12-20 PIO rebuild SHA-256 `8e781ed2…`; 2026-12-19 86.3% flash — see `FIRMWARE_BUILD_AND_PROTOCOL_CONFORMANCE_REPORT.md`) |
| Output firmware (`TiTiRelay8.ino.bin` 1,488,832 bytes; sketch 1,488,680 bytes, 75%; RAM 67,044 bytes, 20%) | BUILD VERIFIED |
| Input firmware (`TiTiInput8.ino.bin` 1,479,072 bytes; sketch 1,478,920 bytes, 75%; RAM 66,252 bytes, 20%) | BUILD VERIFIED |
| Offline journal, priority, checksum, torn slot | IMPLEMENTED AND TESTED on the host. BUILD VERIFIED in the hub image |
| Waiting commands restored from NVS `cmds` | BUILD VERIFIED. Not booted |
| In-flight commands (sent, awaiting module ack) in NVS `cmds` (`"f":true`) | CODE COMPLETE (Package A1 `broker.cpp`). TESTED via `hub/firmware_cmd_queue.py`. Not booted |
| Terminal command dedup NVS `cmdDone` | CODE COMPLETE (Package A1). TESTED host model. Not booted |
| Hub OTA HTTPS + CA + SHA-256 required | BUILD VERIFIED. No download was performed |
| Automatic rollback of a bad image | NOT DEMONSTRATED (hardware BLOCKED). Bootloader rollback flag expected in sdkconfig. Apps call `esp_ota_mark_app_valid_cancel_rollback()` after 60 s. A bad image was not booted |
| SIM800L AT path | BUILD VERIFIED. HARDWARE not attached |
| MC60 and EC200U AT paths | BUILD VERIFIED as different command sequences. Pins and supply BLOCKED on hardware evidence |
| W5500 init and `netMode` | BUILD VERIFIED. No cable test |
| `pulse_s`, atomic FC16, 32-bit snapshot | IMPLEMENTED AND TESTED against the simulator |
| Input edge log separate from the 250 ms snapshot | BUILD VERIFIED |
| Input counters in NVS | BUILD VERIFIED. Power-loss window of 5 s not measured |
| Settings save leaves the previous `cfg` if the staging write fails | BUILD VERIFIED |
| Wire states `received` / `done` / `failed` | IMPLEMENTED AND TESTED on the RS-485 simulator and the driver. The longer CREATED…CANCELLED list is a map, not a second protocol |

Known limits that are not open defects: the 8 KB journal is not a historian; `local_log` keeps 40 edges; GSM on 4G is plain MQTT; `HAS_LAN` stays 0 on the default module image.
