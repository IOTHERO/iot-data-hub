# Product guide — TiTi Relay-8 (8 DO)

| Field | Value |
|------|-------|
| Document version | 1.0.0 |
| Software baseline | `efa88731331f60bf62ca605afbbe80c4acb7b641` (branch `platform`) |
| Audience | Installer, automation technician |
| Access label | INSTALLER / ENGINEERING |
| Evidence status | SOURCE VERIFIED; field SAT deferred (EXEC-06) |
| Revision date | 1404/09/29 |

## Contents

## 1. Identification

**DEVICE 8DO (TiTi Relay-8)** — 8-channel 24 VDC relay module. PCB `14021011`. Firmware: `firmware/TiTiRelay8/` — `FW_MODEL=TR8-CPU`, version in `config.h`.

## 2. Use cases

Lighting, pumps, solenoid valves, door pulse, motor with interlocked pair. Paths: standalone MQTT/TLS, behind hub (MQTT 1883 or RS‑485), or plant YAML Modbus/MQTT device.

## 3. Relay pins and GPIO (SOURCE VERIFIED)

| Channel | GPIO |
|--------|------|
| K1–K7 | 5, 18, 19, 21, 22, 23, 13 |
| K8 | **26** (same GPIO as Input-8 channel 8; GPIO12 unused) |

RS‑485: SE=4, RX=16, TX=17. RUN LED=27 (health/link/traffic). W5500 RST=14. Config GPIO39.

## 4. Power

**24 VDC** input on VIN; about 0.3 A with all relays on. LM2596 value on schematic may need a hardware fix (H3) — do not claim production-ready without SAT on a real board.

## 5. Modbus RTU (slave)

Coils 0–7 = relay_1..8; holding 2–9 pulse 0.1 s; identify: holding 1=2.

## 6. Native MQTT

Topics `d/<device_id>/telemetry|state|cmd|ack|…`. Telemetry at least every 30 s and on change (interval ≥250 ms).

## 7. Build and provision

```powershell
cd firmware\TiTiRelay8
powershell -ExecutionPolicy Bypass -File tools\build_release.ps1
.venv\Scripts\hub-provision.exe --csv labels.csv --port COM5 --broker <host>:8883 --api https://<hub>/
```

## 8. Security

All server writes go through `backend/control.py`. Modbus on the bus has no authentication — physical bus access is the control.

## 9. Limits and status

**Physical connector-to-PCB pin map:** full detail is in the repository; SAT on a real hub **has not been performed**.

## 10. Installation checklist

Match Modbus address and baud with the hub (9600 8N1, base address 0). Change portal/AP password. Test identify from hub or server.

## References

- `docs/hardware/relay8.md`
- `firmware/TiTiRelay8/config.h`
- `docs/fa/platform/device-8do-titi-relay8.md`