# IOT HERO Help and Test Center

**Document version:** 1.0.0  
**Software baseline:** `efa88731331f60bf62ca605afbbe80c4acb7b641` (branch `platform`)  
**Software implementation status:** Ready to run — physical and operational acceptance are planned separately.

This folder is the **central English reference** for installation, planning, configuration, connectivity, testing, troubleshooting, training, and handover of the IOT HERO product.

Persian documentation uses the same tree: `*_FA.md` files and [`README_FA.md`](README_FA.md). Side-by-side map: [`DOCUMENTATION_MASTER_INDEX_BILINGUAL.md`](DOCUMENTATION_MASTER_INDEX_BILINGUAL.md). Bilingual completion status: [`BILINGUAL_DOCUMENTATION_COMPLETION_REPORT.md`](BILINGUAL_DOCUMENTATION_COMPLETION_REPORT.md).

## Where do I start?

| Role | Path |
|-----|------|
| All users | [Master index](DOCUMENTATION_MASTER_INDEX_EN.md) |
| Newcomers | [Start here](00_START_HERE/START_HERE_EN.md) |
| Server administrator | [Server installation](02_SERVER_INSTALLATION/SERVER_REQUIREMENTS_EN.md) |
| Hardware installer | [Hardware products](03_HARDWARE_PRODUCTS/HARDWARE_PRODUCT_INDEX_EN.md) |
| Firmware developer | [Firmware build guide](04_FIRMWARE_PROGRAMMING/BUILD_GUIDE_EN.md) |
| Network engineer | [Network and protocols](05_NETWORK_AND_PROTOCOLS/NETWORK_ARCHITECTURE_EN.md) |
| Customer administrator | [Customer web guide](06_APPLICATIONS/CUSTOMER_WEB_USER_GUIDE_EN.md) |
| Mobile end user | [Flutter/Android guide](06_APPLICATIONS/FLUTTER_ANDROID_USER_GUIDE_EN.md) |
| Operations engineer | [Engineering UI](06_APPLICATIONS/ENGINEER_OPERATIONS_USER_GUIDE_EN.md) |
| Manufacturer / Maker | [Maker guide](06_APPLICATIONS/MAKER_MANUFACTURER_PRODUCT_GUIDE_EN.md) |
| Testing and acceptance | [Testing index](08_TESTING_AND_RESULTS/TESTING_MASTER_INDEX_EN.md) |
| Gaps and deferred work | [Documentation gap register](DOCUMENTATION_GAP_REGISTER_EN.md) |
| Help center completion report | [HELP_CENTER_COMPLETION_REPORT_EN.md](HELP_CENTER_COMPLETION_REPORT_EN.md) |

## Ecosystem components (summary)

- **Server:** `hub-api`, PostgreSQL (+ optional Timescale), MQTT broker (e.g. EMQX in `deploy/`)
- **Customer:** web `/app/`, mobile `mobile/` (Flutter)
- **Engineering:** `frontend/` at repository root
- **Manufacturer:** `maker/`
- **Field:** TiTi hub (`firmware/esp32-hub/`), 8 relay output module, 8 digital input module

## Compatibility rules (mandatory)

- TiTi: topics `d/<id>/telemetry|cmd|ack|…`
- Hero: `v1/device/{deviceId}/attributes` and RPC on MQTT (when enabled); `getValues` reads only from HTTP RPC to the server cache
- One device registry — no second registry
- Plant alarms (engineering) are separate from platform telemetry alarms (customer)

## Additional repository documentation (technical English)

| Path | Content |
|------|--------|
| `docs/backend.md` | Backend technical reference |
| `docs/fa/` | Earlier Persian operational guides (install, operator, admin) |
| `docs/hardware/` | Verified module hardware reference |
| `docs/release/` | Phase 0–16 acceptance and repository closure reports |

## Warning

- Do not place passwords, keys, or `google-services.json` in this folder.
- Device capacity numbers or “production ready” claims are valid only with load-test evidence — see [Load and performance](09_LOAD_AND_PERFORMANCE/PERFORMANCE_MASTER_REPORT_EN.md).

---
*Version history:* [DOCUMENTATION_VERSION_HISTORY_EN.md](DOCUMENTATION_VERSION_HISTORY_EN.md)