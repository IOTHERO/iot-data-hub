# System topology

| Field | Value |
|------|-------|
| Document version | 1.0.0 |
| Software baseline | `efa88731331f60bf62ca605afbbe80c4acb7b641` (branch `platform`) |
| Audience | Architect |
| Access label | ENGINEERING |
| Evidence status | SOURCE VERIFIED |
| Revision date | 1404/09/29 |

## Contents

نمودار توپولوژی بر اساس معماری تأییدشده در مخزن (SOURCE VERIFIED).

```mermaid
flowchart TB
  subgraph Field[Building field]
    H[TiTi Hub ESP32]
    R[Relay-8]
    I[Input-8]
    H <-->|MQTT 1883 / RS485| R
    H <-->|MQTT / RS485| I
  end
  subgraph DMZ[Site network]
    MQ[EMQX MQTT]
    API[hub-api FastAPI]
    DB[(PostgreSQL Timescale)]
  end
  subgraph Clients[Clients]
    WEB[Customer Web /app]
    FL[Flutter mobile]
    ENG[Engineer frontend]
    MK[Maker]
  end
  H -->|h hub_id TLS opt| MQ
  R -->|d id or via hub| MQ
  I -->|d id or via hub| MQ
  MQ --> API
  API --> DB
  WEB --> API
  FL --> API
  ENG --> API
  MK --> API
```

**Note:** Path `d/<id>/…` for a standalone module or behind a hub; envelope `h/<hub>/up` for relay traffic from the hub.

### Alignment with repository baseline

All commands and service names are written for commit `efa88731331f60bf62ca605afbbe80c4acb7b641` on branch `platform`. After every upgrade, review `DOCUMENTATION_VERSION_HISTORY_EN.md` and `DOCUMENTATION_EVIDENCE_MATRIX_EN.md`.

### Responsibility boundaries

Customer: day-to-day operation and fault reporting. Installation contractor: cabling and field SAT per EXEC. Server administrator: patch, backup, and recovery. Manufacturer: provision and production line.

## References

- `docs/hardware/hub.md`
- `deploy/docker-compose.yml`
