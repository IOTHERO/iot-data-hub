# TiTi Hub: central hub (module 1)

The first hardware module of IOT-DATA-HUB and the system's main gateway inside a building.

| | |
|---|---|
| Firmware | `firmware/esp32-hub/` (Arduino / PlatformIO, version in `config.h` `FW_VERSION`) |
| Server side | `backend/hub_relay.py`, `backend/ingest.py`, `backend/mqtt_ingest.py` |
| Contract (source of truth) | `docs/fa/platform/esp32-hub-for-opc-server.md` (Persian) |
| Reference model | `simulators/esp_hub.py` |
| Product template | `firmware/esp32-hub/product-template.json` |
| Status | build 2026-12-15 after Phase 5.1: RAM 17.6% (57648 / 327680), flash 86.2% (1524905 / 1769472). Host tests pass. **Not tested on hardware.** A failed image rolling back was not executed. |

`tests/platform/test_hub_hardware.py` checks this page against `config.h`. When a pin, port or limit
changes in the firmware, change it here in the same commit.

## 1. Role

The hub manages one building's network of our own modules (DEVICE 8DO, DEVICE 8DI, any other
native device):

- It is the modules' **MQTT server** on the LAN or Wi-Fi, and their **Modbus RTU master** on RS-485.
- It holds the module registry, the latest values, the alarms, and the **scenes**. Scenes run on the
  hub from its battery-backed clock.
- Towards the server it is **one platform device**: it signs in once as `h/<hub_id>/...` and carries
  its modules' messages in an envelope.
- When the internet or the server is lost, **nothing stops**. Modules keep talking to the hub,
  scenes keep running, the phone app controls everything through the hub's signed local API, and
  signed SMS commands still work.

A building may have several hubs, each with its own modules. Modules can also be used without a
hub (standalone, `d/<id>/...`). A module may switch between the two paths at any time, and the
server sends its commands along the path it was last heard on.

```
          +-----------------------------------------------------------------+
          |                        TiTi Hub (ESP32-WROOM-32)                |
          |                                                                 |
 LAN  ----+-- W5500 (SPI) --+                                               |
 Wi-Fi ---+-- ESP32 radio --+-- net.cpp -- broker.cpp --- MQTT server :1883 |<-- modules (LAN/Wi-Fi)
          |                 |               |  \_______ link to server -----|--> platform broker
          |                 |               |                               |    h/<hub>/... (1883/8883)
          |                 +-- local.cpp (signed API :8080) ---------------|<-- phone app, offline
          |                 +-- portal.cpp (web portal :80, OTA) ----------|<-- installer
          |                 +-- mDNS _titihub._tcp, _http._tcp              |
          |  rs485.cpp -- UART1 -- MAX485/ADM2682E -------------------------|<-> RS-485 bus (Modbus RTU)
          |  gsm.cpp   -- UART2 -- SIM800L ---------------------------------|<-> SMS (commands, alarms)
          |  clock.cpp -- I2C   -- DS3231 + CR2032                          |
          |  scenes.cpp (time/interval/value/event/manual, Jalali calendar) |
          |  settings.cpp (NVS: settings, registry, scenes)                 |
          |  LEDs RUN / CONNECT / ALARM, config switch                      |
          +-----------------------------------------------------------------+
```

## 2. Hardware

**MCU:** ESP32-WROOM-32, 4 MB flash, arduino-esp32 core 3.x (needed for the W5500).

### Pins

| Function | config.h | GPIO | Notes |
|---|---|---|---|
| W5500 chip select | `PIN_ETH_CS` | 5 | VSPI (SPI3_HOST) |
| W5500 SCK | `PIN_ETH_SCK` | 18 | |
| W5500 MISO | `PIN_ETH_MISO` | 19 | |
| W5500 MOSI | `PIN_ETH_MOSI` | 23 | |
| W5500 interrupt | `PIN_ETH_INT` | 4 | |
| W5500 reset | `PIN_ETH_RST` | 13 | firmware resets the chip after a hang |
| GSM RX (from modem TXD) | `PIN_GSM_RX` | 16 | UART2 |
| GSM TX (to modem RXD) | `PIN_GSM_TX` | 17 | through a 1 k / 2 k divider (modem logic is 2.8 V) |
| GSM power key | `PIN_GSM_PWRKEY` | -1 | not wired on SIM800L; set it for SIM800C / SIM7600 boards |
| GSM reset | `PIN_GSM_RST` | 26 | active-LOW pulse when the modem stops answering |
| I2C SDA (DS3231) | `PIN_I2C_SDA` | 21 | free GPIO, chosen for the hub clock |
| I2C SCL (DS3231) | `PIN_I2C_SCL` | 22 | free GPIO, chosen for the hub clock |
| DS3231 SQW | `PIN_RTC_SQW` | 34 | free input-only GPIO, 1 Hz from the clock |
| LED RUN | `PIN_LED_RUN` | 27 | active HIGH through 1 k |
| LED CONNECT | `PIN_LED_CONNECT` | 14 | active HIGH through 1 k |
| LED ALARM | `PIN_LED_ALARM` | 33 | active HIGH through 1 k |
| Config switch | `PIN_CONFIG_SW` | 32 | to GND, internal pull-up |
| RS-485 TX (to DI) | `PIN_RS485_TX` | 15 | UART1; -1 = no bus |
| RS-485 RX (from RO) | `PIN_RS485_RX` | 35 | input-only pin |
| RS-485 DE+RE | `PIN_RS485_DE` | 2 | HIGH = send; LOW at boot = receive |

The DS3231 uses three free GPIOs that the W5500, the modem, RS-485 and the LEDs do not use:
SDA 21, SCL 22 and SQW 34. This layout belongs to the hub. The 8-output board does not use it.

Reserved: GPIO 36 and 39 (inputs only), GPIO 0 (boot), and GPIO 12 (MTDI strapping pin, keep it
LOW at boot and never use it as an output).

### Power

- **SIM800L:** 3.4 to 4.4 V with bursts up to 2 A. Feed it from a Li-ion cell or a 4 V buck with
  1000 µF next to the module, never from the ESP32's 3.3 V pin. The firmware reads `AT+CBC` and raises
  `gsm_power` below `GSM_MIN_VBAT_MV` (3500 mV).
- **DS3231:** a CR2032 keeps the time through a power cut.
- A battery or supercap UPS for the whole hub is advised, because the hub is the part that has to
  survive a power cut.

### Flash layout (`partitions.csv`)

| Partition | Offset | Size | Content |
|---|---|---|---|
| nvs | 0x9000 | 64 KB | settings, module registry, scenes (survive firmware and web UI updates) |
| otadata | 0x19000 | 8 KB | OTA slot selection |
| app0 / app1 | 0x20000 / 0x1D0000 | 1.7 MB each | firmware, two OTA slots |
| spiffs (LittleFS) | 0x380000 | 512 KB | web UI only (`data/`) |

### LEDs and config switch

| LED | Meaning |
|---|---|
| RUN | steady = config mode; 1 Hz = healthy; 5 Hz = fault (low memory, or no network link for 60 s) |
| CONNECT | steady = server connected; 1 Hz = server configured but unreachable; short blink every 2 s = local network only; off = no link |
| ALARM | fast blink = new alarm; steady = acknowledged but still active; off = none |

| Switch gesture | Effect |
|---|---|
| ON at power-up (or a blank hub) | config mode: access point `TiTi-HUB-XXXX` and the portal at `http://192.168.1.100/` |
| ON for 3 s while running | module enrollment open for 2 minutes |
| toggled 5 times in 15 s | admin and Wi-Fi passwords back to their defaults |

## 3. Interfaces and ports

| Interface | Port / bus | Direction | Protocol | Security |
|---|---|---|---|---|
| Module server | TCP 1883 (`BROKER_PORT_DEFAULT`, setting `brokerPort`) | modules → hub | MQTT 3.1.1 (PicoMQTT), platform topics `d/<id>/...` | username = device id, password = device secret (or its SHA-256 from the server); plain TCP on the building LAN |
| Server link | TCP 1883 or 8883 (setting `cloudPort`) | hub → platform broker | MQTT, `<prefix>h/<hub_id>/...`, LWT on `state` | `hub_id` / `hub_secret`; TLS optional (certificate always checked, private CA optional); broker ACL `h/<hub_id>/#` |
| Web portal | TCP 80 (`PORTAL_PORT`) | installer → hub | HTTP, `/api/*` (settings, modules, scenes, alarms, time, log, backup/restore, restart, factory reset, OTA upload) | admin password, session token in `X-Auth` (2 h), login locked 1 min after wrong passwords |
| Local API | TCP 8080 (`LOCAL_PORT_DEFAULT`, setting `localPort`) | phone → hub | HTTP `/local/v1/info,nonce,state,command` | HMAC-SHA256 with `local.key`, single-use nonce (30 s, 16 open at most) |
| Discovery | mDNS | LAN | `_titihub._tcp` (TXT `id`, `fw`) and `_http._tcp` | none (discovery only) |
| Time | UDP 123 | hub → NTP | SNTP (`pool.ntp.org` by default) | none |
| RS-485 | UART1, 9600 8N1 (`RS485_BAUD`) | hub ↔ modules | Modbus RTU master | none (wired bus) |
| GSM | UART2, 9600 (`GSM_BAUD`) | SMS in / out | AT commands. Default SIM800L (`CSTT`). Portal can select MC60 or EC200U; those pin maps are not confirmed | signed commands, allowed numbers, rising counter, rate limit |
| Access point | Wi-Fi, config mode only | installer → hub | `TiTi-HUB-XXXX`, 192.168.1.100 | WPA2 with `apPass` (default `titi1234`) |

Network selection (`netMode`): 0 = LAN first with Wi-Fi as backup (default), 1 = Wi-Fi first,
2 = LAN only, 3 = Wi-Fi only. Two Wi-Fi networks can be stored.

## 4. Protocols and data flows

### 4.1 Hub ↔ server (`h/<hub_id>/...`)

| Topic | Direction | Payload |
|---|---|---|
| `h/<hub>/state` | up, retained, LWT | `{"state":"online","firmware","local_addr","modules","online","time_ok"}` or `{"state":"offline"}` |
| `h/<hub>/up` | up | `{"d":"<module id>","k":"telemetry|state|ack|pairing|local_log|ota_status","p":{...}}` |
| `h/<hub>/alarm` | up, QoS 1 | `{"code","text","at","active"}` |
| `h/<hub>/scene_log` | up | `{"entries":[{"at","scene","by"}]}` |
| `h/<hub>/ack` | up, QoS 1 | reserved for hub-level commands |
| `h/<hub>/down` | down | `cmd`, `rules`, `config`, `ota` for a module (`{"type","d","p"}`, passed on unchanged as `d/<module>/<type>`); `registry`; `scenes`; `scene_run`; `hubconfig`; `time`; `ack` |

Reconnect after a cut: a random delay of 0 to 10 s, doubling up to 5 min (±20 %). After it
reconnects, the hub sends its state and the state and latest values of every module again.

### 4.2 Flows

1. **Telemetry.** A module publishes `d/<id>/telemetry` to the hub. The hub keeps the latest values
   (scenes and the portal use them) and sends them up as `h/<hub>/up` `k=telemetry`. On the server,
   `HubRelay._up` checks that hub and module have the **same owner**, then hands the payload to
   the module's own driver (`Ingest.telemetry`). From that point the path is the same as for a
   standalone module: latest cache, history, alarms.
2. **Command from the server.** The dashboard or app calls `POST /api/control/write` →
   `ControlService` (RBAC, limits, audit, `WriteGrant`) → `NativeDriver` → `Ingest.send`. If
   `HubRelay.route()` names an online hub the module was last seen behind, the command goes to
   `h/<hub>/down` `type=cmd` (`transport = hub` in the command record). Otherwise it goes directly.
   The module's acks come back through `h/<hub>/up` `k=ack`. A command expires after
   `CMD_EXPIRE_S` (30 s) on the hub.
3. **Hub comes online.** The server sends `time`, then `registry` (the owner's other devices with
   the **SHA-256** of their secret: the hub never receives a secret), then `hubconfig` (phone key
   and time zone). RS-485 entries set in the portal are kept.
4. **Hub goes offline** (LWT). Every module last seen behind it is marked offline, unless it has
   come back on its own.
5. **RS-485 module.** The hub polls one bus module every `RTU_POLL_MS` (500 ms) in turn and reports
   its values on change, or at least every 30 s, through the same path as an MQTT module. DEVICE 8DO:
   coils 0..7 = `relay_1..8` (FC1 read, FC5 write); holding 2..9 = a pulse in 0.1 s (FC6). DEVICE 8DI:
   discrete inputs 0..7 = `input_1..8` (FC2). Input registers 4–5 are `uptime_s` and 10–25 are
   `count_1..8`. A command other than `identify` is refused with `unsupported`.
   **The default is 9600 8N1 and Modbus start address 0** (`RS485_BAUD`, portal `bus.baud`,
   `bus.parity`, `bus.stop`, `bus.base`). Commission each module to the same settings.
   `identify` writes holding 1 = 2 on an output module and holding 0 = 2 on an input module.
   A relay write is reported `done` only after a coil read shows the requested state (ON for a
   pulse). If the coil does not move within 400 ms the hub reports `failed` / `not_executed`.
6. **Offline (no internet or server).** Scenes run from the DS3231 clock. The phone finds the hub
   by mDNS and controls it with the signed local API. `/local/v1/state` also gives the module
   addresses (the hub is the home's address book). SMS commands and alarm SMS keep working.
   Scene runs are logged and sent as `scene_log` once the hub is back online.

### 4.3 Scenes

Each scene has `{"id","name","enabled","cooldown_s","trigger","conditions","actions","calendar"}`.
Triggers are `time`, `interval`, `value`, `event` (`cloud_lost`, `cloud_back`, `module_offline`,
`module_online`) and `manual`. Actions are `write`, `delay`, `scene`, `sms` and `alarm`. The
optional Jalali calendar uses the same algorithm as `hub/jalali.py`. Lunar holidays come in
`hubconfig.holidays`. Scenes run **on the hub only**: the server stores and sends them
(`PUT /api/platform/my/devices/<hub>/hub/scenes`) and can ask for a manual run, but never runs
them itself, so a scene never runs twice.

### 4.4 SMS

The command format is `HUB <counter> <item> [<item>...] <sig>`. An item is `alias.tag=value`,
`s.<scene>` or `ack`. The signature is the first 8 bytes of HMAC-SHA256 with `sms.key` over
`"<hub_id> <counter> <items>"`, in hex. The sender must be an allowed number with "commands" on,
the counter must grow, and at most 5 commands are accepted in 10 minutes. Alarm SMS go to contacts
with "alarms" on, at most 6 per hour, in English (160 characters) or Persian (UCS2, 70 characters;
setting `smsLang`).

## 5. Place in the data model

- The hub is a **platform device** whose product kind is "edge hub". Its tags (product template,
  read-only) are `modules_online`, `modules_total` and `alarms_active`, with paths
  `platform.devices.<hub device_id>.<tag>`. `HubRelay._hub_values` derives them from the `state`
  and `alarm` messages.
- A module behind the hub keeps its own `platform.devices.<module device_id>.<tag>` paths. The hub
  never becomes part of a module's tag name, so moving a module between a hub and standalone
  changes nothing in its history.
- The hub's own alarms and scene log are kept **in memory** on the server (`HubRelay.status`) and
  shown by `GET /api/platform/my/devices/<id>/hub`. They are not yet rows in the alarm engine or in
  history (see § 9).
- Design note: the platform's older "edge hub with children" model (`parent_device_id`,
  `POST /my/devices/<hub>/children`) is for protocol gateways that speak for devices without their
  own identity. The TiTi Hub uses the **relay** model instead, because its modules have their own
  credentials. The registry the server sends leaves out devices that have a parent.

## 6. Server-side components

| File | Role |
|---|---|
| `backend/hub_relay.py` | `h/<hub>/...` messages, same-owner check (cached 60 s), routing, welcome (`time`, `registry`, `hubconfig`), scenes, summary |
| `backend/mqtt_ingest.py` | subscribes `h/+/...` and hands messages to the relay; broker ACL lets a device use `h/<own id>/` |
| `backend/ingest.py` | `send()` picks the path: TCP, hub, MQTT, HTTP queue; `seen_via` per module |
| `backend/local.py` | phone keys (`local.key` for the hub, `via_hub` per module), readiness |
| `hub/storage/claims.py` `hub_registry` | the owner's devices and the SHA-256 of their secrets for the registry |
| `backend/api/platform.py` | `GET .../devices/<id>/hub`, hub scenes `PUT`, manual run `POST` |
| `hub/platform/local_sign.py` | signature scheme shared by the modules, the hub and the apps |
| `simulators/esp_hub.py` | reference model of the hub (same contract, simulated modules) |
| `tests/api/test_hub_relay.py` | end to end: real broker, hub model, native module, control path |
| `tests/platform/test_esp_hub_sim.py` | scenes, Jalali calendar, signed SMS, local API |
| `tests/platform/test_hub_hardware.py` | this page against `config.h`, and the product template |
| `app/`, `mobile/` | hub card on the device page; offline path hub → module → server |

## 7. Security and the control-safety rule

- **Server-originated writes** follow hard rule 1: `ControlService` → `WriteGrant` → driver → hub.
  The hub only carries the command.
- **Hub-originated writes** (scenes, SMS, phone over the local API while offline) are carried out
  by the hub itself and never reach `backend/control.py`. This is intentional: it is the reason the
  hub exists. These writes are protected by the owner's own scene definitions, signed requests
  (HMAC keys from the server, single-use nonces, SMS counters and rate limits), and the allowed
  numbers. Treat the hub as a **controller** at SAT: every scene that writes is a control function
  and must be reviewed like one.
- The hub may relay a module only when both belong to the **same owner organization**. A hub cannot
  speak for someone else's module.
- Defaults to change at commissioning: admin password `admin` (the alarm `default_pass` stays on
  until it is changed) and AP password `titi1234`. Five toggles of the config switch restore them,
  so the switch has to be inside the locked enclosure.
- The module server on port 1883 is **plain MQTT**. Keep it on the building LAN, and never forward
  it to the internet.

## 8. Limits

| Item | Value (`config.h`) |
|---|---|
| Modules in the registry | `MAX_MODULES` 32 (the server sends at most this many) |
| Tags kept per module | `MAX_VALUES` 16 |
| Contacts | `MAX_CONTACTS` 10 |
| Scenes | `MAX_SCENES` 24, 16 actions each, `SCENES_MAX_BYTES` 8192 in total |
| Active alarms | `MAX_ALARMS` 12 |
| Extra holidays | `MAX_HOLIDAYS` 60 |
| Module offline after | `MODULE_OFFLINE_S_DEFAULT` 90 s of silence |
| Server-lost alarm after | `CLOUD_LOST_ALARM_S` 300 s |
| Command expiry | `CMD_EXPIRE_S` 30 s |
| SMS commands | `SMS_PER_10MIN` 5 per 10 min |
| Alarm SMS | `SMS_ALARM_PER_HOUR` 6 per hour |
| RS-485 poll / reply timeout | `RTU_POLL_MS` 500 ms / `RTU_TIMEOUT_MS` 120 ms |

## 9. Integration status

**Done:** firmware (all parts above), server relay and routing, broker ACL, same-owner rule,
registry by secret hash, phone key through `hubconfig`, scenes stored and sent by the server,
manual scene run, hub card in the apps, offline path in the apps (mDNS, address book), RS-485 for
8DO and 8DI, and the product template.

**Open:**

| Item | Where |
|---|---|
| Test on real hardware (SAT), including TLS against the production EMQX | outside the code |
| Store-and-forward is an 8 KB two-slot NVS journal (about one sample from each of 32 modules, not a chatter history). Lower priority is dropped first. An alarm is not deleted to store another alarm. Critical records wait for `spool_ack` even while the link looks up. Not proven on a board. | firmware, not hardware-tested |
| Hub alarms and scene log are in memory on the server (lost on restart, not in the alarm engine or history) | `backend/hub_relay.py` |
| Hub firmware from the server is `hub_firmware` (HTTPS, CA, SHA-256, and an Ed25519 digest signature). No stored `fwPub` refuses the image (`no_key`). Portal upload of an application image is refused; a `?fs=1` filesystem image is still accepted. USB esptool can still overwrite flash because secure boot is not burned. Two OTA slots are in `partitions.csv`. The prebuilt ESP32 bootloader sdkconfig has `CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE`. The app confirms itself after 60 s. A failed image rolling back was not executed. | firmware, not hardware-tested |
| Scene editor in the apps | `app/`, `mobile/` |
| RS-485 firmware still holds 32 modules (`MAX_MODULES`). The server sends `module_total`, `module_limit`, and `module_omitted` with the registry; omitted ids are listed in the API (`GET /api/platform/my/devices/{hub}/hub`) | `backend/hub_relay.py` |
| Hub's own I/O, HTTP/TCP module transports, hub-to-hub links, incoming Persian SMS | firmware |
| Modem AT paths exist for SIM800L (default), MC60 and EC200U. The PCB pin map and supply for MC60 and EC200U are still unchecked. An invalid modem name falls back to SIM800L and sets `gsm_fault`. | hardware |

## 10. Commissioning and tests

```
# server side, no hardware
.venv\Scripts\python.exe -m pytest -q tests/api/test_hub_relay.py tests/platform/test_esp_hub_sim.py tests/platform/test_hub_hardware.py

# the hub model against a running server
python -m simulators.esp_hub --mqtt <host>:<port> --hub <hub_id> --secret <hub_secret> --module <device_id>:<secret>:m1

# firmware (PowerShell, in firmware/esp32-hub)
platformio run
platformio run -t buildfs
```

On site, check: hub and modules online in the dashboard; a command from the server reaches the
module and its ack comes back; with the server link cut, a scene still runs and the phone still
switches a relay; after the link is back, `scene_log` arrives. Persian step-by-step guides are in
`docs/fa/platform/` (`esp32-hub-for-opc-server.md`, `esp32-hub-device-8do-scenarios.md`,
`esp32-hub-device-8di.md`, `offline-phases.md`).
