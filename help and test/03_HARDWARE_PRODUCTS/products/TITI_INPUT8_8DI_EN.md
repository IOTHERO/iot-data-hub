# Product guide — TiTi Input-8 (8 DI)

| Field | Value |
|------|-------|
| Document version | 1.0.0 |
| Software baseline | `efa88731331f60bf62ca605afbbe80c4acb7b641` (branch `platform`) |
| Audience | Installer, instrumentation engineer |
| Access label | INSTALLER / ENGINEERING |
| Evidence status | SOURCE VERIFIED; H1 closed in firmware (i8 = GPIO26); H2 logic rail — verify on board |
| Revision date | 1404/09/29 |

## Contents

## 1. Identification

**TiTi Input-8 (DEVICE 8DI)** — 8 read-only digital inputs. Firmware `firmware/TiTiInput8/`.

## 2. Use cases

Door contact/fault, three-wire NPN/PNP sensor, slow pulse counter. **No outputs**; the only accepted command is `identify`.

## 3. Input map (SOURCE VERIFIED)

i1..i8: GPIO 5, 18, 19, 21, 22, 23, 13, **26** (same as Relay-8 K8; rework legacy PCBs still on GPIO12/36).

## 4. Critical hardware

**H2:** Logic rail ~2.2 V due to LM2596S-3.3 — hardware must be corrected to 5 V before production. Hardware test: **NOT DONE**.

## 5. Protocol

Telemetry: `input_1..8`, `count_1..8`, `uptime_s`. Modbus: discrete 0–7, counters input registers 10–25.

## 6. Behind the hub

Hub LAN MQTT or RS‑485 with `"kind": "input"` and FC2.

## 7. Build

```powershell
cd firmware\TiTiInput8
powershell -ExecutionPolicy Bypass -File tools\build_release.ps1 -Ca ..\..\deploy\ca\ca.crt
```

Flash only after channel 8 is on GPIO26 and W5500 RST on GPIO14 (single RUN LED on GPIO27).

## 8. Control

The server control layer does not send writes to this module (security policy).

## 9. Checklist

Default debounce 20 ms; telemetry period 30 s; change default portal password.

### Alignment with repository baseline

All commands and service names are written for commit `efa88731331f60bf62ca605afbbe80c4acb7b641` on branch `platform`. After every upgrade, review `DOCUMENTATION_VERSION_HISTORY_EN.md` and `DOCUMENTATION_EVIDENCE_MATRIX_EN.md`.

## References

- `docs/hardware/input8.md`
- `docs/hardware/input8/channel-map.md`
- `firmware/TiTiInput8/config.h`