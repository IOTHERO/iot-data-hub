# TiTi Input-8 — firmware analysis

Firmware 1.0.0 (`FW_MODEL TI8-ESP32`), Arduino-ESP32 core 3.x, ESP32 Dev Module, partition scheme
**Minimal SPIFFS** (1.9 MB app × 2 for OTA, 128 KB LittleFS at 0x3D0000). Libraries: ArduinoJson 7,
ESP Async WebServer 3, Async TCP 3; ESP-IDF `esp-mqtt`, `esp_http_client`, mbedTLS. About
3,800 lines of C++ plus a 92 KB single-page web UI.

The firmware was converted from TiTiRelay8 (8-channel relay module) and keeps its network, portal,
provisioning, OTA, local-control and offline-rule machinery. Outputs, interlocks and link-loss actions
were removed.

## 1. Files

| File | Lines | Role |
|---|---|---|
| `config.h` | 332 | every pin, timing, limit and default; the `Settings` struct (NVS blob) |
| `core.h` | 253 | interfaces between the parts |
| `TiTiInput8.ino` | 655 | `setup`/`loop`, log ring, watchdog/safe mode, config switch, LEDs, production console |
| `digital_inputs.cpp` | 82 | the eight inputs: sampling, polarity, debounce, activation counters |
| `settings.cpp` | 397 | defaults, validation, versioned NVS blob, identity backup keys, label, CA |
| `net.cpp` | 245 | W5500 LAN + Wi-Fi station (main/backup SSID), auto fail-over, NTP |
| `cloud.cpp` | 447 | MQTT client: up to 4 servers in order, platform or generic topics |
| `hubapi.cpp` | 243 | HTTPS to the hub: local key, offline rules, firmware download (own task) |
| `local.cpp` | 336 | signed local HTTP API on the home network (read-only), mDNS, offline event log |
| `rules.cpp` | 333 | offline rules (Jalali calendar, holidays) while the server is unreachable |
| `modbus.cpp` | 347 | Modbus RTU slave on RS-485 (own task) |
| `portal.cpp` | 650 | config portal: AP + captive DNS + REST + WebSocket + OTA upload |
| `data/` | | portal UI (`index.html`, `qr.js`) on LittleFS; Persian is B Yekan, English is Arial |
| `tools/build_release.ps1` | 152 | release folder: full/OTA/LittleFS images, flash scripts, SHA-256 |
| `tools/mock_portal.py` | 185 | runs the portal UI on a PC without a board |
| `platform/product-template.json` | | the maker-panel product (8 `digital_input` tags) |

## 2. Run modes (chosen once at boot)

| Condition at power-up | Mode | What runs |
|---|---|---|
| config switch (DIP 8, GPIO26) ON, or no link chosen yet | **Portal** | AP `TiTi-I8-XXXX` (WPA2, default `titi1234`), `http://192.168.1.100/`, admin `admin`; inputs keep sampling and show live; no telemetry |
| `mode = wifi` | **Network** | LAN/Wi-Fi + MQTT + hub API + local API + offline rules |
| `mode = rs485` | **RS-485** | Modbus RTU slave task only (no network at all) |

The config switch is read 9 times at boot (majority vote). While running: ON for 3 s in network mode
sends a pairing request; 5 toggles in 15 s in portal mode is a factory reset (identity kept).

## 3. Tasks and timing

| Task | Core / prio | Period | Work |
|---|---|---|---|
| Arduino `loop` | 1 / 1 | `delay(2)` | watchdog feed, config switch (10 ms / 50 ms debounce), **inputs (2 ms)**, LEDs, console, mode loop |
| `modbus` | 1 / 3 | 1 tick | UART2 byte assembly, t3.5 silence, CRC, reply |
| `hubapi` | 0 / 1 | queue | HTTPS fetches and OTA |
| esp-mqtt | lib | events | MQTT I/O; callbacks only parse and queue |
| AsyncTCP | lib | events | portal / local HTTP |

Watchdog: 8 s on `loop` and the Modbus task. Three abnormal resets in a row (panic, WDT, brown-out) set
**safe mode**; on this module that only lights the fault pattern and sets Modbus input register 9.
Free heap below 16 KB for 30 s causes a controlled restart.

## 4. Acquisition and processing

`digital_inputs.cpp`:

1. Every `DI_SAMPLE_MS` (2 ms) from `loop`: read the eight GPIOs (`digitalRead`).
2. Polarity: `active = diActiveHigh ? level : !level` (default active LOW, matches the PCB).
3. Debounce: a new level must hold for `diDebounceMs` (1–5000 ms, default 20 ms) to be accepted.
4. On an accepted change: update the state byte, bump a global change counter, and on an inactive →
   active edge bump that channel's 32-bit **activation counter** (RAM, cleared at reset). Log
   `"<name> ON/OFF"`.

Consumers:

| Consumer | Trigger | Content |
|---|---|---|
| MQTT telemetry | change (≥ 250 ms since the last one) or every `telemetryS` (5–3600 s, default 30 s) | `input_1..8` booleans + `uptime_s` |
| `local_log` | change while the server link is down | `{tag, value, by:"input", at}` (40 entries, oldest dropped) |
| Modbus | on request | discrete inputs, state word, counters |
| Portal | change, else every 400 ms | state, counters, health, log |
| Offline rules | change or each minute | `value` triggers and conditions |

Limits that follow from this design:

- **Sampling is in the main loop, not an interrupt.** Anything that blocks `loop` (Wi-Fi start, NVS
  writes, the LittleFS mount in portal mode) delays sampling; a pulse shorter than the stall is lost.
  Practical maximum: about 1 / (2 × debounce), 25 Hz at the default.
- **Telemetry carries the state, not the edges.** Two changes inside 250 ms (or a pulse shorter than
  that) reach the server as one state, or as nothing. Short events and pulse counts are visible only
  through Modbus (counters) or the portal.
- **Activation counters are not sent over MQTT** and are lost at every reset.
- `uptime_s` and the Modbus uptime come from 32-bit `millis()` and **wrap after 49.7 days**.
- No `ts` in telemetry until the clock is valid (NTP or hub `time`); the hub then stamps on receipt.

## 5. Persistence (NVS)

| Namespace | Content |
|---|---|
| `cfg` | `Settings` blob (version 1), custom CA PEM |
| `ident` | backup of device id, secret/server, hub URL, link mode, main Wi-Fi |
| `hl` | boot counter, abnormal-reset counter |
| `loc` | local-control key, version, port |
| `rules` | last offline-rule JSON |
| `ota` | pending OTA job id and version |
| `label` | QR link and serial number (production) |

`settings::load()` only accepts a blob of **exactly** `sizeof(Settings)` with `version == 1`. The
header comment promises that shorter blobs from older firmware are read onto defaults; the code does
not do that yet. The first struct change will therefore fall back to "identity restored, mode unset"
(the portal opens). Fix that before 1.1.

Secrets (Wi-Fi, device secret, admin password) are stored in plain NVS; flash encryption is not
enabled, so physical access to the board means access to its secret.

## 6. Security model

| Surface | Protection |
|---|---|
| MQTT | username = device id, password = device secret; TLS with the device CA (`/ca.pem` in LittleFS or pasted in the portal), else the ESP-IDF public bundle |
| Hub HTTPS | `Authorization: Bearer <secret>`; an `http://` `apiUrl` is accepted and would send the secret in clear |
| OTA | offer over MQTT (authenticated), image over HTTPS, size + SHA-256 checked before `Update.end`; no code signing, no rollback check |
| Local API | HMAC-SHA256 with a 32-byte key from the hub, single-use 30 s nonces, constant-time compare; read-only |
| Portal | only in config mode; WPA2 AP, admin password, 32-hex tokens (8 h), 5 failures → 60 s lock |
| USB console | none: anyone with the USB cable can rewrite id/secret or `wipe yes` (production tool) |

## 7. Findings (firmware)

| # | Severity | Finding | Recommendation |
|---|---|---|---|
| F1 | High | Activation counters exist only on Modbus/portal; pulse counting is impossible over MQTT/platform. | Add `count_1..8` (uint32) to telemetry and the template; keep them in RTC memory across soft resets. |
| F2 | High | State-only telemetry with a 250 ms gap drops short events. | Send an event per accepted edge (queue), or latch "changed since last report" bits. |
| F3 | Medium | Polling in `loop` (no ISR): sampling stalls with the loop. | GPIO interrupt + timestamp, or a dedicated 1 ms sampling task on core 1. |
| F4 | Medium | `uptime_s` wraps after 49.7 days. | Use `esp_timer_get_time() / 1000000` (64-bit). |
| F5 | Medium | Settings loader rejects any other blob size (see §5). | Implement the documented "shorter blob onto defaults". |
| F6 | Medium | 32-bit Modbus values are built register by register; a read can tear across an increment. | Snapshot the 32-bit value once per request. |
| F7 | Medium | OTA without app rollback: an image that passes SHA-256 but crashes at start is not reverted automatically (safe mode only flags it). | Enable `CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE` and mark the app valid after a stable minute. |
| F8 | Low | `README.md` says rules are ignored; `rules.cpp` runs them (with `write` refused). | Fix the README line. |
| F9 | Low | Relay-era comments and UI strings (`core.h` "relays", console "TiTiRelay8.ino", portal "relay test", UI link-loss/relay tooltips, "Coil start (relays)"). | Clean up. |
| F10 | Low | `mock_portal.py` returns `secure` where the firmware returns `lock` in `/api/scan`. | Align. |
| F11 | Low | `HAS_LAN 1` by default while no LAN board exists. | Build `HAS_LAN 0` for the 14021011 PCB. |
| F12 | Info | Offline rules can only log on this module (no writable tag); they are still useful as `local_log` markers. | Document; no change. |

## 8. Source control

The source folder `3. TiTiInput8` is a **clone of the TiTiRelay8 repository** (`origin` =
`IOTHERO/TiTiRelay8`), and the Input-8 conversion is **uncommitted** in its working tree. A commit +
push from that folder would overwrite the relay firmware's history. This subproject
(`firmware/TiTiInput8/` in the hub repository) is now the versioned copy; see `README.md` in this folder.
