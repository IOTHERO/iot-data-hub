# TiTi Relay-8 (DEVICE 8DO): hardware analysis

Sources, in order of authority:

1. The PCB netlist of revision **14021011** (Proteus 8.16 CAM export, 2024-01-28), turned into
   text in `netlist-14021011-8DO.txt`.
2. The part values in the Proteus schematic (`ROOT.DSN` inside `14021011 8DO.pdsprj`). The file
   is binary: a value list could be read out of it, but not which reference each value belongs
   to. Assignments marked *(inferred)* below follow from the topology and must be checked
   against the BOM of a built board.
3. The firmware: `firmware/TiTiRelay8/config.h` (pins, "from the schematic"), `firmware/TiTiRelay8/README.md`,
   and the LAN revision change sheet `firmware/TiTiRelay8/docs/hardware-lan-rev-fa.md`.

No datasheet, BOM spreadsheet or test report of the board exists in the project folders.

## 1. Revisions

| Revision | What | Firmware build |
|---|---|---|
| **14021011** (Jan 2024), the PCB that exists | 8-way DIP switch U6 (AD1..AD7 = Modbus address, AD8 = config mode), no Ethernet | `HAS_LAN 0` (see issue H1) |
| LAN revision (change sheet, not laid out yet) | U6 and its 4.7 k pull-downs removed. A W5500 module uses the freed GPIOs. Config switch moves to GPIO39; W5500 RST uses GPIO26 | `HAS_LAN 1` (the default in `config.h`) |

## 2. Block diagram

```
 24 VDC ─► VIN ─► D9 1N5408 ─► F1 ─┬─ D6 36 V Zener, C6/C8 1000 µF/50 V, C2
   (3-pin, pin 2 n.c.)            └─► EMI2 (EMI-1A filter) ─► +VREL (≈ 23.3 V)
                                                      │
          ┌───────────────────────────────────────────┼───────────────────────────────┐
          ▼                                           ▼                               ▼
  U11 LM2596 buck ─► VCC/VDD ─► U1 ESP32 DevKit VIN   8 relay coils (24 V)      PWR LED (R53)
  (L7, D3 1N5822,      │        (its own 3.3 V LDO)   ▲ low side
   C10/C11)            ▼                              │
                  U13 AMS1117-3.3 ─► +3.3V ─► U8/U12 RS-485, U6 DIP commons
                                                      │
  U1 GPIO 5,18,19,21,22,23,13,12 ─► R15..R22 ─► Q1 ULN2803 ─► RL1, RL2 (G2R SPDT)
                                   (10 k pull-downs)         R134, R4..R12 (G6D SPST-NO)
  U1 GPIO17/16/4 ─► U8 MAX485 *or* U12 ADM2682E (isolated) ─► PORT (A, B) + R52 120 Ω,
                                                               R50/R51 bias, D12 SM712
  U1 GPIO36,39,34,35,32,33,25,26 ◄─ U6 DIP AD1..AD8 (to +3.3 V, 4.7 k pull-downs)
  U1 GPIO27 ─► RUN LED (R55)     U1 GPIO14 ─► DATA LED (R54)
```

Board outline 152.1 × 87.3 mm, four Ø ≈ 3.9 mm mounting holes at (±72, ±39.9) mm. Two layers
(top and bottom copper), SMD on top.

## 3. Power supply

| Ref | Part (schematic value) | Function |
|---|---|---|
| VIN | 3-pole Phoenix terminal | pin 1 = +24 V, pin 3 = 0 V, **pin 2 not connected** |
| D9 | 1N5408 (3 A, DO-27) | series reverse-polarity diode (drops ≈ 0.7–1 V) |
| F1 | fuse; value not in the netlist (the library carries a `1A` value) *(inferred)* | input protection after D9 |
| D6 | 1N4753A, 36 V 1 W Zener (SMA) *(inferred)* | over-voltage clamp across the input. A Zener, not a TVS: it relies on F1 for a sustained over-voltage |
| C6, C8 | 1000 µF / 50 V electrolytic *(inferred)* | input bulk |
| EMI2 | EMI-1A (4-pin, 1 A) | common-mode / EMI filter: pins 1/3 in, 2/4 out |
| +VREL | net | the relay coil rail **and** the buck input: the input voltage minus the D9 drop |
| U11 | LM2596S (TO-263-5), schematic value **LM2596S-3.3** | buck converter, output net `VCC/VDD` |
| L7, D3, C3, C9, C10, C11 | 100 µH; 1N5822 Schottky; 100 nF; bulk; 1000 µF / 25 V *(inferred)*; 220 µF / 25 V (Panasonic EEEFK1E221V) | buck inductor, catch diode, input and output capacitors |
| U13 | AMS1117-3.3 (SOT-223) | LDO from `VCC/VDD` to `+3.3V` |
| C14, C15, C5, C7 | 100 nF, 220 µF, 100 nF, 10 µF / 35 V tantalum *(inferred)* | `+3.3V` decoupling |
| PWR | LED with R53 from +VREL | power present |

**Supply voltage.** Both relay types in the schematic have 24 VDC coils (`G2R-24`,
`G6D-1A-ASI`), and the coils sit directly on +VREL. The module therefore needs a **24 VDC**
supply. The usable range is set by the relays' must-operate and maximum coil voltages, not by
the regulators (LM2596: 40 V max). Check it against the Omron datasheets for the exact part
numbers: G2R/G6D coils typically pull in at ≤ 70–80 % of rated and allow about 110–130 %.
The D9 drop counts against the lower end. AC input is not possible: D9 blocks one half-wave and
the bulk capacitors are polarised.

**Logic rail: check the fitted regulator (issue H3).** `VCC/VDD` feeds the DevKit's `VIN`
pin (U1-30), where the DevKit's own 3.3 V LDO expects ≈ 5 V, and it feeds U13 (AMS1117-3.3,
dropout ≈ 1.1 V). With the schematic value LM2596S-**3.3**, both 3.3 V rails would sit near
2.2 V, below the ESP32 brown-out threshold. A working board must have an LM2596S-**5.0** (or an
adjustable one set to 5 V). Confirm this on a built unit and fix the schematic value.

**Current budget (estimate, at 24 V):**

| Load | Each | Total |
|---|---|---|
| G2R 24 VDC coil (≈ 0.53 W) | ≈ 22 mA | 2 × 22 = 44 mA |
| G6D 24 VDC coil (≈ 0.2 W) | ≈ 8 mA | 6 × 8 = 50 mA |
| channel LEDs (from +VREL, resistor values not in the netlist; 2.2 k would give ≈ 10 mA) | ≈ 10 mA | up to 80 mA |
| ESP32 + Wi-Fi peaks ≈ 500 mA at 3.3 V, through a buck at ≈ 85 % | | ≈ 80–100 mA from 24 V |
| W5500 (LAN revision) ≈ 150 mA at 3.3 V | | + ≈ 25 mA |

Plan on roughly **0.3 A at 24 V** with all relays on, plus margin for the inrush into C6/C8. Use
a 24 V DIN-rail supply of at least 0.5 A per module. The 1 A EMI filter and the fuse set the
upper limit for daisy-chained supplies.

## 4. Microcontroller: U1, a 30-pin ESP32 DevKit

The footprint "ESP - WROOM - 32" has 30 signal pins plus four mounting pads. Its numbering
matches the 30-pin ESP32 DevKit (DOIT V1) board, and every GPIO in `config.h` lands on the
right net with that mapping, so U1 is a **DevKit plugged into headers**, not a bare WROOM
module. Consequences: USB-UART, the auto-reset circuit and the EN/BOOT buttons come from the
DevKit (that is how `flash.bat` and the production console reach it), and the 3.3 V of the
ESP32 comes from the DevKit's own LDO.

| U1 pin | DevKit pin | GPIO | Net (rev 14021011) | Use in firmware | LAN revision |
|---|---|---|---|---|---|
| 1 | 3V3 | – | n.c. | – | – |
| 2 | GND | – | GND | – | – |
| 3 | D15 | 15 | n.c. | – (strapping pin) | – |
| 4 | D2 | 2 | n.c. | – (strapping pin) | – |
| 5 | D4 | 4 | ADM_SE | RS-485 DE + /RE (`PIN_RS485_SE`) | same |
| 6 | RX2 | 16 | ADM_TXD (RO of U8 / TxD of U12) | RS-485 RX (`PIN_RS485_RX`) | same |
| 7 | TX2 | 17 | ADM_RXD (DI of U8 / RxD of U12) | RS-485 TX (`PIN_RS485_TX`) | same |
| 8 | D5 | 5 | MCU_DI1 | relay 1 | same |
| 9 | D18 | 18 | MCU_DI2 | relay 2 | same |
| 10 | D19 | 19 | MCU_DI3 | relay 3 | same |
| 11 | D21 | 21 | MCU_DI4 | relay 4 | same |
| 12, 13 | RX0, TX0 | 3, 1 | n.c. (USB console) | serial log + production console | same |
| 14 | D22 | 22 | MCU_DI5 | relay 5 | same |
| 15 | D23 | 23 | MCU_DI6 | relay 6 | same |
| 16 | EN | – | n.c. | – (reset only by the DevKit button) | same |
| 17 | VP | 36 | MCU_AD1 | DIP AD1 (input only) | free (input only) |
| 18 | VN | 39 | MCU_AD2 | DIP AD2 (input only) | config switch (`PIN_CONFIG`) |
| 19 | D34 | 34 | MCU_AD3 | DIP AD3 | W5500 INT (needs a 10 k pull-up) |
| 20 | D35 | 35 | MCU_AD4 | DIP AD4 | W5500 MISO |
| 21 | D32 | 32 | MCU_AD5 | DIP AD5 | W5500 CS (10 k pull-up) |
| 22 | D33 | 33 | MCU_AD6 | DIP AD6 | W5500 MOSI |
| 23 | D25 | 25 | MCU_AD7 | DIP AD7 | W5500 SCK |
| 24 | D26 | 26 | MCU_AD8 | DIP AD8 = config switch on 14021011 | W5500 RST (`PIN_ETH_RST`) |
| 25 | D27 | 27 | R55 → RUN LED | `PIN_LED_RUN` | same |
| 26 | D14 | 14 | R54 → DATA LED | `PIN_LED_DATA` | same |
| 27 | D12 | 12 | MCU_DI8 | relay 8 (MTDI strapping pin) | same |
| 28 | D13 | 13 | MCU_DI7 | relay 7 | same |
| 29 | GND | – | GND | – | – |
| 30 | VIN | – | VCC/VDD (buck output) | – | – |

The current firmware (`HAS_LAN 1`) reads the config switch on GPIO39 and drives W5500 reset on
GPIO26. Relay 8 stays on GPIO12 until that pin is reworked. `HAS_LAN 0` skips the reset pulse
and still reads GPIO39.

**Strapping and boot pins.**

- GPIO12 (relay 8) sets the flash voltage and must be LOW at reset. It has an external pull-down
  on the ULN2803 input (R41, 10 k), and `relays::begin()` drives it LOW first.
  `ENABLE_RELAY8_GPIO12 0` drops relay 8 entirely (the output then shows as "not fitted").
- GPIO5 (relay 1) is a strapping pin with an internal pull-up at reset. The 10 k pull-down (R13)
  wins against it (≈ 0.6 V at the ULN input, below its turn-on), so relay 1 does not chatter at
  boot.
- GPIO14 (DATA LED) can toggle during boot: a brief LED flicker only.
- GPIO0, 2 and 15 are unused (n.c.), so boot and flashing are not disturbed.

## 5. Relay outputs

Driver: **Q1 ULN2803** (SOIC-18, eight Darlington sinks, 500 mA / 50 V per channel). Inputs come
from the GPIOs through series resistors R15..R22, with pull-downs to GND (R13, R14, R36..R41;
10 k according to `config.h`). The ULN2803 is non-inverting from the MCU's point of view: GPIO
HIGH means the coil is energised. Q1-9 is GND. Q1-10 (COM, the internal clamp diodes) goes to
+VREL.

Every channel has the same support circuit: coil between +VREL and the ULN output, an external
flyback diode across the coil (1N4007-class, SMA), a capacitor and a resistor across the coil
(values not in the netlist), and a status LED with its resistor from +VREL to the coil's low
side. **The channel LED therefore shows that the coil is driven, not that the contact has
closed.**

| Ch | Tag | GPIO | ULN in → out | Relay ref | Type (schematic) | Contacts | Terminal | Status LED | Flyback | C / R across coil |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `relay_1` | 5 | 1 → 18 | RL1 | Omron G2R-1 family, 24 VDC | **SPDT** (COM, NO, NC; both poles paralleled on the PCB) | J1 3-pole: 1 = NO, 2 = NC, 3 = COM | D2 / R1 | D1 | C16 / R28 |
| 2 | `relay_2` | 18 | 2 → 17 | RL2 | Omron G2R-1 family, 24 VDC | **SPDT** | J2 3-pole: 1 = NO, 2 = NC, 3 = COM | D5 / R2 | D4 | C17 / R29 |
| 3 | `relay_3` | 19 | 3 → 16 | R134 | Omron G6D-1A-ASI, 24 VDC | SPST-NO | J3 2-pole | D56 / R23 | D57 | C51 / R30 |
| 4 | `relay_4` | 21 | 4 → 15 | R4 | Omron G6D-1A-ASI | SPST-NO | J4 | D8 / R3 | D7 | C18 / R31 |
| 5 | `relay_5` | 22 | 5 → 14 | R6 | Omron G6D-1A-ASI | SPST-NO | J5 | D11 / R5 | D10 | C20 / R32 |
| 6 | `relay_6` | 23 | 6 → 13 | R8 | Omron G6D-1A-ASI | SPST-NO | J6 | D14 / R7 | D13 | C21 / R33 |
| 7 | `relay_7` | 13 | 7 → 12 | R10 | Omron G6D-1A-ASI | SPST-NO | J7 | D16 / R9 | D15 | C22 / R34 |
| 8 | `relay_8` | 12 | 8 → 11 | R12 | Omron G6D-1A-ASI | SPST-NO | J8 (pins in reverse order) | D18 / R11 | D17 | C23 / R35 |

**Channels are not equal.** Channels 1–2 are changeover relays with the larger G2R contact
(G2R-1 family: 10 A at 250 VAC / 30 VDC resistive). Channels 3–8 are slim G6D relays, normally
open only (G6D-1A: 5 A at 250 VAC / 30 VDC resistive). These ratings are the part-family
datasheet values. Confirm them for the exact fitted parts and derate for motors, lamps,
contactor coils and other inductive or capacitive loads. Put heavy or inductive loads on
channels 1–2, or switch them through an interposing contactor. The product template shows all
eight channels the same (issue L2).

The relays on channels 3–8 carry reference designators `R134, R4, R6, R8, R10, R12` in the
schematic, which collide with the resistor namespace in a BOM (issue L1).

**What the hardware does not give the firmware:** no contact feedback (the module reports the
*commanded* state), no measurement of +VREL (a lost 24 V supply goes unnoticed while the logic
still runs from it, until the logic itself drops), and no current sensing.

## 6. RS-485

Two alternative transceiver footprints share the same bus and logic nets. **Fit one, never both.**

| | U8 MAX485ESA (SOIC-8) | U12 ADM2682EBRIZ (SOIC-16W) |
|---|---|---|
| Isolation | none: the bus shares the board's GND | 5 kV rms, with its own isolated supply (isoPower) |
| Supply | +3.3V (pin 8) | +3.3V (VCC pins 2, 7) |
| Logic pins | 1 RO → GPIO16, 4 DI ← GPIO17, 2/3 /RE+DE ← GPIO4 | 3 RxD → **GPIO17**, 6 TxD ← **GPIO16**, 4/5 /RE+DE ← GPIO4 |
| Firmware setting | "Swap RX/TX" **off** | "Swap RX/TX" **on** |

The logic nets are named from the transceiver's side (`ADM_RXD` = its data input). They are
correct for the MAX485, but the ADM2682E's receiver output lands on GPIO17. This is why the
portal has the "Swap RX/TX" switch (`mbSwapRxTx`): with U12 fitted, turn it on.

Common to both: `ADM_SE` (GPIO4) has a pull-down R49, so the transceiver listens while the ESP32
boots. The bus side goes to `PORT`, a 2-pole terminal (A = pin 1, B = pin 2) with:

- R52, a 120 Ω terminator, fitted on every board;
- R50 (A to `VISOOUT`) and R51 (B to isolated GND2), 1 k fail-safe bias according to the README,
  also on every board;
- D12 SM712, an asymmetric RS-485 TVS from A and B to isolated GND2.

On a bus with several modules, the terminator and bias resistors must be removable: fit them
with jumpers and close them only at the two ends. As drawn they are on every board, so N
modules put N × 120 Ω and N bias pairs on the line. More than two or three modules overload the
drivers (issue M1).

There is no GND or shield terminal for the bus. With the isolated ADM2682E this is usually
acceptable for short runs, but a 3-wire (A, B, reference) bus is the more robust choice. With
the MAX485 variant, `VISOOUT` and GND2 are not connected to anything: the bias resistors and
the TVS then have no reference (issue M1). The MAX485 is also a 5 V part (4.75–5.25 V) on a
3.3 V rail. Use a 3.3 V transceiver (MAX3485 / SP3485) for the non-isolated variant.

## 7. Inputs, switch and LEDs

| Item | Hardware | Firmware |
|---|---|---|
| U6 8-way DIP (rev 14021011) | common to +3.3V, 4.7 k pull-downs R24..R27, R45..R48; ON = HIGH | AD8 (GPIO26) = config switch, read with debounce and a 9-sample majority at power-up. AD1..AD7 are not read by the current firmware (Modbus discrete inputs 0..6 always read 0) |
| Config switch (LAN revision) | a single switch on GPIO39, common +3.3V, external 4.7 k pull-down, ON = HIGH | `pinMode(INPUT)`; GPIO39 has no internal pull |
| PWR LED | from +VREL via R53 | – (hardware) |
| RUN LED | GPIO27 via R55 (2.2 k per `config.h`) | health: double blink = portal, 1 Hz = healthy, 5 Hz = fault |
| DATA LED | GPIO14 via R54 | link: steady = connected / Modbus master heard in the last 5 s, flicker = traffic |
| 8 channel LEDs | across each coil (§5) | – (hardware) |

## 8. LAN revision (W5500)

From `firmware/TiTiRelay8/docs/hardware-lan-rev-fa.md` and `config.h`:

| W5500 signal | GPIO | Notes |
|---|---|---|
| SCLK | 25 | VSPI host 3 (`SPI3_HOST`) |
| MOSI | 33 | |
| SCSn | 32 | 10 k pull-up to 3.3 V (chip deselected during reset) |
| MISO | 35 | input-only pin, fine for MISO |
| INTn | 34 | **10 k pull-up required** (GPIO34 has no internal pull) |
| RSTn | GPIO26, external 10 k pull-up, active LOW (`PIN_ETH_RST 26`) | firmware drives HIGH before `pinMode`, pulses 10 ms, then calls `ETH.begin` with rst = -1 |
| 3V3 | ≈ 150 mA | the 3.3 V supply must have headroom (ESP32 + W5500 ≈ 500 mA peak); 10 µF + 100 nF at the module |

Layout notes from the sheet: keep SPI traces under 5 cm and away from the coil and ULN2803 traces.
Put the RJ45 with magnetics on the board edge, away from the 220 V relay terminals, and respect
creepage between the relay section and LAN. Tie the RJ45 shield to GND through 1 nF / 2 kV.
GPIO36 remains free (input only). GPIO39 is the config switch.

## 9. Bill of materials (rev 14021011, from the netlist)

| Group | References | Footprint / value |
|---|---|---|
| MCU | U1 | 30-pin ESP32 DevKit (ESP-WROOM-32, 4 MB flash) |
| Relay driver | Q1 | ULN2803 (ULN2803ADWR, SOIC-18W) |
| Relays | RL1, RL2 | Omron G2R-1 family, 24 VDC, SPDT |
| | R134, R4, R6, R8, R10, R12 | Omron G6D-1A-ASI, 24 VDC, SPST-NO |
| RS-485 | U8 *or* U12 | MAX485ESA (SOIC-8) / ADM2682EBRIZ (SOIC-16W) |
| | D12 | SM712 (SOT-23) |
| | R50, R51, R52 | bias 1 k, bias 1 k, terminator 120 Ω |
| Power | U11, L7, D3 | LM2596S (TO-263-5), 100 µH (14.5 × 12.8 mm), 1N5822 |
| | U13 | AMS1117-3.3 (SOT-223) |
| | D9, D6, F1, EMI2 | 1N5408, 1N4753A (36 V), fuse, EMI-1A filter |
| | C6, C8, C9, C10 | radial electrolytics (1000 µF / 50 V and 25 V values in the schematic) |
| | C11, C15 | 220 µF / 25 V SMD electrolytic (EEEFK1E221V) |
| | C7, C19 | 10 µF / 35 V tantalum, case D (7343) |
| | C1..C5, C12..C14, C16..C18, C20..C23, C51 | 1206 ceramics (100 nF and 1 nF values in the schematic) |
| Channel parts | D1, D4, D7, D10, D13, D15, D17, D57 | flyback, SMA (1N4007-class) |
| | D2, D5, D8, D11, D14, D16, D18, D56 | 1206 LEDs |
| | R1..R3, R5, R7, R9, R11, R23 | LED resistors |
| | R28..R35 | across each coil |
| | R15..R22 / R13, R14, R36..R41 | ULN series / pull-down (10 k) |
| Indicators | PWR, RUN, DATA (SMA-package LEDs); R53, R54, R55 | |
| Switch | U6 | 8-way SMD DIP switch, R24..R27, R45..R48 4.7 k |
| Terminals | VIN, J1, J2 (3-pole); PORT, J3..J8 (2-pole) | Phoenix-style, 5 mm class |

The schematic library also holds parts that are not placed (SS12D07 slide switch, 74HC32,
ULN2003, a 9–36 V → 5 V isolated DC-DC). Do not take them as part of this board.

## 10. Hardware limitations in short

- 24 VDC only. Relay coils on the raw input, no monitoring of it.
- No contact feedback. No RTC (time comes from NTP, the server, the central hub or the phone).
- Mixed channels: 2 × SPDT G2R, 6 × SPST-NO G6D.
- RS-485 bias and termination on every board, no bus GND terminal. The MAX485 variant is not
  referenced and runs out of its supply spec.
- The logic regulator value in the schematic is wrong for the DevKit (check the BOM).
- The DIP board and the current firmware default (`HAS_LAN 1`) do not match.
- EN is not routed to the board: no external reset or watchdog. The firmware uses the ESP32's
  task watchdog.

The details, with fixes, are in `issues.md`.
