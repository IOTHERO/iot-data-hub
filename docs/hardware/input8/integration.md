# TiTi Input-8 — integration with the IoT Data Hub

The module has four ways into the hub. All of them are read-only: the module accepts no writes, so
the control-safety layer (`backend/control.py`) is never involved, and no tag may be `read_write`.

| # | Path | Hub component | Device identity | Tags | Counters | Typical use |
|---|---|---|---|---|---|---|
| A | Wi-Fi/LAN → MQTT **platform** contract (`d/<id>/…`) | `backend/mqtt_ingest.py`, product template | platform device `d…` | `input_1..8`, `uptime_s` | no | TiTiSwitch product, standalone |
| B | Wi-Fi/LAN → **ESP32 central hub** (`firmware/esp32-hub`, port 1883) → server | `broker.cpp` relays as `h/<hub>/…` | same platform device | same | no | building with a TiTi Hub |
| C | RS-485 → **ESP32 central hub** as Modbus master (registry `"kind": "input"`) | `firmware/esp32-hub/rs485.cpp` (FC2 every poll) | same platform device | `input_1..8` | no | modules on a bus behind the TiTi Hub |
| D | RS-485 → hub PC/server **`modbus_rtu`** driver | `hub/drivers` + `config/devices/*.yaml` | YAML device | inputs, counters, diagnostics | **yes** | industrial plant, PLC-style |
| E | Wi-Fi/LAN → plant broker in **generic MQTT** mode | `mqtt` driver + YAML | YAML device | `input_1..8`, `uptime_s` | no | plant without the platform |

Pick D when pulse counts or bus diagnostics matter; A/B for the TiTiSwitch product; E for a plant
broker without the platform.

## A / B / C — platform product

- Product template: `docs/platform/products/titi-input8.json` (identical to
  `firmware/TiTiInput8/platform/product-template.json`; `tests/platform/test_input8_hardware.py`
  keeps them in step). Tags: 8 × `digital_input` `bool` `read`, `states {0: OFF, 1: ON}`,
  hidden `uptime_s` (`uint32`, s). Commands: none (the platform must not offer writes).
- Bindings: `native` (MQTT, `stale_after_s 120`, `command_timeout_s 30`) and `modbus_rtu`
  (discrete inputs 0–7, `uptime_s` at input register 4 as uint32, 9600 8N1, 500 ms poll).
- Tag paths: `platform.devices.<device_id>.input_N` (ADR-003, survives owner/room changes).
- Production: register the batch in the maker panel, export the CSV, write each board with
  `hub-provision` over USB (`id`, `secret`, `server`, `api`, `qr`, `serial`, `save`). Then burn
  the flash-voltage eFuse (hardware H1).
- Commands from apps, schedules or scenarios get `ack failed / unsupported`; `identify` blinks the
  LEDs. The ESP32 central hub answers the same for RS-485 modules (`rs485.cpp`) and writes nothing
  on the bus.
- Offline: inputs that change while the server is unreachable are reported later in `local_log`
  (`by: input`), with the device time.
- Simulator: `simulators.native_device.input8(device_id, secret)` (template test exercises it).

## D — YAML device over Modbus RTU

Example: `di8_rtu.example.yaml` (validated by the tests). Board settings must match
the YAML: RS-485 mode, address = `unit_id`, baud/parity/stop, `mb.base` all 0, word order high
first. Several modules can share one line (`port`) with different addresses; one poll every 500 ms
reads 8 bits (FC2) plus the registers the hub groups (`max_registers_per_read`).

Counter handling: `count_N` restarts at 0 after a module reset. For a running total, use a
calculated tag that adds the positive differences, and treat a drop together with a smaller
`uptime_s` as a reset (`docs/calculated-tags.md`).

Alarm ideas (`config/alarms.yaml`): `input_N` true (or false) with a delay for door/fault
contacts; `safe_mode` true; `crc_errors` rising; device offline.

## E — YAML device over generic MQTT

Example: `di8_mqtt.example.yaml`. `ts` is epoch milliseconds (`unix_ms`); it is
absent until the board has a clock, and the hub then stamps the sample on receipt with quality
`uncertain` (and logs a warning per message). Give the board NTP access, or let the central hub
send `time`. Status `online`/`offline` is retained and is the last will.

## Data model mapping

| Module value | Hub type | Quality | Timestamp |
|---|---|---|---|
| input state | `bool` | good; bad when stale/offline | device `ts` (A, B, E) or poll time (C, D) |
| activations | `uint32` (D only) | good | poll time |
| uptime | `uint32` s | good | as above |

History: store every change of `input_N` (deadband 0 on bool) and a heartbeat (e.g. 15 min). Do
not chart counters raw; chart the rate.

## Commissioning (SAT) for one module

1. Hardware checks of `hardware.md` §8 done (boot with all inputs open, rails OK).
2. Path A/B: device appears online; toggle each input and see the change in the dashboard within
   1 s; send `identify`; pull the network for 2 min, toggle an input, reconnect: a `local_log`
   entry arrives.
3. Path D: `python -m hub.commission` Modbus probe on the port/address; read DI 0–7 and IR 0–25;
   toggle each input; count 100 pulses on one channel.
4. Record polarity, debounce and RS-485 swap setting on the module's label.

## Known limits that affect integration

See `firmware.md` §7 and `hardware.md` §7. In short: no pulse counts over MQTT (F1), short events
can be merged (F2), uptime wraps at 49.7 days (F4), GPIO12 boot hazard (H1), logic-rail
voltage to verify (H2), inputs not isolated (H5).
