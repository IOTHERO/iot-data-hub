# Evidence matrix

| Field | Value |
|------|-------|
| Document version | 1.0.0 |
| Software baseline | `efa88731331f60bf62ca605afbbe80c4acb7b641` (branch `platform`) |
| Audience | QA, audit |
| Access label | ADMIN / ENGINEERING |
| Evidence status | TEST VERIFIED |
| Revision date | 1404/09/29 |

## Contents

| ادعا | وضعیت | منبع |

|------|--------|------|

| CI pytest ubuntu+windows @ closure | TEST VERIFIED | runs 50594608631, 50596528211, 50598316083 |

| quick gate 872 passed | TEST VERIFIED | scripts/check.py --quick --offline |

| Flutter 49 passed | TEST VERIFIED | closure report |

| Hub firmware build SHA 8e781ed2… | TEST VERIFIED | CI artifact |

| Load 200 devices × 20 tags × 120s sim | TEST VERIFIED | CI 50011255058 @ dd3563b |

| SAT هاب/ماژول میدانی | PHYSICAL VERIFICATION REQUIRED | EXEC-01–06 |

| FCM delivery | PHYSICAL VERIFICATION REQUIRED | EXEC-07–10 |

| SKU انرژی/IR/… | NOT IMPLEMENTED | device_catalog planning |

| ظرفیت تولید N دستگاه | ESTIMATE / BLOCKED | بدون EXEC-16 |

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

- `docs/release/`
- `.github/workflows/ci.yml`
