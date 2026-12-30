# TiTi Relay-8: integration with the IOT-DATA-HUB

## 1. Where the module sits

```
                              ┌──────────────────────── IOT-DATA-HUB (hub-api) ───────────────────────┐
 app / dashboard / schedules ─►  backend/control.py  (RBAC, enable, ranges, rate, interlocks, audit)    │
 OPC UA / Modbus server writes   │ the only creator of WriteGrant                                      │
                                 ▼                                                                      │
                     ┌───────────┴───────────────┬───────────────────────────────┐                     │
                     ▼                           ▼                               ▼                     │
         native driver + mqtt_ingest      backend/hub_relay.py           modbus_rtu / mqtt drivers      │
         (platform broker, EMQX hooks)    (h/<hub>/up | down)            (YAML devices)                 │
                     │                           │                               │                     │
 └───────────────────┼───────────────────────────┼───────────────────────────────┼─────────────────────┘
                     │ MQTT/TLS 8883             │ MQTT/TLS                      │ RS-485 (USB adapter or
                     │ d/<id>/...                │                               │ serial server), or a
                     ▼                           ▼                               ▼ plant MQTT broker
              TiTi Relay-8  (A)          ESP32 central hub (B)           TiTi Relay-8  (C)
                                          ├ MQTT :1883 on the LAN ◄── TiTi Relay-8 (network mode)
                                          └ RS-485 master (9600) ◄─── TiTi Relay-8 (RS-485 mode)
```

| | (A) Platform device | (B) Behind the central hub | (C) Plant device (YAML) |
|---|---|---|---|
| Who | a customer's module, claimed with its QR | modules of one building with an ESP32 hub (offline-first) | a plant panel, commissioned by staff |
| Module mode | network (Wi-Fi / LAN) | network (server = hub LAN IP, 1883, no TLS) or RS-485 | RS-485 (or network with a generic broker) |
| Hub config | product + device in the maker panel | the hub's registry (server-sent, or `rtu` entries in the hub portal) | `config/devices/<id>.yaml` |
| Tag paths | `platform.devices.<device_id>.relay_N` | the same (the hub is transparent) | `<site>.<area>.<device_id>.relay_N` |
| Template | `docs/platform/products/titi-relay8.json`, binding `native` (or `modbus_rtu`) | `native` | hand-written YAML (§5) |
| Offline | local API + offline rules + link-loss | hub scenes, hub local API, SMS | link-loss only |

## 2. Product template

`docs/platform/products/titi-relay8.json`, the same file as
`firmware/TiTiRelay8/platform/product-template.json`. `tests/platform/test_titi_relay8_template.py`
checks that they are equal.

| Tag key | Kind | Type | Access | Notes |
|---|---|---|---|---|
| `relay_1` … `relay_8` | `digital_output` | bool | read_write, `write_class: command` | states 0 = OFF, 1 = ON; group `outputs`, icon `power`, charted |
| `uptime_s` | `variable` | uint32, unit s | read | hidden in the UI |

Bindings:

- `native`: transports `["mqtt"]`, `stale_after_s` 120 (four telemetry periods), `command_timeout_s` 30;
- `modbus_rtu`: 9600 8N1, timeout 300 ms, 2 retries, polled every 500 ms. Coils 0..7, `uptime_s` =
  input register 4 (2 registers, big-endian words, as the firmware's default).

Commands: `all_off` and `all_on`. Each sets the eight relays through the control-safety layer in
order, so the module receives eight commands and its stagger spreads the inrush.

The tag keys are part of the firmware (telemetry keys, command tags, rule tags). A product defined
in the maker panel for this hardware must use exactly these keys.

## 3. Control path

Every write to the module goes through `backend/control.py`: RBAC (`device.operate` on the owning
organization, or an operator-level share), `HUB_CONTROL_ENABLED`, the device and the tag being
writable, rate and step limits, `config/control.yaml` interlocks, optional two-person
confirmation, and a `requested` audit row. Only then does the driver get a `WriteGrant`.
Schedules, automations, the security siren and OPC UA / Modbus server writes use
`ControlService.request_write` too.

Two independent interlock layers exist, and they complement each other:

| Layer | Where | Scope | When it acts |
|---|---|---|---|
| Hub interlock | `config/control.yaml` (`interlocks: [{tag, op, value, max_age_s, message}]`) | any tag of any device, with a freshness check | before the command leaves the hub. Refused with a message, audited |
| Module interlock | portal → relays → interlock pairs (`Settings::interlock`) | two relays of the same module | always, including local API, offline rules, Modbus from a PLC, and the portal. Break before make |

For a reversing motor or an up/down shutter on one module, set **both**: the module pair
guarantees safety while the hub is not in the loop, and the hub interlock gives the operator a
clear refusal. Example (validated against `hub.models.ControlFile`):

```yaml
# config/control.yaml
tags:
  kish.pump_station.do8_panel_1.relay_2:
    min_interval_s: 5
    interlocks:
      - tag: kish.pump_station.do8_panel_1.relay_1
        op: eq
        value: false
        max_age_s: 5
        message: Motor forward (relay 1) must be off before reverse
```

### Command lifecycle per path

| Step (hub `commands` table) | (A) native over MQTT | (B) behind the hub, RS-485 | (C) `modbus_rtu` driver |
|---|---|---|---|
| sent | published on `d/<id>/cmd` | relayed `h/<hub>/down` | – |
| delivered | ack `received` | ack `received` (from the hub) | FC5 reply |
| executed | ack `done` after the relay **reached** the target | ack `done` after a coil read matches (otherwise `failed` / `not_executed`) | – |
| confirmed | the value in telemetry | the hub reads the coils again at once | read-back equals the value (`readback_timeout_s`) |
| failed | ack `failed` + reason (`interlock`, `not_fitted`, `expired`, `busy`, `superseded`, …) | `unknown_tag`, `bad_value`, `no_reply` | write exception, or read-back mismatch / timeout |

Path (A) reports a refused interlock correctly. On (B) and (C) the module accepts the write on
the wire, and only the read-back shows the refusal. `tests/drivers/test_titi_relay8_rtu.py`
proves it for (C).

### Momentary (pulse) commands

The platform's momentary writes (`WriteGrant.pulse_s`) are honoured on (A) (`pulse_s` in the
command) and on (B) (the central hub turns them into holding 2..9). The hub's `modbus_rtu`
driver ignores `pulse_s`, so on (C), and on a platform device bound through `modbus_rtu`, a
"pulse" leaves the relay **on** (issue M2). Until the driver supports it, use the native
binding for door openers and bells, or a holding-register tag `pulse_N` (address 2..9,
uint16, value × 0.1 s) written as a normal setpoint.

## 4. Path (A): a standalone platform device

1. **Maker panel**: create the product from `titi-relay8.json`, register a batch, export the
   labels CSV with credentials (`identifier, serial_number, claim_code, qr, device_id,
   device_secret`).
2. **Release**: copy the server's `deploy/ca/ca.crt` (never `ca.key`) to
   `firmware/TiTiRelay8/certs/ca.crt` and run `tools/build_release.ps1`. The CA goes into the LittleFS
   image as `/ca.pem`.
3. **Flash** `flash.bat COMx` (erases the chip), then provision:
   ```
   hub-provision --csv labels.csv --port COM5 --broker mqtt.example.com:8883 --api https://hub.example.com --mode wifi --repeat
   ```
   It writes `id`, `secret`, `server`, `api`, `mode`, `save`, `qr` and `serial` through the
   console, and logs every row so no identity is used twice. It does not send `wifi`: the
   customer sets the Wi-Fi in the portal, or the LAN cable is used (with a `HAS_LAN 0` build,
   `mode wifi` without a Wi-Fi network is refused, issue M9).
4. **Broker**: the platform broker (EMQX) must use the hub's hooks (`HUB_BROKER_HOOK_TOKEN`,
   `/ingest/v1/broker/auth` and `/acl`). Otherwise MQTT devices are not authenticated
   (`docs/platform.md` "Transports").
5. **Customer**: config switch ON → portal → Wi-Fi (or cable) → restart with the switch OFF. RUN
   steady ON when linked (~1 Hz if not). The app claims it with the label QR. With `require_pairing`, hold
   the switch ON for 3 s first.
6. **Afterwards**: the hub pushes the local key (`config`) and offline rules (`rules`). Firmware
   releases reach it through `ota`.

## 5. Path (C): plant device in YAML

### Modbus RTU (RS-485)

Portal settings on the module: mode RS-485, address, 9600 8N1 (or what the line uses), all start
addresses 0, "Swap RX/TX" on if the ADM2682E is fitted. Then, in the hub (validated against
`hub.models`):

```yaml
# config/devices/do8_panel_1.yaml
device_id: do8_panel_1
name: DEVICE 8DO - panel 1 lighting
site: kish
area: pump_station
protocol: modbus_rtu
poll_interval_ms: 500
connection:
  port: COM5                 # USB-RS485 adapter; or rfc2217://host:port / socket://host:port
  unit_id: 1
  baudrate: 9600
  parity: N
  stopbits: 1
  timeout_ms: 300
  retries: 2
tags:
  - {name: relay_1, data_type: bool, register_type: coil, address: 0, access: read_write}
  - {name: relay_2, data_type: bool, register_type: coil, address: 1, access: read_write}
  - {name: relay_3, data_type: bool, register_type: coil, address: 2, access: read_write}
  - {name: relay_4, data_type: bool, register_type: coil, address: 3, access: read_write}
  - {name: relay_5, data_type: bool, register_type: coil, address: 4, access: read_write}
  - {name: relay_6, data_type: bool, register_type: coil, address: 5, access: read_write}
  - {name: relay_7, data_type: bool, register_type: coil, address: 6, access: read_write}
  - {name: relay_8, data_type: bool, register_type: coil, address: 7, access: read_write}
  - {name: relay_mask, data_type: uint16, register_type: input, address: 0}
  - {name: firmware_version, data_type: uint16, register_type: input, address: 3}
  - {name: uptime_s, data_type: uint32, unit: s, register_type: input, address: 4}
  - {name: crc_errors, data_type: uint16, register_type: input, address: 7}
  - {name: safe_mode, data_type: uint16, register_type: input, address: 9}
  - {name: config_switch, data_type: bool, register_type: discrete_input, address: 7}
```

Several modules share one `port` with different `unit_id`s and the same line settings (the hub
keeps one connection per line). Rule 4 of CLAUDE.md applies: leave a relay `read` until it may
really be switched from the hub. `uptime_s` going back to a small value means the module
restarted. Combined with `safe_mode` and `crc_errors`, it gives a useful health alarm in
`config/alarms.yaml`. Use the `add-device` skill to generate and check such a file.

Try it without hardware: `python -m simulators.titi_relay8 --port 1502 --unit 1`, and set
`port: socket://127.0.0.1:1502`.

### Generic MQTT

Module: a server with protocol "generic", prefix `plant/kish/do8_hall_lights`. Hub:

```yaml
device_id: do8_hall_lights
name: DEVICE 8DO - hall lighting (generic MQTT)
site: kish
area: admin_building
protocol: mqtt
connection:
  broker_ref: plant_broker
  telemetry_topic: plant/kish/do8_hall_lights/telemetry
  status_topic: plant/kish/do8_hall_lights/status
  command_topic: plant/kish/do8_hall_lights/cmd
  timestamp_path: $.ts             # leave both out if the site has no NTP (no "ts" without a clock)
  timestamp_format: unix_ms
  stale_after_s: 90
tags:
  - {name: relay_1, data_type: bool, json_path: $.values.relay_1, access: read_write}
  # … relay_2..relay_8 the same way
  - {name: uptime_s, data_type: uint32, unit: s, json_path: $.values.uptime_s}
```

The driver writes `{"relay_1": true}` and the module accepts it. There is no ack on this path,
so confirmation comes from the next telemetry (sent at once on a change).

## 6. Path (B): behind the ESP32 central hub

- **Network**: module server 1 = the hub's LAN address, port 1883, no TLS, empty prefix, user /
  password = device id / secret. Server 2 = the platform (8883, TLS), so the module falls back
  if the hub is down. The hub authenticates it from its registry (secret or its SHA-256 from
  the server), forwards `d/<id>/…` as `h/<hub>/up`, gives the clock (`config {"type":"time"}`),
  and routes commands the way the module was last heard. `identify` works.
- **RS-485** (`firmware/esp32-hub/rs485.cpp`): the hub is master at a fixed 9600 8N1 and polls
  one module every 500 ms (FC1, 8 coils from 0), with a 120 ms reply timeout. It switches with
  FC5 and pulses with FC6 on holding 2..9. The module must use address = the registry's `rtu`,
  9600 8N1 and **all start addresses 0** ("tolerate block reads" is not needed). Limits on this path:
  `identify` is refused (`unknown_tag`), `uptime_s` is not reported, and `done` is sent after
  the write reply, not after a read-back (issues H4, L6).

## 7. Offline behaviour

| Situation | Module behaviour |
|---|---|
| Internet down, home LAN up | the app uses the signed local API (port 8080, mDNS). After `offline_after_s` (60 s) the offline rules run. Everything is reported in `local_log` later |
| Server down, hub up (B) | the hub carries on (scenes, phone, SMS). The module talks to the hub as usual |
| No link at all, `linkTimeoutS` set | after N s: hold / all OFF / preset (once, forced) |
| Power cut | each relay comes back per `powerOn` (restore / OFF / ON). The stored state is at most ≈ 10 s old (3 s hold + 10 s gap) |
| 3 crashes in a row | safe mode: outputs OFF until a stable minute |

## 8. Tests in this repository

| Test | What it proves |
|---|---|
| `tests/platform/test_titi_relay8_template.py` | the template validates, its keys and bindings match the firmware, both copies are equal |
| `tests/platform/test_titi_relay8_sim.py` | the register map (all four tables, bases, lenient, word swap, broadcast, CRC, FC8, exceptions), the exact frames of the ESP32 hub's master, interlock, stagger, minimum interval, pulses, platform acks (received / done / failed reasons / dedupe / expiry / superseded), generic MQTT forms |
| `tests/drivers/test_titi_relay8_rtu.py` | the hub's real `modbus_rtu` driver, built from the template binding, polls and switches two modules on one RTU line. A refused interlock write shows as a read-back mismatch |

The model in `simulators/titi_relay8.py` was written from the firmware. When the firmware's
relay engine or Modbus map changes, change the model and its tests in the same commit.

## 9. Site acceptance test (SAT) checklist

1. 24 VDC on VIN (pin 1 +, pin 3 −): PWR on. Serial banner shows the version, MAC and reset
   reason. RUN blinks at 1 Hz once configured.
2. Console `led`: RUN fast-blinks for 6 s.
3. Portal → relays → walk test: each relay closes for 1 s in turn. Check each contact with a
   meter at J1..J8 (NO closes; on J1/J2 also NC opens).
4. Set the interlock pairs and power-on behaviour the panel needs. Test that the partner is
   refused.
5. Network: RUN steady ON. The device is online in the dashboard. Switch each relay from the hub;
   the command ends `confirmed`. Unplug the network and check the link-loss action.
6. RS-485: Modbus Poll reads input register 3 = `0x0110` and coil 0..7. Then the hub's
   `modbus_rtu` device polls online. Check CRC errors (input 7) after an hour. They must stay
   flat.
7. Power cycle with relays on: each relay returns per its `powerOn` setting.
8. Change the admin and AP passwords from `admin` / `titi1234`, download a backup, store it
   safely (it holds secrets), and turn the config switch OFF.
