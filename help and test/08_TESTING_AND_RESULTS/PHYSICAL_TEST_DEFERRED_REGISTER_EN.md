# Deferred physical test register

| Field | Value |
|------|-------|
| Document version | 1.0.0 |
| Software baseline | `efa88731331f60bf62ca605afbbe80c4acb7b641` (branch `platform`) |
| Audience | Product owner, QA |
| Access label | ADMIN / ENGINEERING |
| status evidence | PROCEDURE DOCUMENTED — اجرا deferred |
| Revision date | 1404/09/29 |

## Contents

This document is adapted from `docs/release/FINAL_DEFERRED_EXECUTION_REGISTER.md` and `PHASE_16_DEFERRED_EXECUTION_REGISTER.md`.

## Summary

Software closure is **ready to run**; EXEC rows for final product acceptance **remain open** until an authorized operator attaches evidence.

## EXEC table (summary)

| ID | Topic | Phase |

|----|--------|--------|

| EXEC-01–06 | HIL hub/OTA/network/RS‑485 | physical |

| EXEC-07–11 | Android/FCM/APK signed | operational |

| EXEC-12–15 | pentest, SAT production, DR, deploy | security/operations |

| EXEC-16–18 | withر 1000 device, iOS, eFuse | optional |

هر row نیfrom to **authorization explicit اپراتandر** دارد. without evidence path کامل نشandد.

## Detailed EXEC table (firmware and field — EXEC-01 through EXEC-06)

| Exec ID | Activity | Prerequisites | Expected outcome | Evidence |
|---------|--------|----------|-------------------|--------|
| EXEC-01 | flash hub + command during reboot | ESP32, USB, broker bench | ack after reboot window | log serial + MQTT |
| EXEC-02 | OTA image valid | hub bench, HTTPS artifact | boot partition جدید confirmedشده | version + boot log |
| EXEC-03 | OTA image invalid / rollback | image تست مجfrom | boot partition قبلی | شمارنده boot |
| EXEC-04 | قطع/andصل Ethernet W5500 | cable LAN | recovery of `netMode` | log network |
| EXEC-05 | GSM live with SIM | SIM800L/MC, APN | connection MQTT | log AT |
| EXEC-06 | timing RS-485 field | Relay8 on the bus | ack within SLA | trace scope/Modbus |

## Change policy

A new row needs an EXEC ID, owner, and link in `FINAL_REMAINING_WORK_REGISTER.md`. Completion without an evidence path (report, log, CI artifact) is not permitted.

### Alignment with repository baseline

All commands and service names are written for commit `efa88731331f60bf62ca605afbbe80c4acb7b641` on branch `platform`. After every upgrade, review `DOCUMENTATION_VERSION_HISTORY_EN.md` and `DOCUMENTATION_EVIDENCE_MATRIX_EN.md`.

### Responsibility boundaries

Customer: day-to-day operation and fault reporting. Installation contractor: cabling and field SAT per EXEC. Server administrator: patch, backup, and recovery. Manufacturer: provision and production line.

### Safety and compliance

Before applying a command to a real load, confirm tag min/max ranges and interlocks in `config/control.yaml`. A successful API response does not mean physical execution — verify device ack on the dashboard.

### Evidence and gaps

Load-test and CI claims in `09_LOAD_AND_PERFORMANCE/` and `08_TESTING_AND_RESULTS/` are recorded with run IDs. Open physical work is in `16_GAPS_AND_DEFERRED/DEFERRED_PHYSICAL_TESTS_EN.md`.

### Support and logging

For server troubleshooting use 30-second health checks, the `hub.audit` audit log, and section 11 of this help center. Do not attach passwords or `google-services.json` to tickets.

### Supplementary training

## References

- `.github/workflows/ci.yml`
- `simulators/loadtest.py`
- `README.md`
