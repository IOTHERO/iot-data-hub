# TiTi Input-8 — input channel map

One row per channel, from the screw terminal to the hub tag. PCB data from revision 14021011
(`hardware.md`); firmware from `config.h`; hub paths for the YAML examples in this folder
(site `kish`, area `pump_station`, device `di8_01`; platform devices use
`platform.devices.<id>.<key>`).

| Ch | Terminal (pins) | Front end | Opto | Pull-up | Net | GPIO | Strap | FW index | Native tag | Modbus DI (FC2) | Counter IR (FC4) | Hub tag path (YAML) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | IN1 (+V / sig / 0V) | 3-wire NPN/PNP, K1 | U7 (PNP) / U15 (NPN) | R28 / R59 | MCU_DI1 | 5 | yes, harmless | 0 | `input_1` | 0 | 10–11 | `kish.pump_station.di8_01.input_1` |
| 2 | IN2 (+V / sig / 0V) | 3-wire NPN/PNP, K2 | U14 (PNP) / U16 (NPN) | R62 / R66 | MCU_DI2 | 18 | | 1 | `input_2` | 1 | 12–13 | `….input_2` |
| 3 | IN3 (wet / sig) | dry contact / voltage | U9 | R38 | MCU_DI3 | 19 | | 2 | `input_3` | 2 | 14–15 | `….input_3` |
| 4 | IN4 (wet / sig) | dry contact / voltage | U10 | R43 | MCU_DI4 | 21 | | 3 | `input_4` | 3 | 16–17 | `….input_4` |
| 5 | IN5 (wet / sig) | dry contact / voltage | U2 | R4 | MCU_DI5 | 22 | | 4 | `input_5` | 4 | 18–19 | `….input_5` |
| 6 | IN6 (wet / sig) | dry contact / voltage | U3 | R9 | MCU_DI6 | 23 | | 5 | `input_6` | 5 | 20–21 | `….input_6` |
| 7 | IN7 (wet / sig) | dry contact / voltage | U4 | R14 | MCU_DI7 | 13 | | 6 | `input_7` | 6 | 22–23 | `….input_7` |
| 8 | IN8 (wet / sig) | dry contact / voltage | U5 | R19, moved with the net | MCU_DI8 | 36 | input-only, no internal pull | 7 | `input_8` | 7 | 24–25 | `….input_8` |

Common to all channels: electrical level at the MCU = LOW when the field contact is closed or the
sensor is on → firmware `diActiveHigh = 0` (default) → tag value `true`. Debounce 20 ms default.
Field status LEDs: D24/D14 (ch 1 NPN/PNP), D28/D26 (ch 2), D20, D23, D2, D5, D8, D11 (ch 3–8).

Other signals:

| Signal | GPIO | Native tag | Modbus |
|---|---|---|---|
| Config switch (DIP 8) | 26 | — | IR 1 (bit 7) |
| Uptime | — | `uptime_s` | IR 4–5 |
| Firmware version | — | `state.firmware` | IR 3 |
| Good frames / CRC errors | — | — | IR 6 / 7 |
| Boot count / safe mode | — | — | IR 8 / 9 |
| Identify | — | command `identify` | HR 0 ← 2 |

Wiring examples:

- **Door contact on channel 5:** contact between IN5 pin 1 and pin 2 → `input_5 = true` when closed.
- **Inductive NPN sensor on channel 1:** brown → IN1 pin 1, black → pin 2, blue → pin 3, K1 to NPN.
- **24 V signal from another device on channel 3:** only if that device shares the module's 0 V
  (inputs are not isolated): signal → IN3 pin 2.
- **Pulse meter on channel 7:** dry reed contact across IN7; read the count from IR 22–23 (Modbus only,
  see `firmware.md` F1); debounce ≥ 5 ms for reed contacts, frequency ≤ 25 Hz at 20 ms.
