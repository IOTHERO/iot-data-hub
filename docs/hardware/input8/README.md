# TiTi Input-8 (DEVICE 8DI): 8-channel digital input module — detailed analysis

Detail pages behind the reference page [`../input8.md`](../input8.md) (hardware module 3).

8-channel digital input module: ESP32 DevKit on a 152 × 87 mm carrier with PC817 opto inputs
(6 dry-contact/voltage channels, 2 NPN/PNP 3-wire sensor channels), isolated RS-485 (ADM2682E),
12–24 V supply. Talks to the hub over MQTT (Wi-Fi/LAN) or as a Modbus RTU slave. Read-only: no
outputs, no writes.

## Layout

```
firmware/TiTiInput8/            the Arduino sketch (folder name = sketch name), web UI, release tools
  docs/flash-fa.md              Persian flashing guide (copied into each release)
  docs/hardware-lan-rev-fa.md   Persian PCB change sheet for the LAN (W5500) revision
docs/hardware/input8.md         reference page (10 sections, checked by tests)
docs/hardware/input8/
  README.md                     this index
  hardware.md                   circuit analysis, reconstructed BOM, pin map, power, RS-485, bench checklist
  firmware.md                   tasks, modes, acquisition and timing, storage, security
  interfaces.md                 MQTT, hub HTTP API, local API, Modbus map, portal API, serial console, LEDs
  channel-map.md                terminal → circuit → GPIO → tag → Modbus address → hub tag path
  integration.md                the five integration paths, data model mapping, commissioning
  issues.md                     every finding with severity and recommended fix
  di8_rtu.example.yaml          hub device YAML, Modbus RTU (validated by tests)
  di8_mqtt.example.yaml         hub device YAML, generic MQTT (validated by tests)
  netlist-14021011-8DI.txt      parts and nets of the PCB
docs/fa/platform/esp32-hub-device-8di.md   Persian overview for plant / platform staff
```

## Provenance

- Firmware: imported on 2026-11-19 from the working tree of `3. TiTiInput8` (the Input-8
  conversion, uncommitted, on top of TiTiRelay8 commit `c980351`; that folder's `origin` is the
  TiTiRelay8 repository). Left out: `certs/` (site-specific device CA, gitignored) and build outputs.
  **`firmware/TiTiInput8/` is the versioned source**, and the same tree is on
  `https://github.com/IOTHERO/TiTiInput8` at commit `a92d32e`. Build there with
  `tools/build_release.ps1`; the folder must keep the sketch name `TiTiInput8`.
- Hardware: `Mahdiyan/8 DI/14021011 8DI.pdsprj` and the CAM set in `Mahdiyan/8 DI/altium/`
  (outside this repository).
- Product template: `firmware/TiTiInput8/platform/product-template.json` =
  `docs/platform/products/titi-input8.json` (a test keeps them identical).

Status (2026-11-19): **not tested on hardware**. The firmware was not compiled in this session.
