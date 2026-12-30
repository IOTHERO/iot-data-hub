# DEVICE 8DO (TiTi Relay-8): relay output module (module 2)

An eight-channel 24 V relay output module on an ESP32. It runs standalone, sits behind the TiTi
Hub, or works as a Modbus RTU slave for the hub or a PLC.

| | |
|---|---|
| Firmware | `firmware/TiTiRelay8/` (Arduino; copy of `IOTHERO/TiTiRelay8` at `fc2fc3b`; `config.h` `FW_VERSION` = 1.1.0, `FW_MODEL` = `TR8-CPU`) |
| Server side | `hub/drivers/native.py`, `backend/mqtt_ingest.py`, `backend/hub_relay.py`, `backend/api/local.py` / `home.py` / `versions.py`; the `modbus_rtu` and `mqtt` drivers for YAML devices |
| Contract (source of truth) | `firmware/TiTiRelay8/README.md`, `docs/platform.md` "Device connectivity", [relay8/interfaces.md](relay8/interfaces.md) |
| Reference model | `simulators/titi_relay8.py` (8DO in the native simulator: `simulators/native_device.py`) |
| Product template | `docs/platform/products/titi-relay8.json` (equal to `firmware/TiTiRelay8/platform/product-template.json`) |
| Detailed analysis | [relay8/](relay8/README.md): hardware, firmware, interfaces, integration, issues, netlist |
| Status | compiled (arduino-esp32 3.3.10, 1.47 MB = 75 % of the app slot), model and driver tests pass, **not tested on hardware against this hub** |

`tests/platform/test_relay8_hardware.py` checks this page against `firmware/TiTiRelay8/config.h`.
When a pin or limit changes in the firmware, change it here in the same commit.

## 1. Role

The module switches loads: lighting, pumps, valves, door openers (pulse), shutters and reversing
motors (interlock pairs). It switches only on command and has no sensors of its own. It is used
three ways ([relay8/integration.md](relay8/integration.md) §1):

| Path | Module mode | Hub side |
|---|---|---|
| Standalone platform device | network (Wi-Fi or W5500 LAN), MQTT/TLS 8883, `d/<id>/…` | `protocol: native`, product binding `native` |
| Behind the TiTi Hub | network (hub LAN address, 1883), or RS-485 slave of the hub's bus | `backend/hub_relay.py`, `firmware/esp32-hub/broker.cpp` / `rs485.cpp` |
| Plant device | RS-485 slave, or a generic MQTT broker | YAML `protocol: modbus_rtu` / `mqtt` |

While cut off from the server it keeps working: signed local control from the phone, offline
rules after 60 s, a link-loss action, and relay state restored after a power cut.

## 2. Hardware

PCB revision **14021011** (Jan 2024, Proteus; design files in `Mahdiyan/8 DO/`, outside the
repository), 152 × 87 mm, 2 layers. Full analysis: [relay8/hardware.md](relay8/hardware.md).

- **MCU:** a 30-pin ESP32 DevKit (ESP-WROOM-32, 4 MB flash) on headers. USB serial and
  EN/BOOT come from the DevKit.
- **Flash layout** (Minimal SPIFFS): `nvs` 20 KB @0x9000, `otadata` @0xE000, `app0` / `app1`
  1.875 MB @0x10000 / 0x1F0000, LittleFS (web UI) 128 KB @0x3D0000, `coredump` 64 KB @0x3F0000.
- **Power:** **24 VDC** on VIN (pin 1 +, pin 3 −, pin 2 not connected). 1N5408 reverse
  protection, fuse, 36 V Zener, EMI filter → `+VREL` (relay coils). LM2596 buck → DevKit VIN, and
  AMS1117-3.3 → RS-485 and the switch. About 0.3 A with all relays on. The schematic value
  LM2596S-**3.3** must be a 5 V part on a working board (issue H3).
- **Outputs:** ULN2803 low-side drivers. Channels 1–2: Omron G2R SPDT (COM/NO/NC, 10 A class).
  Channels 3–8: Omron G6D-1A SPST-NO (5 A class). Each channel has a flyback diode, an RC across
  the coil and a coil LED. There is no contact feedback.
- **RS-485:** MAX485 (not isolated) *or* ADM2682E (5 kV isolated), never both. 120 Ω and 1 k bias
  on every board. A 2-pole A/B terminal, no bus ground. With the ADM2682E fitted, turn on
  "Swap RX/TX".
- **Connectors:** VIN (3-pole), J1/J2 (3-pole: NO, NC, COM), J3..J8 (2-pole), PORT (A, B), the
  DevKit's micro-USB. LAN revision: RJ45 on a W5500 module.
- **Revisions:** 14021011 has an 8-way DIP switch (AD1..AD7 on GPIO 36, 39, 34, 35, 32, 33, 25;
  AD8 on 26). The LAN revision (change sheet `firmware/TiTiRelay8/docs/hardware-lan-rev-fa.md`)
  replaces AD1..AD7 with a W5500. Config switch GPIO39; W5500 reset GPIO14; RUN LED GPIO27 only
  (no separate DATA LED; GPIO2 free). Channel 8 GPIO26 on both modules. GPIO12 unused.
  `HAS_LAN 0`
  skips the W5500 reset pulse; config on GPIO39.

### Pins

| Function | config.h | GPIO | Notes |
|---|---|---|---|
| Relay 1 (K1) | `RELAY_PINS[0]` | 5 | through ULN2803, HIGH = ON; strapping pin, 10 k pull-down |
| Relay 2 | `RELAY_PINS[1]` | 18 | |
| Relay 3 | `RELAY_PINS[2]` | 19 | |
| Relay 4 | `RELAY_PINS[3]` | 21 | |
| Relay 5 | `RELAY_PINS[4]` | 22 | |
| Relay 6 | `RELAY_PINS[5]` | 23 | |
| Relay 7 | `RELAY_PINS[6]` | 13 | |
| Relay 8 | `RELAY_PINS[7]` | 26 | same GPIO as Input-8 channel 8; GPIO12 unused (boot strap) |
| RUN LED | `PIN_LED_RUN` | 27 | active HIGH, 2.2 k; health, link and traffic patterns |
| RS-485 DE + /RE | `PIN_RS485_SE` | 4 | 10 k pull-down: receive during boot |
| RS-485 RX (from RO) | `PIN_RS485_RX` | 16 | UART2; swapped with TX by `mbSwapRxTx` |
| RS-485 TX (to DI) | `PIN_RS485_TX` | 17 | |
| Config switch | `PIN_CONFIG` | 39 | input-only; external 4.7 k pull-down, switch to +3.3 V, ON = HIGH; firmware `INPUT` |
| W5500 SCK | `PIN_ETH_SCK` | 25 | LAN revision only (DIP AD7 on 14021011) |
| W5500 MOSI | `PIN_ETH_MOSI` | 33 | LAN revision only (DIP AD6) |
| W5500 CS | `PIN_ETH_CS` | 32 | 10 k pull-up; LAN revision only (DIP AD5) |
| W5500 MISO | `PIN_ETH_MISO` | 35 | input-only pin |
| W5500 INT | `PIN_ETH_INT` | 34 | input-only pin, 10 k pull-up required |
| W5500 reset | `PIN_ETH_RST` | 14 | external 10 k pull-up, active LOW; firmware pulses it, then `ETH.begin` with rst = -1 |

Unused: GPIO2, GPIO12 (boot strap), GPIO36 (input only). GPIO39 is the config switch.

### LEDs and config switch

| Pattern on RUN (GPIO27) | Meaning |
|---|---|
| Double blink every ~2 s | Config portal open |
| ~1 Hz slow blink | Healthy, no MQTT / no Modbus master in the last 5 s |
| Steady ON | Healthy and linked (MQTT up or recent Modbus master) |
| Brief OFF while solid | Traffic (MQTT message or Modbus frame, ~60 ms) |
| ~5 Hz fast blink | Board fault: safe mode, low memory, Modbus address 0, or no server configured |
| ~80 ms fast blink | Identify (10 s), pairing (3 s), console `led` (6 s) |
| PWR, 8 channel LEDs | Hardware only: supply present / coil driven |

Config switch: ON at power-up → portal (Wi-Fi `TiTi-R8-XXXX`, `titi1234`, `http://192.168.1.100/`,
admin `admin`). ON for 3 s while running → pairing request. Toggled 5× within 15 s in the portal →
factory reset that keeps the production identity.

## 3. Interfaces and ports

| Port / bus | Direction | Protocol | Security |
|---|---|---|---|
| MQTT client, 8883 (or 1883 to the TiTi Hub) | out | MQTT 3.1.1, `d/<id>/…` or a generic base topic | TLS with the device CA (`/ca.pem` or the portal) or the public bundle; user = device id, password = device secret |
| HTTPS client to `apiUrl` | out | `GET /ingest/v1/devices/<id>/config`, `/rules`, `/firmware/<release>` | `Authorization: Bearer <secret>`; `http://` is accepted (issue M5) |
| Local API, TCP 8080 | in | HTTP `/local/v1/info|nonce|command|state|time` | HMAC-SHA256 with the hub's 32-byte key, single-use nonces (30 s) |
| mDNS | out | `_titiswitch._tcp`, TXT `id=<device_id>` | none |
| RS-485 | in (slave) | Modbus RTU, 1200–115200 baud, address 1..247 | none (physical access) |
| Portal, TCP 80 + DNS 53 on the soft-AP | in | HTTP REST + WebSocket `/ws` | WPA2 AP password, admin password → token (8 h), lockout 5 / 60 s; only while the switch was ON at power-up |
| USB serial, 115200 | in | production console (`hub-provision`) | physical access; secrets never printed |
| NTP | out | SNTP (`ntp`, `pool.ntp.org`, `time.google.com`) | none |

## 4. Protocols and data flows

Full definitions: [relay8/interfaces.md](relay8/interfaces.md).

**Up:** `telemetry` `{"ts", "values": {"relay_1".."relay_8", "uptime_s"}}`, sent on change (at
least 250 ms apart) and every 30 s. `state` online / offline (retained, LWT, with `firmware` and
`local_addr`). `ack` received → done / failed (`not_fitted`, `interlock`, `expired`, `busy`,
`superseded`, `unknown_tag`, `bad_value`). Also `pairing`, `ota/status` and `local_log`.

**Down:** `cmd` `{"command_id", "tag", "value", "expires_at", "pulse_s"}` or `tag: identify`;
`config` (local key, or the TiTi Hub's time), `rules`, `ota`.

**Relay engine:** every source posts to one queue. The main loop applies interlock pairs (break
before make; both off if both are asked ON), a 100 ms minimum interval per relay, a 30 ms coil
stagger and pulses. State is saved after 3 s, at most every 10 s.

**Modbus map** (start addresses 0 by default; configurable per table, plus a "start at 1"
preset):

| Table | Address | Meaning |
|---|---|---|
| Coil | 0..7 | relay 1..8 (FC1/5/15) |
| Discrete | 7 | config switch (0..6 read 0) |
| Holding | 0 | relay mask |
| | 1 | 1 = all OFF, 2 = identify |
| | 2..9 | pulse relay 1..8, × 0.1 s |
| | 20..27 | relay 1..8 as 0/1 registers |
| Input | 0, 1, 2, 3 | mask, switch (bit 7), address, firmware `0x0110` |
| | 4..5 | uptime s, uint32 high word first |
| | 6, 7, 8, 9 | good frames, CRC errors, boots, safe mode |
| | 10..25 | ON count per relay, uint32 |

**Link lost:** after `linkTimeoutS` (off by default) without MQTT or a valid Modbus frame, one
forced action: hold, all OFF, or a preset mask. Offline rules start after 60 s without the
server. The phone can still switch through the local API.

## 5. Place in the data model

Product template `docs/platform/products/titi-relay8.json`:

| Tag | Kind | Type | Access | Path |
|---|---|---|---|---|
| `relay_1` … `relay_8` | `digital_output` | bool | read_write, `write_class: command`, states OFF/ON | `platform.devices.<device_id>.relay_N` |
| `uptime_s` | `variable` | uint32, s | read (hidden) | `platform.devices.<device_id>.uptime_s` |

Bindings: `native` (MQTT, stale after 120 s, command timeout 30 s) and `modbus_rtu` (9600 8N1,
coils 0..7, `uptime_s` = input 4, polled every 500 ms). Commands: `all_on` and `all_off`.
As a YAML device the same keys give `<site>.<area>.<device_id>.relay_N`. A relay stays `read`
until it may really be switched (CLAUDE.md rule 4). Example in
[relay8/integration.md](relay8/integration.md) §5.

## 6. Server-side components

| File | Role |
|---|---|
| `hub/drivers/native.py`, `backend/mqtt_ingest.py`, `backend/ingest.py` | the native contract over the platform broker |
| `backend/hub_relay.py` | the module behind the TiTi Hub (`h/<hub>/up|down`) |
| `backend/api/local.py` (`/ingest/v1/devices/{id}/config`), `backend/api/home.py` (`/rules`), `backend/api/versions.py` (`/firmware/{release_id}`) | what the module fetches over HTTPS |
| `hub/platform/local_sign.py` | the local-API signature, shared with the apps |
| `hub/provision.py` (`hub-provision`) | writes the identity through the serial console |
| `hub/drivers/modbus_tcp.py`, `hub/drivers/mqtt_json.py` | YAML devices (RS-485 or generic MQTT) |
| `firmware/esp32-hub/rs485.cpp` | the TiTi Hub as Modbus master of 8DO modules |
| `simulators/titi_relay8.py` | reference model + RTU-over-TCP server (`python -m simulators.titi_relay8 --port 1502 --unit 1`) |
| `simulators/native_device.py`, `simulators/factory_board.py` | a native 8DO, the production console |
| `tests/platform/test_titi_relay8_template.py`, `test_titi_relay8_sim.py`, `test_relay8_hardware.py`, `tests/drivers/test_titi_relay8_rtu.py` | template, model, this page vs `config.h`, the real RTU driver |

## 7. Security and the control-safety rule

- Every write from the server goes through `backend/control.py` (hard rule 1). Hub interlocks in
  `config/control.yaml` add to the module's own interlock pairs, which also protect local,
  rule, PLC and portal writes.
- Identity: a device id and secret per unit (maker panel CSV). The secret is the MQTT password and
  the HTTP bearer token. It is never printed by the console and appears in the portal only in the
  backup download.
- TLS needs a valid clock (it waits up to 20 s for NTP). The private CA is shipped as `/ca.pem`.
- Local control works only with the hub's key, single-use nonces and HMAC. The key is rotated by
  the server when the device changes hands.
- Writes the module accepts without the hub: local API (signed), offline rules (sent by the
  server), Modbus from any master on the bus (no authentication: physical access), and the
  portal (admin password, physical switch). Default passwords `admin` / `titi1234` must be
  changed at installation; while either is still the default, other portal changes are refused.
  USB identity commands need a one-time nonce. OTA needs a stored Ed25519 public key and a
  matching digest signature; a missing key refuses the image.
- Weak spots: [relay8/issues.md](relay8/issues.md) H4, M5, M6, M8.

## 8. Limits

| Item | Value |
|---|---|
| Relays | `RELAY_COUNT` = 8 |
| Relay command queue / per loop pass | `RELAY_QUEUE_LEN` = 24 / `RELAY_CMDS_PER_LOOP` = 16 |
| Minimum interval / stagger (defaults) | `DEFAULT_MIN_INTERVAL_MS` = 100 ms / `DEFAULT_STAGGER_MS` = 30 ms |
| State saved after / at most every | `RELAY_STATE_STABLE_MS` = 3000 / `RELAY_STATE_MIN_GAP_MS` = 10000 ms |
| Telemetry period (default) / minimum gap | `DEFAULT_TELEMETRY_S` = 30 s / `MQTT_TELEMETRY_MIN_GAP_MS` = 250 ms |
| MQTT servers / remembered command ids | `MAX_SERVERS` = 4, one live uplink / `MQTT_SEEN_IDS` = 24 |
| MQTT receive buffer | `MQTT_RX_BUFFER` = 12288 bytes |
| Rules: message / count / running at once | `RULES_MAX_JSON_BYTES` = 12288 / `RULES_MAX_COUNT` = 32 / `RULES_MAX_RUNS` = 8 |
| Local API port / nonces / nonce life / log entries | `LOCAL_DEFAULT_PORT` = 8080 / `LOCAL_MAX_NONCES` = 16 / `LOCAL_NONCE_TTL_MS` = 30000 / `LOCAL_LOG_ENTRIES` = 40 |
| Modbus frame / default baud / default address | `MB_FRAME_MAX` = 256 / `DEFAULT_MB_BAUD` = 9600 / `DEFAULT_MB_ADDR` = 1 |
| Watchdog / safe mode after | `HEALTH_WDT_TIMEOUT_MS` = 8000 ms / `HEALTH_CRASH_LIMIT` = 3 abnormal resets |
| Portal sessions / lockout | `PORTAL_MAX_TOKENS` = 4 / `PORTAL_MAX_FAILS` = 5 wrong passwords |
| Pairing hold | `PAIRING_HOLD_MS` = 3000 ms |
| NVS | 20 KB (tight for 12 KB rules, issue M3) |

## 9. Integration status

**Done:** firmware (network, LAN, RS-485, platform contract, local control, offline rules, OTA,
portal, production console), product template, `hub-provision` support, TiTi Hub paths (MQTT and
RS-485), reference model with register map and engine tests, the hub's `modbus_rtu` driver
tested against the model, Persian installation guide.

**Open** (details and fixes in [relay8/issues.md](relay8/issues.md)):

| Item | Where |
|---|---|
| SAT on a real board against this hub, including TLS to the production EMQX | outside the code |
| H1: `HAS_LAN 1` drives SPI on GPIO25/33/32/35/34/26. **Default in `config.h` is `HAS_LAN 1`** for W5500 builds; set `HAS_LAN 0` before flashing PCB **14021011** that still has DIP switches on those pins and no W5500 | firmware |
| H2: source is 1.1.0. A board still running the old 1.0.0 image reports that version until it is flashed | firmware release |
| H3: the LM2596 value in the schematic (3.3 V) is wrong for the DevKit's 5 V input | hardware |
| M1: RS-485 termination / bias on every board, the MAX485 variant unreferenced and off-spec at 3.3 V | hardware |
| M3: 20 KB NVS for up to 12 KB rules. A failed rules write is logged and the previous blob is kept. The partition is not resized. | firmware partitions |
| LAN revision PCB layout | hardware |

## 10. Commissioning and tests

```
# server side, no hardware
.venv\Scripts\python.exe -m pytest -q tests/platform/test_titi_relay8_template.py tests/platform/test_titi_relay8_sim.py tests/platform/test_relay8_hardware.py tests/drivers/test_titi_relay8_rtu.py

# simulated modules on an RTU line (YAML: port socket://127.0.0.1:1502)
.venv\Scripts\python.exe -m simulators.titi_relay8 --port 1502 --unit 1 --unit 2

# firmware release (PowerShell, in firmware/TiTiRelay8; certs\ca.crt = the server's device CA)
powershell -ExecutionPolicy Bypass -File tools\build_release.ps1

# flash and provision one board per CSV row
release\TiTiRelay8-<v>\flash.bat COM5
.venv\Scripts\hub-provision.exe --csv labels.csv --port COM5 --broker mqtt.example.com:8883 --api https://hub.example.com --mode wifi --repeat
```

The SAT checklist is in [relay8/integration.md](relay8/integration.md) §9. The Persian
installation and commissioning guide for plant staff is `docs/fa/platform/device-8do-titi-relay8.md`.
