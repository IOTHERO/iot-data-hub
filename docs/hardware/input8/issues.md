# TiTi Input-8 — findings register

Details and reasoning: `hardware.md` §7 (H…), `firmware.md` §7 (F…). S = source control,
I = integration. Ordered by severity.

| # | Severity | Area | Finding | Recommended fix | Status |
|---|---|---|---|---|---|
| H1 | Critical | hardware | GPIO12 (input 8, MTDI strap) is pulled HIGH by R19 when IN8 is open: 1.8 V flash is selected and the board does not boot. | Production: `espefuse.py --port COMx set_flash_voltage 3.3V` once per board. Next PCB: input 8 on GPIO 36 or 39. | open |
| H2 | Critical (verify) | hardware | LM2596S-3.3 feeds the DevKit VIN and the AMS1117-3.3: both logic rails ≈2.2 V. | LM2596S-5.0, or the DevKit 3V3 pin from `+3.3V`. Measure first. | open |
| S1 | High | source | `3. TiTiInput8` is a TiTiRelay8 clone with the conversion uncommitted; a push there overwrites the relay repository. | Use `firmware/TiTiInput8/`; detach or delete the clone's `origin`. | open |
| H3 | High | hardware | 17 resistors have no value; DIP pull-downs unreadable. | Complete the BOM. | open |
| H4 | High | hardware | Opto LED protection: 30 V bidirectional TVS value on a 1N4007 symbol → no reverse-polarity protection. | Anti-parallel 1N4007 / 1N4148. | open |
| H5 | High | hardware | Inputs share the logic ground (no galvanic isolation). | Document; isolate on a later revision. | open |
| F1 | High | firmware | Activation counters only over Modbus/portal; none over MQTT. | Add `count_1..8` to telemetry and the template. | open |
| F2 | High | firmware | Telemetry carries state only, ≥ 250 ms apart: short events merge or vanish. | Send one event per edge, or latch changes. | open |
| H6 | Medium | hardware | Wetting / sensor supplies not current-limited (blank R, ID5/ID9 direct): a field short blows F1. | 1 kΩ wetting resistors, PTC on sensor supplies. | open |
| H7 | Medium | hardware | MAX485ESA (5 V part) on 3.3 V; MAX485-only build leaves bias and TVS floating. | MAX3485/SP3485; bias to logic rails. | open |
| H8 | Medium | hardware | Fixed 120 Ω termination. | Jumper. | open |
| F3 | Medium | firmware | Inputs polled from `loop` (no ISR): sampling stalls with the loop. | ISR or a 1 ms task. | open |
| F4 | Medium | firmware | `uptime_s` wraps after 49.7 days (32-bit `millis`). | 64-bit `esp_timer`. | open |
| F5 | Medium | firmware | Settings loader accepts only the exact blob size, contrary to its comment. | Read shorter blobs onto defaults. | open |
| F6 | Medium | firmware | 32-bit Modbus registers can tear across an increment. | Snapshot per request. | open |
| F7 | Medium | firmware | OTA without app rollback. | Enable bootloader rollback, mark valid after 60 s. | open |
| I1 | Medium | integration | Without a valid clock telemetry has no `ts`; YAML MQTT devices get `uncertain` samples. | NTP or hub `time` on site. | documented |
| H9 | Low | hardware | VIN middle pin not connected. | Decide PE/shield use. | open |
| H10 | Low | hardware | Inductor value vs part number mismatch (100 µH / 3.9 µH). | Fix the BOM. | open |
| F8 | Low | firmware | README says rules are ignored; they run. | Fix the README. | open |
| F9 | Low | firmware | Relay-era comments and UI strings. | Clean up. | open |
| F10 | Low | firmware | Mock portal `/api/scan` field name differs from the firmware. | Align. | open |
| F11 | Low | firmware | The default image is `HAS_LAN 0` (PCB 14021011 has no LAN). | A LAN board is built with `HAS_LAN 1`. | fixed |
| I2 | Low | docs | `docs/fa/platform/esp32-hub-device-8di.md` ended with a corrupted duplicate line. | Fixed in this integration. | fixed |
