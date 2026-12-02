# Hardware modules

This folder is the technical reference for the **own hardware** of the IOT-DATA-HUB project: the
boards we design, build and flash ourselves. The rest of the system treats such a board as a
**platform device** (`hub/platform/`, `platform.devices.<device_id>.<tag>`). Third-party field
equipment such as PLCs, meters and drives does not belong here: register it with the `add-device`
skill.

Modules are added **one at a time**. Each one gets a reference page here (from
[`_module-template.md`](_module-template.md)) and has to pass the checklist below before it is
"integrated".

## Modules

| # | Module | Role | Firmware | Product template | Reference |
|---|---|---|---|---|---|
| 1 | **TiTi Hub** (central hub, ESP32 + W5500 + GSM + RTC + RS-485) | the building's gateway: MQTT server for modules, scenes, offline control, one device towards the server | `firmware/esp32-hub/` (this repository) | `firmware/esp32-hub/product-template.json` | [hub.md](hub.md) |
| 2 | **DEVICE 8DO** (TiTi Relay-8, ESP32 DevKit + ULN2803 + 8 × 24 V relays + RS-485, W5500 in the LAN revision) | 8 relay outputs, standalone, behind the hub (LAN / Wi-Fi / RS-485) or a Modbus RTU slave for a PLC | `firmware/TiTiRelay8/` (copy of the `TiTiRelay8` repository) | `docs/platform/products/titi-relay8.json` | [relay8.md](relay8.md), detailed analysis in [relay8/](relay8/README.md) |
| 3 | **DEVICE 8DI** (TiTi Input-8, ESP32 DevKit + 8 × PC817 opto inputs (2 NPN/PNP) + isolated RS-485, W5500 in the LAN revision) | 8 read-only digital inputs with debounce and activation counters, standalone, behind the hub (LAN / Wi-Fi / RS-485) or a Modbus RTU slave | `firmware/TiTiInput8/` (this repository; imported from the uncommitted `3. TiTiInput8` working tree) | `docs/platform/products/titi-input8.json` | [input8.md](input8.md), detailed analysis in [input8/](input8/README.md) |

Design files that exist but are not yet covered by a module (Proteus / Altium sources outside
this repository): an analog I/O board, an operator panel, the main box, an STM32F407 Ethernet
board, and modem board variants (SIM800, Quectel MC60, Quectel EC200U). They are listed so that
nobody mistakes them for supported hardware. Nothing in this repository has been checked against
them.

## How a module connects

```
                      platform broker (EMQX, d/<id>/... and h/<hub>/...)
                                      |
             +------------------------+------------------------+
             |                                                 |
     standalone module                                 TiTi Hub (module 1)
     d/<id>/telemetry|state|ack                        h/<hub>/state|up|alarm|scene_log
     d/<id>/cmd|rules|config|ota                       h/<hub>/down
                                                               |
                                    +--------------------------+--------------------+
                                    |                          |                    |
                          LAN / Wi-Fi MQTT (1883)     RS-485 Modbus RTU      phone (local API 8080),
                          8DO, 8DI, other native      8DO coils, 8DI         SMS (GSM modem)
                          modules                     discrete inputs
```

A module behind the hub keeps its own identity, tags, history and commands. Only the path
changes (`backend/hub_relay.py`). Every write that the **server** starts still goes through
`backend/control.py` (hard rule 1). Writes that the hub starts on its own (scenes, SMS, phone
while offline) are covered in [hub.md § 7](hub.md#7-security-and-the-control-safety-rule).

## Checklist: adding the next module

A module is integrated only when all of these are true. Keep the reference page's status section
in step with them.

1. **Firmware location and version.** The firmware lives either in this repository (`firmware/<name>/`)
   or in its own repository, and the reference page names which one. A pin or limit is changed in
   one place only (the firmware's `config.h` or its equivalent).
2. **Contract.** The module speaks the native device contract (`d/<id>/...`, `docs/platform.md`), or
   a contract that is documented on its reference page. A Modbus map, if the module has one, is
   in the reference page as well.
3. **Product template.** A template that `hub.platform.template.ProductTemplate` accepts, with tags
   named after § 4 of `CLAUDE.md` and **read-only by default**. A writable tag needs `access`,
   limits and a `write_class`.
4. **Simulator.** `simulators/` can stand in for the module (hard rule 3). Examples are
   `simulators/native_device.py` (8DO, 8DI) and `simulators/esp_hub.py` (the hub).
5. **Tests.** A template test in `tests/platform/`, and a test that keeps the reference page in
   step with the firmware constants when the firmware is in this repository
   (`tests/platform/test_hub_hardware.py` is the example).
6. **Reference page.** `docs/hardware/<module>.md` with every section of the template, linked in the
   table above.
7. **Persian guides.** Installation, commissioning and SAT steps for plant staff go to
   `docs/fa/platform/` (section 7 of `CLAUDE.md`).
8. **Hardware test.** A SAT on the real board, with the result written in the status section.
   Until then the page says **"not tested on hardware"**.
