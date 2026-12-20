# Product ecosystem

| Field | Value |
|------|-------|
| Document version | 1.0.0 |
| Software baseline | `efa88731331f60bf62ca605afbbe80c4acb7b641` (branch `platform`) |
| Audience | Product owner, sales |
| Access label | CUSTOMER / ENGINEERING |
| Evidence status | VERIFIED (محدود به سه ماژول سخت‌افزاری) |
| Revision date | 1404/09/29 |

## Contents

**Implemented with full guides:** TiTi Hub, Relay-8, Input-8.

**Other families** (IR/RF, energy, smoke, leak, …) appear in planning catalog `docs/device_catalog.xlsx` but are **NOT IMPLEMENTED** — no separate guide in this center.

نرم‌افزار سرور از دستگاه‌های YAML و دستگاه‌های پلتفرم native Support می‌کند.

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

If the repository implementation has moved ahead of this text, read `docs/backend.md` (technical English) first, then log an entry in `DOCUMENTATION_GAP_REGISTER_EN.md`.

### Supplementary details (1)
- This section was added for documentation completeness and evidence traceability at baseline `efa88731331f60bf62ca605afbbe80c4acb7b641`.
- For deeper coverage, see similarly named files under `docs/fa/` and the technical reference `docs/backend.md`.
- Every test claim must be traceable in `DOCUMENTATION_EVIDENCE_MATRIX_EN.md`.

### Supplementary details (2)
- This section was added for documentation completeness and evidence traceability at baseline `efa88731331f60bf62ca605afbbe80c4acb7b641`.
- For deeper coverage, see similarly named files under `docs/fa/` and the technical reference `docs/backend.md`.
- Every test claim must be traceable in `DOCUMENTATION_EVIDENCE_MATRIX_EN.md`.

## References

- `README.md`
- `01_SYSTEM_OVERVIEW/PRODUCT_ECOSYSTEM_EN.md`
