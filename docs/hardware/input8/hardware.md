# TiTi Input-8 (DEVICE 8DI) — hardware analysis

Source of every statement below: the Proteus 8.16 SP3 project **`Mahdiyan/8 DI/14021011 8DI.pdsprj`**
(schematic `ROOT.DSN`, layout `ROOT.LYT`), its Specctra export `14021011 8DI.EDF`, and the CAM set
in `Mahdiyan/8 DI/altium/` (Gerbers, drill, IPC-D-356A netlist, CADCAM READ-ME, generated
2024-01-28). The firmware (`firmware/TiTiInput8/config.h`) is cross-checked against that netlist. Designators are the
schematic's. **Nothing here has been measured on a real board**: items marked *verify* need a bench
check before production.

Revision history in `Mahdiyan/8 DI/`: 14020903 → 14020909 → 14020927 → 14020928 → 14020929
(`8DI` and `8D-1`) → **14021011 (current, Gerbers released)**. The three 1402-09-29/10-11 exports
carry the same parts list; the two copies of the 14021011 project differ only in the save date.

## 1. Block diagram

```
 VIN (3-pin terminal, + / NC / -)
   │ F1 1 A blade fuse
   ├── D6 1N4753A (36 V zener, crowbar to -INPUT; blows F1 on reverse polarity / >36 V)
   │ D9 1N5408 series (reverse-polarity block)
 +INPUT ─────────┬───────────────────────────────────── field side: wetting / sensor supply
 -INPUT ─────────┤ C6, C8 1000 µF/50 V, C2 100 nF
                 │ EMI2  EMI-1A common-mode filter (M-IRAN)   ← -INPUT and GND are DC-connected here
                 ▼
     U11 LM2596S-3.3 buck (L7 100 µH, D3 1N5822, C9 1000 µF/50 V, C10 1000 µF/25 V, C11 220 µF)
                 │ VCC/VDD  (nominally 3.3 V — see §6)
     ┌───────────┴─────────────┐
 U1 ESP32 DevKit (VIN pin)    U13 AMS1117-3.3 → +3.3V : opto pull-ups, DIP switch, RS-485, bias
     │ GPIO 5,18,19,21,22,23,13,12 ← 8 × PC817 opto outputs (active LOW)
     │ GPIO 16/17/4             ↔ U12 ADM2682E (isolated RS-485)  or  U8 MAX485 (alternative)
     │ GPIO 36,39,34,35,32,33,25,26 ← U6 8-way DIP switch (AD1..AD8)
     │ GPIO 27 / 14             → RUN / DATA LEDs (2.2 kΩ)
 PORT (2-pin terminal) ← RS-485 A/B, SM712 TVS, R52 120 Ω termination
```

Board: two copper layers, outline about **152 × 87 mm** (photoplot bounds −76…76.1 × −43.7…43.6 mm),
SMD 1206 passives, DIL-4 SMD optocouplers, Phoenix-style pluggable terminals.

## 2. Bill of materials (reconstructed)

Values come from the schematic. **Blank = no value in the schematic** (a BOM gap, §7).

| Ref | Value / part | Footprint | Function |
|---|---|---|---|
| U1 | ESP32 "ESP WROOM 32" **30-pin DevKit** (DOIT DevKit V1 pinout) | 2 × 15 THT, 2.54 mm, rows 25.5 mm | MCU module on headers (own USB-UART, LDO, BOOT/EN keys) |
| U2–U5, U7, U9, U10, U14–U16 | PC817 | DIL04-SMD | input optocouplers (10 pcs: 8 channels + 2 for the NPN/PNP option) |
| U6 | Omron A6S-8102-PH | SOP-16, 2.54 mm | 8-way DIP: AD1..AD7 Modbus address, AD8 config switch |
| U8 | MAX485ESA | SOIC-8 | RS-485 transceiver, non-isolated alternative |
| U11 | LM2596S-3.3 | TO-263-5 | buck regulator, input up to 40 V |
| U12 | ADM2682EBRIZ | SOIC-16 wide | isolated RS-485 transceiver with integrated isoPower (5 kV rms) |
| U13 | AMS1117-3.3 | SOT-223 | LDO for `+3.3V` |
| D9 | 1N5408 | DO-27 | series reverse-polarity diode, 3 A |
| D6 | 1N4753A | DO-214 | 36 V / 1 W zener clamp after F1 |
| D3 | 1N5822 | DO-27 | buck catch diode (Schottky 3 A) |
| D12 | SM712 | SOT-23 | RS-485 asymmetric TVS (−7/+12 V) |
| D1, D4, D7, D10, D13, D19, D21, D22, D25, D27 | value "TP6KE30CA" on a 1N4007 symbol | DO-214 | diode across each opto LED chain (see §7) |
| ID1–ID5, ID7–ID9 | 1N4007 | DO-214 | wetting / sensor-supply diodes from `+INPUT` |
| D2, D5, D8, D11, D14, D20, D23, D24, D26, D28 | LED | 1206 | field-side status LED in series with each opto LED |
| PWR, RUN, DATA | LED | DO-214 pads | board LEDs |
| L1–L5, L8–L10 | "100uh" (device ELJ-FA3R9KF = 3.9 µH) | 1206 | per-channel series inductor (EMI) |
| L7 | 100 µH | 14.5 × 12.8 mm | buck inductor |
| R1, R6, R11, R16, R21, R35, R40, R56 | "FERRIT" | 1206 | ferrite bead in a resistor footprint |
| R2, R7, R12, R17, R22, R36, R41, R60 | 4.7 kΩ | 1206 | input current limit |
| R4, R9, R14, R19, R28, R38, R43, R59, R62, R66 | 4.7 kΩ | 1206 | opto collector pull-ups to `+3.3V` |
| R58, R65 | 4.7 kΩ | 1206 | NPN-mode current limit from `+INPUT` |
| R29, R63 | 680 Ω | 1206 | sensor 0 V return of IN1 / IN2 |
| R24–R27, R45–R48 | unreadable in the file (firmware notes 4.7 kΩ) | 1206 | DIP pull-downs |
| R49 | 10 kΩ | 1206 | RS-485 DE//RE pull-down (receive at reset) |
| R52 | 120 Ω | 1206 | RS-485 termination (fixed) |
| R53 | 12 kΩ | 1206 | PWR LED |
| R54, R55 | 2.2 kΩ | 1206 | DATA / RUN LEDs |
| R3, R8, R13, R18, R23, R37, R42, R61 | *blank* | 1206 | opto LED chain return to `-INPUT` |
| R5, R10, R15, R20, R39, R44 | *blank* | 1206 | dry-contact wetting resistors |
| R50, R51, R57, R64 | *blank* | 1206 | RS-485 fail-safe bias; NPN-mode limit |
| C1–C5, C12–C14 | 100 nF | 1206 | decoupling |
| C7, C19 | TAJD106K035RNJ (10 µF/35 V tantalum) | 7343 | 3.3 V and isoPower decoupling |
| C6, C8, C9 | 1000 µF/50 V | radial 30 | input bulk |
| C10 | 1000 µF/25 V | radial 25 | buck output bulk |
| C11, C15 | EEEFK1E221V (220 µF) | SMD can | 3.3 V bulk |
| F1 | car blade fuse, 1 A | CAR FUSE | input fuse |
| EMI2 | EMI-1A | 4-pin | common-mode input filter |
| K1, K2 | 6-pin slide switch (DPDT) | KEY_KESHOE 6PIN | NPN/PNP selector for IN1, IN2 |
| IN1, IN2, VIN | 3-pin terminal (TBLOCK-I3) | Phoenix 3P | |
| IN3–IN8, PORT | 2-pin terminal (TBLOCK-I2) | Phoenix 2P | |

Total in the layout: 151 placed parts, 115 nets.

## 3. Input channels

### 3.1 Channels 3–8 (dry contact or voltage, 2-pin terminal)

```
 +INPUT ─ R(wet) ─ ID ─▶ terminal pin 1 ┐  (dry contact between pin 1 and pin 2)
                       terminal pin 2 ─┘─ L ─ FB ─ 4.7k ─┬─ LED(field) ─ PC817 LED ─┬─ R(ret) ─ -INPUT
                                                        └──────── D (anti-parallel) ┘
 PC817 transistor: emitter GND, collector ─┬─ 4.7k ─ +3.3V
                                           └─ MCU_DIn (GPIO)
```

| Ch | Terminal | L | Ferrite | Limit | Field LED | Opto | Return R | Wetting diode / R | Pull-up | Net |
|---|---|---|---|---|---|---|---|---|---|---|
| 3 | IN3 | L8 | R35 | R36 | D20 | U9 | R37 | ID7 / R39 | R38 | MCU_DI3 |
| 4 | IN4 | L9 | R40 | R41 | D23 | U10 | R42 | ID8 / R44 | R43 | MCU_DI4 |
| 5 | IN5 | L1 | R1 | R2 | D2 | U2 | R3 | ID1 / R5 | R4 | MCU_DI5 |
| 6 | IN6 | L2 | R6 | R7 | D5 | U3 | R8 | ID2 / R10 | R9 | MCU_DI6 |
| 7 | IN7 | L3 | R11 | R12 | D8 | U4 | R13 | ID3 / R15 | R14 | MCU_DI7 |
| 8 | IN8 | L4 | R16 | R17 | D11 | U5 | R18 | ID4 / R20 | R19 | MCU_DI8 |

- **Dry contact (self-wetted):** wire the contact across the two terminal pins; the board supplies the
  wetting current from `+INPUT`.
- **Voltage input:** drive pin 2 with a voltage referred to the board's `-INPUT` (same supply
  family); pin 1 then stays unused.
- Input current, estimate with R(ret) = R(wet) = 0 Ω: (V_IN − 0.9 V D9 − 0.7 V ID − ≈3.2 V LEDs) /
  4.7 kΩ ≈ **4 mA at 24 V**, ≈1.5 mA at 12 V. The PC817 must sink 3.3 V / 4.7 kΩ ≈ 0.7 mA, so it needs a
  CTR of about 18 % at 24 V (easy) and about 47 % at 12 V (marginal at the low end of the CTR bins).
  *Verify* the threshold and the low level at the lowest supply voltage you will use.
- The MCU sees **LOW when the field contact is closed** (active LOW), which is the firmware default
  (`diActiveHigh = 0`). The firmware's internal pull-up only adds to the external 4.7 kΩ.

### 3.2 Channels 1 and 2 (3-wire sensors, NPN or PNP by slide switch)

Terminal: pin 1 = sensor +V (`+INPUT` through ID5 / ID9), pin 2 = signal, pin 3 = sensor 0 V
(through R29 / R63, 680 Ω, to `-INPUT`).

| Switch position | Path | Sensor type |
|---|---|---|
| K1/K2 common → NO side (K1-0) | signal → L5/L10 → ferrite R21/R56 → 4.7k R22/R60 → LED D14/D26 → opto **U7 / U14** → R23/R61 → −INPUT | **PNP** (sourcing) |
| K1/K2 common → NC side (K1-2) | +INPUT → 4.7k R58/R65 → LED D24/D28 → opto **U15 / U16** → R57/R64 → signal | **NPN** (sinking) |

The second pole of K1/K2 picks which opto drives MCU_DI1 / MCU_DI2 (pull-ups R28 / R59 and R62 /
R66). Both paths are active LOW at the MCU.

Note: the sensor supply current flows through the 680 Ω return resistor. A sensor drawing 10 mA loses
6.8 V of its supply. Check the sensor's minimum supply voltage, or fit 0 Ω if the 680 Ω is not a
deliberate current limit.

### 3.3 What the inputs are not

- **No galvanic isolation between field and logic.** `-INPUT` and GND are joined through one winding of
  the EMI-1A filter, and the field circuits run from the board's own supply. The optocouplers give level
  shifting and noise immunity; they do not separate two grounds. Do not wire field signals that are
  referred to another supply's 0 V.
- **No analog inputs.** GPIO 36/39/34/35/32/33/25 carry the DIP switch; there is no ADC front end.
- **No hardware counter.** Pulses are counted in firmware (`firmware.md` §4).
- Speed: PC817 with a 4.7 kΩ load switches in tens of µs; the limit is the firmware (2 ms sampling,
  20 ms default debounce → about 25 Hz).

## 4. MCU pin map (DevKit header → GPIO)

From the schematic symbol's pin table, checked against the IPC-356 netlist.

| DevKit pin | GPIO | Net | Use | Firmware (`config.h`) |
|---|---|---|---|---|
| 1 | 3V3 | — | not connected (board uses its own `+3.3V`) | |
| 2, 29 | GND | GND | | |
| 3 | 15 | — | free | |
| 4 | 2 | — | free | |
| 5 | 4 | ADM_SE | RS-485 DE + /RE (R49 10 k pull-down) | `PIN_RS485_SE 4` ✓ |
| 6 | 16 | ADM_TXD | transceiver output side (MAX485 RO) | `PIN_RS485_RX 16` ✓ |
| 7 | 17 | ADM_RXD | transceiver input side (MAX485 DI) | `PIN_RS485_TX 17` ✓ |
| 8 | 5 | MCU_DI1 | input 1 | i1 = 5 ✓ |
| 9 | 18 | MCU_DI2 | input 2 | i2 = 18 ✓ |
| 10 | 19 | MCU_DI3 | input 3 | i3 = 19 ✓ |
| 11 | 21 | MCU_DI4 | input 4 | i4 = 21 ✓ |
| 12, 13 | 3 / 1 | — | UART0 (USB console, `hub-provision`) | |
| 14 | 22 | MCU_DI5 | input 5 | i5 = 22 ✓ |
| 15 | 23 | MCU_DI6 | input 6 | i6 = 23 ✓ |
| 16 | EN | — | | |
| 17 | 36 | MCU_AD1 | DIP AD1 | LAN rev: free |
| 18 | 39 | MCU_AD2 | DIP AD2 | LAN rev: free |
| 19 | 34 | MCU_AD3 | DIP AD3 | LAN rev: W5500 INT |
| 20 | 35 | MCU_AD4 | DIP AD4 | LAN rev: W5500 MISO |
| 21 | 32 | MCU_AD5 | DIP AD5 | LAN rev: W5500 CS |
| 22 | 33 | MCU_AD6 | DIP AD6 | LAN rev: W5500 MOSI |
| 23 | 25 | MCU_AD7 | DIP AD7 | LAN rev: W5500 SCK |
| 24 | 26 | MCU_AD8 | DIP AD8 = config switch | `PIN_CONFIG 26` ✓ |
| 25 | 27 | via R55 | RUN LED | `PIN_LED_RUN 27` ✓ |
| 26 | 14 | via R54 | DATA LED | `PIN_LED_DATA 14` ✓ |
| 27 | **12** | MCU_DI8 | input 8 (**MTDI strapping pin**) | i8 = 12 ✓ |
| 28 | 13 | MCU_DI7 | input 7 | i7 = 13 ✓ |
| 30 | VIN | VCC/VDD | DevKit supply input | |

The firmware pin map matches this PCB. The firmware, however, is already written for the **LAN
revision** (W5500 on the former DIP pins, `HAS_LAN 1`); that revision exists only as a change sheet
(`firmware/TiTiInput8/docs/hardware-lan-rev-fa.md`) and has **no layout yet**. On the 14021011 board, GPIO 34 and 35 have the DIP
pull-downs, so the W5500 needs the PCB change before `HAS_LAN 1` can work. With `HAS_LAN 1` on this
board, `ETH.begin` fails and the firmware falls back to Wi-Fi only. That is harmless, but build with
`HAS_LAN 0` for the DIP revision. The DIP switch itself is ignored by the firmware (address from the
portal).

## 5. RS-485

- Two assembly options on the same nets: **U12 ADM2682E** (isolated, own isoPower supply, preferred for
  industrial use) or **U8 MAX485ESA** (non-isolated). Fit one, never both.
- The isolated side (VISO and isolated GND nets) exists only through the ADM2682E. With **only the
  MAX485** fitted, the fail-safe bias resistors R50/R51 and the SM712 common pin float, so the bus has
  no bias and no TVS reference.
- MAX485ESA is a **5 V part** but sits on `+3.3V` here. Use MAX3485 / SP3485 (3.3 V) if the
  non-isolated option is kept.
- On the netlist the ADM2682E's RxD/TxD pins sit on the nets the MAX485 uses for DI/RO. If the
  ADM2682E variant does not answer, set **"Swap RX/TX"** (`mb.swap`) in the portal. *Verify* on the
  first board of each variant which setting is needed, and print it on the label.
- R52 120 Ω is fixed: a module in the middle of a bus must have it removed (no jumper on this
  revision).
- RS-485 A/B order on the `PORT` terminal differs between the two variants (MAX485: PORT pin 1 = B,
  pin 2 = A). *Verify* and mark the silkscreen.

## 6. Power

| Item | Value |
|---|---|
| Supply input | DC, nominally 12–24 V (LM2596 max 40 V; D6 clamps at 36 V by blowing F1) |
| Protection | 1 A fuse, series 1N5408, 36 V zener crowbar, common-mode filter, bulk 3 × 1000 µF |
| Field supply | `+INPUT` = VIN − ≈0.9 V, unregulated, shared with wetting and 3-wire sensors |
| Logic | LM2596S-3.3 → `VCC/VDD` → DevKit VIN and AMS1117-3.3 → `+3.3V` |
| Consumption (estimate) | ESP32 Wi-Fi bursts up to ≈500 mA at 3.3 V; 8 inputs × ≈4 mA; ADM2682E ≈ 75 mA |

**Critical — verify:** the buck is the **3.3 V** version, and its output feeds both the DevKit's **VIN**
pin (which goes into the DevKit's own AMS1117) and the board's AMS1117-3.3. An AMS1117 needs about
1.1 V of headroom, so with 3.3 V in, both rails would sit near **2.2 V**. The ADM2682E needs at least
3.0 V, and the ESP32 browns out under Wi-Fi bursts. Unless the built boards use a 5 V buck
(LM2596S-5.0), fix this before production by any one of:
1. fit LM2596S-5.0 (no layout change; `VCC/VDD` becomes 5 V for both LDOs), or
2. feed the DevKit's **3V3** pin from `+3.3V` instead of VIN, and bypass U13.

Measure DevKit 3V3 and board `+3.3V` while the board publishes over Wi-Fi.

## 7. Findings (hardware)

| # | Severity | Finding | Action |
|---|---|---|---|
| H1 | **Critical** | GPIO12 (input 8, MTDI) is pulled **HIGH** by R19 4.7 kΩ whenever IN8 is open. At reset this selects 1.8 V flash and the WROOM-32 (3.3 V flash) **does not boot** unless IN8 is closed. | Production: burn the eFuse once per board, `espefuse.py --port COMx set_flash_voltage 3.3V` (permanent, ignores the strap). Next PCB: move input 8 to GPIO 36 or 39 (input-only, free after the LAN change, external pull-up already present). |
| H2 | **Critical (verify)** | LM2596S-3.3 → DevKit VIN and AMS1117-3.3 leaves about 2.2 V on both logic rails (§6). | LM2596S-5.0, or power the DevKit 3V3 directly. |
| H3 | High | 17 resistors have no value; the DIP pull-downs are unreadable. | Complete the BOM before ordering (see §2). |
| H4 | High | Diodes across the opto LEDs carry the value TP6KE30CA (30 V bidirectional TVS) on a 1N4007 symbol. A bidirectional 30 V TVS does **not** protect the LEDs against reverse polarity (LED reverse rating ≈5–6 V). | Fit 1N4007 / 1N4148 anti-parallel as the symbol shows, or add one in parallel. |
| H5 | High | Field side is not galvanically isolated from logic (`-INPUT` = GND through EMI2). | State "non-isolated inputs, same supply" in the datasheet; isolate on a later revision if needed. |
| H6 | Medium | Wetting outputs (pin 1 of IN3–IN8) and 3-wire sensor +V (IN1/IN2) come straight from `+INPUT`; a short to 0 V outside the board is limited only by the blank R(wet) or not at all (ID5/ID9), so it can blow F1 and stop the whole module. | Give R5…R44 a value (e.g. 1 kΩ) and add a PTC to the sensor supplies. |
| H7 | Medium | MAX485ESA on 3.3 V; MAX485-only build has no bias and a floating TVS. | MAX3485/SP3485; tie the bias to logic rails for that option. |
| H8 | Medium | Fixed 120 Ω termination. | Add a jumper. |
| H9 | Low | VIN terminal middle pin is not connected (earth / shield not brought to the board). | Decide: PE / shield, or a 2-pin terminal. |
| H10 | Low | "100uh" inductors labelled with a 3.9 µH part number. | Settle the value in the BOM. |
| H11 | Info | MCU is a plug-in DevKit, not a soldered module: easy service, but headers vibrate loose; the DevKit's USB-UART is how production programming works (`flash.bat`, `hub-provision`). | Keep; lock headers or switch to WROOM-32E on board later. |

## 8. Bench checklist (first article)

1. Power from 24 V: measure `+INPUT`, `VCC/VDD`, `+3.3V`, DevKit 3V3 idle and during Wi-Fi TX (H2).
2. Power up with every input open: the board must boot (serial banner). If not, H1; burn the eFuse.
3. Reverse the supply: F1 must blow, nothing else damaged.
4. Each input: close the dry contact; the field LED lights, the portal shows the input ON, the Modbus
   discrete input reads 1. Repeat on a voltage input at the lowest supply voltage (12 V).
5. IN1/IN2 with an NPN and a PNP proximity sensor in both K1/K2 positions.
6. Pulse 25 Hz on one input for 60 s: the activation counter must read 1500.
7. RS-485 at 9600 and 115200 baud with a Modbus master; find the right "Swap RX/TX" setting for the
   fitted transceiver.
