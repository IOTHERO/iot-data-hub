# Product guide — TiTi Hub (gateway)

| Field | Value |
|------|-------|
| Document version | 1.0.0 |
| Software baseline | `efa88731331f60bf62ca605afbbe80c4acb7b641` (branch `platform`) |
| Audience | Hardware installer, electrical engineer, technical manager |
| Access label | INSTALLER / ENGINEERING |
| Evidence status | SOURCE VERIFIED (firmware + `docs/hardware/hub.md`); PHYSICAL VERIFICATION REQUIRED |
| Revision date | 1404/09/29 |

## Contents

## 1. Product identification

Trade name: **TiTi Hub** (module 1 — building central gateway). MCU model: ESP32-WROOM-32, 4 MB flash. Firmware version in `firmware/esp32-hub/config.h` (key `FW_VERSION`).

**Status:** Firmware and server integration are implemented in the repository; **testing on real hardware has not been performed** (PHYSICAL VERIFICATION REQUIRED).

## 2. Use cases

The hub manages TiTi modules (8 relay outputs, 8 digital inputs, etc.) over LAN/Wi‑Fi and RS‑485; toward the platform server it appears as one device under prefix `h/<hub_id>/…`. When internet is down, scenes, signed local API, and SMS commands (if configured) continue.

## 3. Interfaces

| Interface | Port/bus | Protocol |
|------|----------|--------|
| Modules MQTT → hub | TCP 1883 (default) | MQTT 3.1.1, `d/<id>/…` |
| Hub → cloud broker | 1883 or 8883 | `h/<hub_id>/…`, optional TLS |
| Installer portal | TCP 80 | HTTP `/api/*` |
| Phone local API | TCP 8080 | HMAC-SHA256, one-time nonce |
| RS‑485 | UART1 9600 8N1 | Modbus RTU master |
| GSM (SIM800L) | UART2 9600 | AT and signed SMS |

## 4. Pin table (source: `config.h` — SOURCE VERIFIED)

| Function | GPIO | Notes |
|------|------|---------|
| W5500 CS/SCK/MISO/MOSI/INT/RST | 5/18/19/23/4/13 | Ethernet SPI |
| GSM RX/TX/RST | 16/17/26 | PWRKEY not wired (-1) |
| I2C DS3231 SDA/SCL/SQW | 21/22/34 | Battery-backed clock |
| LED RUN/CONNECT/ALARM | 27/14/33 | active HIGH |
| Config button | 32 | to GND, internal pull-up |
| RS‑485 TX/RX/DE | 15/35/2 | DE high = transmit |

GPIOs 0, 12 (strap), 36 and 39 (input-only) are reserved.

## 5. Power

SIM800L: 3.4–4.4 V with peak current up to 2 A — **not** from ESP32 3.3 V pin. DS3231 with CR2032. For power outage, battery UPS/supercap for the whole hub is recommended.

## 6. Build and flash

```powershell
cd firmware\esp32-hub
platformio run
platformio run -t buildfs
```

Partitions in `partitions.csv`: two OTA slots 1.7 MB, NVS for registry and scenes.

## 7. Registration and ownership

The hub is claimed as a platform device; modules have separate credentials. The server registry sends **SHA‑256 hash** of the password, not the raw password.

## 8. Functional test (no hardware)

```powershell
.venv\Scripts\python.exe -m pytest -q tests/platform/test_hub_hardware.py tests/api/test_hub_relay.py
```

## 9. Limitations

Maximum 32 modules in registry (`MAX_MODULES`). Command expiry 30 seconds. Module MQTT on LAN without TLS — building network only.

## 10. Delivery checklist

1. Change admin and AP password from default (`admin` / `titi1234`). 2. Register online in the dashboard. 3. Test server→module command and ack. 4. Test cloud link down and scene execution (EXEC-01 after authorization).

## References

- `docs/hardware/hub.md`
- `firmware/esp32-hub/config.h`
- `docs/fa/platform/esp32-hub-for-opc-server.md`