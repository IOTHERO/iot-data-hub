# Start here — IOT HERO

| Field | Value |
|------|-------|
| Document version | 1.0.0 |
| Software baseline | `efa88731331f60bf62ca605afbbe80c4acb7b641` (branch `platform`) |
| Audience | All roles |
| Access label | CUSTOMER / INSTALLER / ENGINEERING / ADMIN |
| Evidence status | PROCEDURE DOCUMENTED |
| Revision date | 1404/09/29 |

## Contents

This English help center is the single entry point for server installation, field work, testing, and customer handover.

**Software baseline:** commit `efa8873…` on branch `platform`. The software is ready to run and for simulator testing; **physical and operational acceptance** is scheduled separately per the deferred register (section 16).

## Quick path by role

| Role | First document |
|-----|------------|
| Server administrator | `02_SERVER_INSTALLATION/SERVER_REQUIREMENTS_EN.md` |
| Installer | `03_HARDWARE_PRODUCTS/HARDWARE_PRODUCT_INDEX_EN.md` |
| Firmware | `04_FIRMWARE_PROGRAMMING/BUILD_GUIDE_EN.md` |
| Networking | `05_NETWORK_AND_PROTOCOLS/NETWORK_ARCHITECTURE_EN.md` |
| Customer | `06_APPLICATIONS/CUSTOMER_WEB_USER_GUIDE_EN.md` |
| Testing | `08_TESTING_AND_RESULTS/TESTING_MASTER_INDEX_EN.md` |

## Principles

1. Without evidence, do not claim device capacity or “production ready”. 2. Passwords are not in public documentation. 3. TiTi: `d/<id>/…`; Hero: `v1/device/{id}/attributes` and HTTP RPC.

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

- `README.md`
- `00_START_HERE/START_HERE_EN.md`