# Deferred physical tests

| Field | Value |
|------|-------|
| Document version | 1.0.0 |
| Software baseline | `efa88731331f60bf62ca605afbbe80c4acb7b641` (branch `platform`) |
| Audience | Product owner |
| Access label | ADMIN |
| Evidence status | PROCEDURE DOCUMENTED |
| Revision date | 1404/09/29 |

## Contents

This document is adapted from `docs/release/FINAL_DEFERRED_EXECUTION_REGISTER.md` and `PHASE_16_DEFERRED_EXECUTION_REGISTER.md`.

## Summary

Software closure is **ready to run**; EXEC rows for final product acceptance **remain open** until an authorized operator attaches evidence.

## EXEC table (summary)

| ID | Topic | Phase |

|----|--------|--------|

| EXEC-01–06 | HIL هاب/OTA/شبکه/RS‑485 | فیزیکی |

| EXEC-07–11 | Android/FCM/APK Signatureشده | عملیاتی |

| EXEC-12–15 | pentest، SAT تولید، DR، deploy | امنیت/عملیات |

| EXEC-16–18 | بار 1000 دستگاه، iOS، eFuse | اختیاری |

هر ردیف نیاز به **مجوز صریح اپراتور** دارد. بدون evidence path کامل نشود.

جزئیات PROCEDURE هر EXEC در `docs/release/PHASE_16_DEFERRED_EXECUTION_REGISTER.md`.

## Risk classification (from final register)

| دسته | EXEC | ریسک در صورت عدم اجرا |
|------|------|------------------------|
| Firmware HIL / OTA | 01–06 | رفتار cmd/OTA ناشناخته روی ناوگان واقعی |
| Android / FCM | 07–11 | عدم اثبات push و Signatureی release |
| امنیت / عملیات | 12–15 | بدون pentest مستقل یا SAT کنترل تولید |
| اختیاری / محصول | 16–18 | ظرفیت، iOS، eFuse ساخت |

**Important distinction:** Phase 16 software completion is **implementation readiness**; closing EXEC for **final product acceptance** (Phase 15 criteria) is separate and requires product-owner authorization.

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

## References

- `docs/release/PHASE_16_DEFERRED_EXECUTION_REGISTER.md`
- `README.md`
