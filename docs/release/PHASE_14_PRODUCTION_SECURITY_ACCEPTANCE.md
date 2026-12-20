# Phase 14 — Production Security Acceptance Checklist

**Status:** **Procedure only — not executed**  
**Applies to:** `deploy/` Docker/WSL and `scripts/windows/` bundle targets

Each row: verify on **target environment** after go-live authorization. Code readiness ≠ SAT PASS.

| ID | Requirement | Expected configuration | Verification | Evidence | Owner | Pass criteria |
|----|-------------|------------------------|--------------|----------|-------|---------------|
| PS-01 | No dev mode | `--dev` absent; `HUB_JWT_SECRET` ≥32 | Inspect process args / env | Screenshot or `systemctl` env redacted | Ops | No auto-generated JWT |
| PS-02 | Data key | `HUB_DATA_KEY` distinct 40+ chars | Env present | HashiCorp/vault ref | Ops | TOTP/backup decrypt works |
| PS-03 | TLS | HTTPS edge or `HUB_TLS_*` | `curl -v https://…/api/health` | TLS scan output | Ops | Valid chain, no HTTP-only clients |
| PS-04 | API docs | `HUB_API_DOCS=false` | `/docs` 404 or auth | HTTP status | Ops | No anonymous OpenAPI |
| PS-05 | Broker hook | `HUB_BROKER_HOOK_TOKEN` set | EMQX hook config | EMQX dashboard export | Ops | ACL/ingest reject bad token |
| PS-06 | MQTT TLS | Devices on 8883 | Port scan / device profile | EMQX listener | Ops | No plant-wide anon MQTT |
| PS-07 | CORS / WS | Origins explicit if browsers used | Config review | `guards.origin_allowed` inputs | Eng | Foreign origin blocked |
| PS-08 | Allowlist | `HUB_ALLOWED_NETWORKS` if required | Config | validate_config | Ops | Non-plant IP denied |
| PS-09 | Control | `HUB_CONTROL_ENABLED` policy | Env + control.yaml | Signed policy doc | Plant mgr | Matches approved risk |
| PS-10 | DB credentials | Least privilege role | `\du` in Postgres | DBA export | DBA | Not superuser for app |
| PS-11 | Backups encrypted | `HUB_BACKUP_DIR` + DATA_KEY | Restore drill on **scratch** | DR timestamp | Ops | Restored DB migrates |
| PS-12 | Rate limits / HA | Single active API **or** documented N× limit | Architecture diagram | Ops sign-off | Arch | S1-018 acknowledged |
| PS-13 | FCM prod project | Separate from staging | Firebase console | Project id record | Mobile | No staging keys in prod |
| PS-14 | Android signing | Release keystore | APK signature | Play Console fingerprint | Mobile | Not debug CI key |
| PS-15 | Monitoring | `/api/health` + security_watch | External monitor | Alert receipt | Ops | 24h green |
| PS-16 | Pentest | Third-party report | Contract | PDF + retest closure | Security | No open Critical/High |

**Staging (`.phase85`):** treat as **non-production** per **S1-008** — do not copy staging env to prod.