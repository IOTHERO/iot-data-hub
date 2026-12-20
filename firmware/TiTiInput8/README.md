# TiTi Input-8 firmware

8-channel **digital input module** (ESP32-WROOM-32) for the TiTiSwitch platform. It is the input
counterpart of TiTi Relay-8 (`TiTiRelay8`): the same board family, the same network, provisioning,
portal and Modbus behaviour, but the eight channels are read-only inputs (`i1`..`i8`) and the module
accepts no output commands.

The module talks to the platform over **Wi-Fi / LAN (W5500) / MQTT** (the hub's `native` device
contract), or sits on an **RS-485** bus as a **Modbus RTU slave** behind a central hub or a PLC.

> Status: first version (1.0.0), converted from TiTiRelay8, with the web UI. Try the UI without a board: `python tools/mock_portal.py` (password `admin`).

## Pins

| Input | GPIO | Note |
|---|---|---|
| i1 | 5 | strapping pin; fine as an input |
| i2 | 18 | |
| i3 | 19 | |
| i4 | 21 | |
| i5 | 22 | |
| i6 | 23 | |
| i7 | 13 | |
| i8 | 36 | input only. PCB 14021011 still wires this channel to GPIO12; move that wire and its pull-up before flashing this firmware |

Other pins: LED DATA 14, LED RUN 27, RS-485 SE 4 / RX 16 / TX 17, config switch GPIO39
(input only, external 4.7 kΩ pulldown, ON = HIGH), W5500 reset GPIO26 (active LOW, external
10 kΩ pull-up). LAN SPI is SCK 25, MOSI 33, CS 32, MISO 35, INT 34. GPIO12 is unused and must
stay LOW at boot (it is a flash-voltage strap).

The input circuit (opto-isolator or divider, pull-up or pull-down, 24 V or dry contact) is hardware
that is not in this repository. The firmware reads a logic level; the **active level** (HIGH or LOW)
and the **internal pull** are settings (`diActiveHigh`, `diPull`) in the portal.

## Behaviour

- Every input is sampled every `DI_SAMPLE_MS` (2 ms). A change is accepted only after it has stayed
  stable for `diDebounceMs` (default 20 ms).
- Each accepted change is sent at once to the platform (telemetry) and is logged as `input N ON/OFF`.
- Each input counts its **activations** (rising edges) since boot, for pulse counting (meters, flow,
  speed). Counters are in RAM and clear on reset.
- There are no outputs, no relays, no interlocks and no link-loss actions.
- Commands from the platform are refused with an `ack` of `failed` and error `unsupported`, except
  `identify` (both LEDs blink for 10 s).
- Offline rules from the hub are kept and run while the server is out of reach (triggers `time` / `interval` / `value`, conditions on the inputs, Jalali calendar and holidays). The module has no writable tag, so a `write` action is refused and logged, a `delay` runs, and every rule run is reported in `local_log`. Input changes while the server is out of reach are reported there too (`by: input`).
- Defaults: **active LOW** (an input pulled to ground is active) with the internal **pull-up**; both are settings.

## Telemetry (platform, `d/<id>/telemetry`)

```json
{"ts": 1790000000000, "values": {"input_1": true, "input_2": false, "uptime_s": 120}}
```

## Modbus RTU map (slave)

| Table | Address (internal) | Content |
|---|---|---|
| Discrete (FC2) | 0..7 | input 1..8, 1 = active |
| Input (FC4) | 0 | input bits (bit i = input i+1) |
| | 1 | config switch (bit 7) |
| | 2 | Modbus address; 3 firmware version (major<<8 \| minor) |
| | 4..5 | uptime, seconds (32 bit) |
| | 6, 7 | good frames, CRC errors |
| | 8, 9 | boot count, safe mode |
| | 10..25 | activations of input 1..8 (two registers each, 32 bit) |
| Holding (FC3, FC6, FC16) | 0 | command: 2 = identify, 0 = nothing; other values are refused |
| Coil | none | FC1, FC5, FC15 are refused with exception 02 |

The start address of each table is set in the portal (`mb.base`), as in TiTiRelay8.

## Source files

| File | What |
|---|---|
| `config.h` | all settings in one place: pins, timings, defaults, the `Settings` structure |
| `core.h` | the interfaces between the parts |
| `TiTiInput8.ino` | main program, log, health/watchdog, config switch, LEDs, production console |
| `digital_inputs.cpp` | the eight inputs: sampling, debounce, activation counters |
| `settings.cpp` | saving and loading settings (versioned), identity backup, label, CA |
| `net.cpp` | LAN (W5500) and Wi-Fi, clock |
| `cloud.cpp` | MQTT: one uplink, the hub on the LAN or the cloud server |
| `hubapi.cpp` | HTTPS to the hub: local key, firmware update |
| `local.cpp` | read-only local status over the home Wi-Fi |
| `rules.cpp` | offline rules while the server is out of reach; a write is refused because this module has no output |
| `modbus.cpp` | Modbus RTU slave |
| `portal.cpp` | config portal (web) and settings JSON |
| `platform/product-template.json` | the product for the maker panel: 8 `digital_input` tags, native and Modbus bindings |

## Build

Same as TiTiRelay8 (Arduino IDE 2 or arduino-cli, ESP32 Dev Module, partition scheme
**Minimal SPIFFS (1.9MB APP with OTA / 190KB SPIFFS)**, ArduinoJson 7, ESP Async WebServer 3,
Async TCP 3). Open `TiTiInput8.ino` (the sketch name must match the folder name).

The release folder (`release/TiTiInput8-<version>/`, made by `tools/build_release.ps1`) is not in git.

## Open items

1. Hardware check of the input circuit on a real board (level, and that input 8 is on GPIO36).
2. Link-loss actions are not used: there is no output to act on.
