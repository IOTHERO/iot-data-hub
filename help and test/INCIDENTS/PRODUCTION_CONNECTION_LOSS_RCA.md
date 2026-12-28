# Production connection-loss incident — RCA index

| Document | Language |
|----------|----------|
| [PRODUCTION_CONNECTION_LOSS_RCA_EN.md](PRODUCTION_CONNECTION_LOSS_RCA_EN.md) | English — full report incl. **§19–§24** (rate limit verification pass) |
| [PRODUCTION_CONNECTION_LOSS_RCA_FA.md](PRODUCTION_CONNECTION_LOSS_RCA_FA.md) | Persian summary of pass 2 |

**Incident ID:** PROD-CONN-2026-12-21  
**Updated:** 2026-12-21 (targeted H1 verification)

| Item | Status |
|------|--------|
| Production logs / env / browser capture | **BLOCKED** in investigator environment |
| H1m (shared bucket if proxy IP not trusted) | **CONFIRMED in code** |
| H1 (incident caused by `429 rate_limited`) | **STILL POSSIBLE — not CONFIRMED** (no production `429`) |
| WP1 config remediation | **Do not apply yet** — complete read-only checklist on production first |

See **§24** (EN) for executive decision on WP1.