# Quick reference sheet

| Field | Value |
|------|-------|
| Document version | 1.0.0 |
| Software baseline | `efa88731331f60bf62ca605afbbe80c4acb7b641` (branch `platform`) |
| Audience | Field Technician |
| Access label | INSTALLER |
| Evidence status | PROCEDURE DOCUMENTED |
| Revision date | 1404/09/29 |

## Contents

| Task | Instruction/Direction |

|-----|------------|

| Configuration validation | `.venv\Scripts\python.exe -m hub.validate_config` |

| شبیه‌ساز محلی | `.venv\Scripts\hub-sim.exe --config-dir config --out .sim` |

| API توسعه | `.venv\Scripts\hub-api.exe --config-dir .sim/config --env-file .sim/sim.env --dev` |

| test سریع CI محلی | `.venv\Scripts\python.exe scripts\check.py --quick --offline` |

| پیش‌فرض Modbus هاب | 9600 8N1، آدرس پایه 0 |

| پورت MQTT ماژول روی هاب | 1883 (LAN) |

هشدار: نوشتن به دستگاه واقعی فقط از API کنترل با مجوز RBAC.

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

After reading this document, follow your role path in `00_START_HERE/ROLE_BASED_GUIDE_EN.md` and complete the relevant handover form in `14_HANDOVER_FORMS/`.

### Document updates

## References

- `README.md`
- `00_START_HERE/QUICK_REFERENCE_EN.md`
