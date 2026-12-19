# TiTi Input-8: DEVICE 8DI digital input module (module 3)

Eight read-only digital inputs on an ESP32, for door/fault contacts, 3-wire NPN/PNP sensors and slow
pulse meters. Firmware: `firmware/TiTiInput8/` (this repository). Detailed analysis:
[`input8/`](input8/README.md) — hardware, firmware, interfaces, channel map, integration, findings.

> Status: **not tested on hardware**. Two critical hardware findings block production
> (§ 9): the GPIO12 boot hazard and the logic-rail voltage.

## 1. Role

Field input module of the TiTiSwitch family, the input counterpart of DEVICE 8DO (module 2). It reads
eight inputs, debounces them, counts activations and reports them; it has no outputs and refuses
every command except `identify`. It runs in one of three places:

- **standalone** on Wi-Fi or LAN, as a platform device (`d/<id>/…`, TLS 8883);
- **behind the TiTi Hub** (module 1): MQTT on the building LAN (1883), or on the hub's RS-485 bus
  as Modbus slave (`"kind": "input"`, FC2);
- **plant device** on any Modbus RTU master (hub `modbus_rtu` driver, PLC) or a generic MQTT broker.

## 2. Hardware

PCB revision **14021011** (Proteus 8.16, Gerbers 2024-01-28), 2 layers, ≈152 × 87 mm. MCU: a 30-pin
**ESP32 DevKit** (ESP32-WROOM-32, 4 MB flash) on headers. Supply 12–24 V DC (1 A fuse, 1N5408
reverse block, 36 V zener crowbar, EMI-1A filter) → LM2596S-3.3 → AMS1117-3.3. Inputs: PC817
optocouplers, active LOW at the MCU; channels 3–8 dry contact (self-wetted) or voltage, channels 1–2
3-wire sensors with an NPN/PNP slide switch. **Not galvanically isolated** from logic. RS-485:
ADM2682E (isolated) or MAX485 (alternative), SM712 TVS, fixed 120 Ω. 8-way DIP switch (address on
this revision; DIP 8 = config switch).

### Pins

| Function | config.h | GPIO | Notes |
|---|---|---|---|
| LED DATA | `PIN_LED_DATA` | 14 | active HIGH through 2.2 k |
| LED RUN | `PIN_LED_RUN` | 27 | active HIGH through 2.2 k |
| RS-485 DE+/RE | `PIN_RS485_SE` | 4 | HIGH = send; 10 k pull-down |
| RS-485 RX | `PIN_RS485_RX` | 16 | UART2; swap with TX in the portal if needed |
| RS-485 TX | `PIN_RS485_TX` | 17 | UART2 |
| Config switch | `PIN_CONFIG` | 39 | input-only; external 4.7 k pull-down, switch to +3.3 V, ON = HIGH; firmware `INPUT` |
| W5500 SCK | `PIN_ETH_SCK` | 25 | LAN revision only (no PCB yet) |
| W5500 MOSI | `PIN_ETH_MOSI` | 33 | LAN revision only |
| W5500 CS | `PIN_ETH_CS` | 32 | LAN revision only |
| W5500 MISO | `PIN_ETH_MISO` | 35 | LAN revision only |
| W5500 INT | `PIN_ETH_INT` | 34 | LAN revision only, needs a 10 k pull-up |
| W5500 RST | `PIN_ETH_RST` | 26 | external 10 k pull-up, active LOW; firmware pulses it, then `ETH.begin` with rst = -1 |

Inputs (`DI_PINS`): i1 GPIO5, i2 18, i3 19, i4 21, i5 22, i6 23, i7 13, i8 GPIO36 —
full map in [`input8/channel-map.md`](input8/channel-map.md). Input 8 left GPIO12 (a boot strap
that sits HIGH when the contact is open). GPIO36 is input-only, so the channel's pull-up has to
move with the wire; the firmware does not enable an internal pull on it. PCB 14021011 still shows
MCU_DI8 on GPIO12 and must be reworked before this firmware is flashed on it. W5500 uses the
former address-switch pins (SCK 25, MOSI 33, CS 32, MISO 35, INT 34). The config switch is
GPIO39 and W5500 reset is GPIO26. `HAS_LAN 0` skips the reset pulse and still reads the
switch on GPIO39. Flash: Minimal SPIFFS (2 × 1.9 MB app, 128 KB LittleFS
at 0x3D0000).

## 3. Interfaces and ports

| Port / bus | Direction | Protocol | Security |
|---|---|---|---|
| MQTT client | out, 8883 / 1883 | platform contract or generic topics | device id + secret, TLS with the device CA |
| HTTPS client | out | `/ingest/v1/devices/<id>/config|rules|firmware` | Bearer secret |
| Local API | in, TCP `LOCAL_DEFAULT_PORT` 8080, mDNS `_titiswitch._tcp` | `/local/v1/info|nonce|state|time` (read-only, command → 405) | HMAC-SHA256 + single-use nonce |
| Config portal | in, 80 on its own AP `TiTi-I8-XXXX` (config mode only) | REST + WebSocket + OTA upload | WPA2 + admin password, lockout |
| RS-485 | Modbus RTU slave | FC 2, 3, 4, 6, 8, 16 | none (bus) |
| USB serial | 115 200 baud | production console (`hub-provision`) | none (physical access) |

Details: [`input8/interfaces.md`](input8/interfaces.md).

## 4. Protocols and data flows

Up: `d/<id>/telemetry` `{"ts", "values": {"input_1..8": bool, "count_1..8": uint32, "uptime_s"}}`
on every accepted change (≥ 250 ms apart) and every `telemetryS` (default 30 s). An edge that
ends before the next publish stays true in that message (a latch), then the latch clears.
`state` (retained, LWT), `ack`,
`pairing`, `local_log`, `ota/status`. Down: `cmd` (`identify` only), `config` (local key, hub
time), `rules`, `ota`.

Modbus map (wire address = table start + index): discrete inputs 0–7 = inputs 1–8; input registers
0 state bits, 1 config switch (bit 7), 2 address, 3 firmware, 4–5 uptime, 6/7 frames/CRC errors,
8/9 boots/safe mode, 10–25 activation counters (uint32, high word first); holding 0 ← 2 = identify.

Link loss: nothing to act on (no outputs). Input changes while the server is unreachable are kept
(40 entries) and sent in `local_log` after reconnect; offline rules run but can only log.

## 5. Place in the data model

Product template `docs/platform/products/titi-input8.json` (= `firmware/TiTiInput8/platform/product-template.json`):

| Key | Kind | Type | Access | Native | Modbus RTU binding |
|---|---|---|---|---|---|
| `input_1` … `input_8` | `digital_input` | bool, states OFF/ON | read | telemetry `values` | discrete input 0–7 |
| `count_1` … `count_8` | variable (hidden) | uint32 | read | telemetry | input register 10, 12, … 24 |
| `uptime_s` | variable (hidden) | uint32, s | read | telemetry | input register 4 (2 registers) |

Paths: `platform.devices.<device_id>.input_N`. No writable tag, no commands. As a YAML device:
`<site>.<area>.<device_id>.input_N`, plus `count_N` and diagnostics over Modbus
([`input8/di8_rtu.example.yaml`](input8/di8_rtu.example.yaml)).

## 6. Server-side components

| File | Role |
|---|---|
| `docs/platform/products/titi-input8.json` | product template |
| `backend/mqtt_ingest.py`, `hub/drivers/native.py` | native contract (ingest, ack, local_log) |
| `backend/hub_relay.py`, `firmware/esp32-hub/rs485.cpp` | path behind the TiTi Hub (`kind: input` → FC2) |
| `hub/drivers` `modbus_rtu`, `mqtt` | YAML plant-device paths |
| `hub/provision.py` | production console (`hub-provision`) |
| `simulators/native_device.py` (`input8`) | native simulator |
| `tests/platform/test_titi_input8_template.py` | template + simulator |
| `tests/platform/test_input8_hardware.py` | this page vs `config.h`, template copies, YAML examples |

## 7. Security and the control-safety rule

The module accepts no writes, so `backend/control.py` never sends it anything: commands get
`ack failed / unsupported`, the local `command` route answers 405, Modbus coils are refused
(exception 02) and holding register 0 only accepts `identify`. Defaults that must change at
installation: portal admin `admin`, AP password `titi1234`. While either is still the default, the
portal refuses every other change. Secrets stay in plain NVS (flash encryption is not burned).
USB commands that change identity need `nonce`, then `auth <admin password> <nonce>`. The nonce
is single use. Five wrong passwords lock the console for 60 seconds. OTA checks SHA-256 and the
Ed25519 digest signature. A board with no stored public key refuses the image (`no_key`).

## 8. Limits

| Item | Value |
|---|---|
| Inputs | `DI_COUNT` 8 |
| Sampling period | `DI_SAMPLE_MS` 2 ms, polled in `loop` |
| Debounce | `DEFAULT_DI_DEBOUNCE_MS` 20 ms (1–5000) → ≈25 Hz maximum |
| Telemetry period | `DEFAULT_TELEMETRY_S` 30 s (5–3600); minimum gap `MQTT_TELEMETRY_MIN_GAP_MS` 250 ms |
| Servers | `MAX_SERVERS` 4. A hub seen on the LAN is the only uplink; the cloud address is the fallback |
| Offline log | `LOCAL_LOG_ENTRIES` 40 |
| Offline rules | `RULES_MAX_COUNT` 32, `RULES_MAX_JSON_BYTES` 12 KB |
| Modbus | 1200–115200 baud, `MB_INPUT_COUNT` 26 input registers, frame 256 bytes |
| Counters / uptime | 32-bit, RAM; uptime wraps after 49.7 days |
| Input current | ≈4 mA at 24 V |

## 9. Integration status

Done: firmware in this repository; product template, simulator and tests; ESP32 hub reads the module on
RS-485; YAML examples validated; detailed analysis and findings
([`input8/issues.md`](input8/issues.md)).

Open, blocking production:
- **H1** Closed in firmware: input 8 is GPIO36, not the GPIO12 strap. A 14021011 board still has
  the net on GPIO12; move that wire and its pull-up before flashing this firmware.
- **H2** LM2596S-3.3 feeding two AMS1117-3.3 → logic rails ≈2.2 V. This is the power supply, not a
  GPIO. The fix is to fit LM2596S-5.0 (or feed the AMS1117 from a real 5 V rail). Firmware cannot
  change that voltage.
- **H3** 17 resistor values missing from the schematic.

Open, functional: inputs not isolated (H5). Each debounced edge is a `local_log` entry,
online or offline, and is sent in batches at the 250 ms telemetry rate. Counters persist in
NVS and can lose at most the last 5 s on power loss. The 250 ms gap limits telemetry snapshots,
not edge capture. Hardware test: **not done**.

## 10. Commissioning and tests

```powershell
# server side, no hardware
.venv\Scripts\python.exe -m pytest -q tests/platform/test_input8_hardware.py tests/platform/test_titi_input8_template.py
# firmware release (PowerShell, in firmware/TiTiInput8; Arduino IDE 2 with esp32 core 3.x)
powershell -ExecutionPolicy Bypass -File tools\build_release.ps1 -Ca ..\..\deploy\ca\ca.crt
# flash only after input 8 and its pull-up are on GPIO36, not GPIO12
release\TiTiInput8-1.1.0\flash.bat COM5
# portal UI without a board
python tools\mock_portal.py
```

Bench and site checks: [`input8/hardware.md` § 8](input8/hardware.md) and
[`input8/integration.md`](input8/integration.md) (commissioning).
