# DEVICE 8DO (TiTi Relay-8): detailed technical documentation

The module's reference page, in the format every hardware module follows, is
[`../relay8.md`](../relay8.md). This folder holds the full analysis behind it:

| Document | Content |
|---|---|
| [hardware.md](hardware.md) | PCB analysis: revisions, power, the ESP32 DevKit pin map, relay channels, RS-485, LAN revision, BOM |
| [firmware.md](firmware.md) | software analysis: toolchain, tasks, run modes, relay engine, storage, health, MQTT, OTA, local API, rules, Modbus, portal, console |
| [interfaces.md](interfaces.md) | every external interface: connectors, MQTT (platform and generic), Modbus map, hub HTTP, local API, console, LEDs and switch, portal API |
| [integration.md](integration.md) | how the module joins the hub: the three paths, template, control path and interlocks, command lifecycle, YAML examples, offline behaviour, tests, SAT |
| [issues.md](issues.md) | limitations, risks and findings with severity, evidence and fixes |
| [netlist-14021011-8DO.txt](netlist-14021011-8DO.txt) | part list and named nets, derived from the PCB's CAM export |

## Where things are

| Path | What |
|---|---|
| `firmware/TiTiRelay8/` | the Arduino sketch: an unchanged copy of upstream, with the folder named after the sketch as Arduino requires |
| `docs/platform/products/titi-relay8.json` | product template (equal to `firmware/TiTiRelay8/platform/product-template.json`; a test checks this) |
| `simulators/titi_relay8.py` | reference model (relay engine, Modbus RTU slave, platform commands) and an RTU-over-TCP server |
| `tests/platform/test_titi_relay8_template.py`, `test_titi_relay8_sim.py`, `test_relay8_hardware.py` | template, model and register map, reference page vs `config.h` |
| `tests/drivers/test_titi_relay8_rtu.py` | the hub's `modbus_rtu` driver against two simulated modules |
| `docs/fa/platform/device-8do-titi-relay8.md` | Persian installation and commissioning guide |

## Upstream

`firmware/TiTiRelay8/` is a copy of `https://github.com/IOTHERO/TiTiRelay8` at commit `fc2fc3b`
(2026-11-15). The working copy is `../2. TiTiRelay8`, next to this repository. To change the
firmware, change it upstream first, then copy the tracked files (`git ls-files`) and update this
commit. Never copy `build/`, `release/` or `certs/`. The PCB design (Proteus 8.16, Gerbers,
IPC-356 netlist) stays in `Mahdiyan/8 DO/`, outside both repositories.
