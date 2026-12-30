# Relay-8 and Input-8 — shared ESP32 pin map (LAN revision)

Single reference for PCB layout so **DEVICE 8DO** and **DEVICE 8DI** use the same DevKit wiring.
Source of truth: `firmware/TiTiRelay8/config.h` and `firmware/TiTiInput8/config.h`.

| Function | GPIO | Notes |
|---|---|---|
| Channel 1–7 | 5, 18, 19, 21, 22, 23, 13 | Relay ULN inputs / digital inputs |
| **Channel 8 (K8 / IN8)** | **26** | One net per product: relay coil driver or opto output |
| LED RUN | 27 | Health, link, traffic, portal, identify (see `relay8.md` § LEDs) |
| RS-485 SE / RX / TX | 4 / 16 / 17 | |
| Config switch | 39 | Input only, 4.7 k pull-down, ON = +3.3 V |
| W5500 SCK / MOSI / CS | 25 / 33 / 32 | |
| W5500 MISO / INT | 35 / 34 | INT needs 10 k pull-up |
| W5500 RST | 14 | Active LOW, 10 k pull-up |
| **Unused** | **2**, **12**, **36** | GPIO12 = flash strap; GPIO2 no longer used for DATA LED |

**LAN:** Build with `HAS_LAN 1` (default in both firmware trees). `HAS_LAN 0` only omits the
W5500 reset pulse (Wi‑Fi-only boards without the module).

**Legacy PCB 14021011:** Different nets. Rework before flash (channel 8, RST, single RUN LED).

Change sheets: `firmware/TiTiRelay8/docs/hardware-lan-rev-fa.md`,
`firmware/TiTiInput8/docs/hardware-lan-rev-fa.md`.