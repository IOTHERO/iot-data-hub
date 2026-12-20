# IOT HERO — Production Deployment Runbook

**Version:** 1.1 (2026-12-20, Phase 15)  
**Status:** **Procedure only — not executed** in the completion mission.  
**DR acceptance:** `docs/release/PHASE_15_DISASTER_RECOVERY_ACCEPTANCE_REPORT.md` (drill **DR-01** deferred — `PHASE_16_DEFERRED_EXECUTION_REGISTER.md` EXEC-14).  
**Software readiness:** `PHASE_16_FINAL_SOFTWARE_READINESS_REPORT.md` (deploy **not** implied).

Use this runbook for **Linux/WSL production** (`deploy/`) or **Windows bundle** (`scripts/windows/`). Pick **one** target per deployment; do not mix secrets across environments.

---

## 0. Authorization checklist (required before execution)

**Production security SAT:** measurable checklist in `docs/release/PHASE_14_PRODUCTION_SECURITY_ACCEPTANCE.md` (PS-01–PS-16). Code CI pass does not substitute.

- [ ] Named production host(s), DNS, and maintenance window approved  
- [ ] `deploy/.env` or Windows service env created from **production** secrets (never from `.phase85/e2e.env`)  
- [ ] Database backup of **existing** prod DB verified (if upgrading)  
- [ ] Rollback artifact identified (previous image tag or bundle zip)  
- [ ] `HUB_CONTROL_ENABLED` policy confirmed for go-live  
- [ ] FCM **production** Firebase project (separate from staging)  
- [ ] Android **release** keystore (not debug APK from CI)  
- [ ] Firmware OTA URL and signing keys aligned with `hub/firmware_sign.py`  
- [ ] Operator on-call for MQTT broker and device reconnect storm  

**Stop** if any item is unchecked.

---

## 1. Architecture (reference)

```
Clients ──HTTPS──► Caddy (80/443)
                      ├── /          Engineering dashboard
                      ├── /app/      Customer Hero web
                      ├── /maker/    Manufacturer panel
                      └── /api/      hub-api (FastAPI)

Devices ──MQTT TLS 8883──► EMQX ◄── hook ── hub
Devices ──TCP TLS 7000──► hub (native ingest)

hub ──► PostgreSQL/TimescaleDB (internal network only)
```

Source: `deploy/docker-compose.yml`, `docs/backend.md`, `CLAUDE.md`.

---

## 2. Linux / Docker production (`deploy/`)

### 2.1 First-time install

```bash
cd deploy
./setup.sh hub.example.com    # creates .env, certs, device CA material — gitignored
docker compose up -d --build
docker compose exec hub hub-admin create-admin --username admin
```

### 2.2 Verify health

```bash
curl -sS https://hub.example.com/api/health | jq .
# Expect: status ok, database true
```

### 2.3 Configuration

| Path | Purpose |
|------|---------|
| `deploy/config/` | `brokers.yaml`, `devices/*.yaml` field devices |
| `deploy/.env` | DB password, JWT secrets, EMQX hooks, SMS, FCM, `HUB_DATA_KEY` |
| `deploy/certs/` | TLS for edge and device TCP |

Run config validation **inside** hub container or from source tree:

```bash
docker compose exec hub hub-validate-config --config-dir /app/config
```

### 2.4 Secrets (never commit)

| Variable | Purpose |
|----------|---------|
| `HUB_DATABASE_URL` | PostgreSQL |
| `HUB_JWT_*` | Auth tokens |
| `HUB_DATA_KEY` | AES-GCM (TOTP secrets, backups) |
| `HUB_FCM_SERVER_KEY` | Push to Android (legacy key or use HTTP v1 per implementation) |
| `HUB_SMS_PROVIDER` | Optional SMS alarms |
| `HUB_CONTROL_ENABLED` | `true` only when plant approves remote control |

See `.env.example` in repo root for full list.

### 2.5 Upgrade (forward-only migrations)

1. Backup: nightly volume `hub-backups` or manual `pg_dump` per `docs/backend.md` §24.  
2. Pull/build new image tag.  
3. `docker compose up -d` — hub refuses start if migration newer than code (by design).  
4. Health check + smoke: login, one device online, one read-only tag.  
5. **Rollback:** restore pre-upgrade dump + previous image tag (not `git reset` on migrations).

### 2.6 MQTT (EMQX)

- Port **8883** published for devices.  
- `emqx-init` injects hook token from `.env` on each compose start.  
- Platform broker internal name: `platform` (`HUB_PLATFORM_BROKER`).

---

## 3. Windows production (`scripts/windows/`)

For plants without Docker:

1. Run `scripts/windows/install.ps1` (first install).  
2. Configure service via WinSW XML + env file (secrets outside repo).  
3. Use `build-bundle.ps1` for offline zip distribution.  
4. `upgrade.ps1` / `rollback.ps1` per bundle guide.

**Note:** Windows hub has ~500 concurrent socket practical limit (see features doc); large fleets prefer Linux deploy.

---

## 4. Staging vs production (this repo’s current state)

| Aspect | Staging (documented) | Production |
|--------|----------------------|------------|
| Hub URL | `http://127.0.0.1:8010` | Operator domain |
| DB | `.phase85/db` embedded | PostgreSQL/Timescale |
| Control | `false` | Policy decision |
| FCM | `.phase85/staging-push.env` **not yet created** | Firebase prod project |
| APK | Stale 2026-12-15 / `.phase85` copies (**SHA `36aaa93a…` INVALID**) | Signed release from G-build or G5 CI |

**Do not** point staging `.env` at production DB or broker.

---

## 5. Mobile release artifacts

### Android

1. Install Flutter SDK; set mirror env if `pub.dev` blocked:
   - `PUB_HOSTED_URL=https://pub.flutter-io.cn`
   - `FLUTTER_STORAGE_BASE_URL=https://storage.flutter-io.cn`
2. Place production `google-services.json` in `mobile/android/app/`.  
3. Enable Google Services plugin per `docs/mobile/FIREBASE_STAGING.md` (same steps for prod with prod JSON).  
4. Configure release signing in `mobile/android/app/build.gradle.kts` (keystore via env或 local properties — **not** in git).  
5. `flutter build apk --release` or `appbundle` — if local CDN fails, use **`mobile` CI artifact** `titiswitch-flutter-apk` (debug-signed unless Actions keystore secrets set).  
6. Record **SHA-256** in tracker; distribute via store or MDM. **Production:** require release keystore (not CI debug APK).

**AGP:** Flutter 3.50+ requires Android Gradle Plugin **≥ 9.1.1** (`mobile/android/settings.gradle.kts`).

### iOS

Requires macOS, Xcode, Apple Developer account, push capabilities. **No acceptance** until build and TestFlight/device test — out of scope for current environment.

---

## 6. Firmware release

1. Build via PlatformIO for `firmware/esp32-hub`, `TiTiRelay8`, `TiTiInput8`.  
2. Sign firmware if `hub/firmware_sign.py` enabled for OTA.  
3. Publish version metadata through maker firmware release API.  
4. OTA SAT on **non-production** device before fleet rollout.

**Firmware (2026-12-19):** Hub NVS holds in-flight module commands until ack (`broker.cpp` A1) — **verify on hardware** before fleet policy; see `FIRMWARE_RELIABILITY_ACCEPTANCE_REPORT.md` and `IOT_HERO_OTA_SECURITY_ACCEPTANCE_PLAN.md`.

---

## 7. Post-deploy monitoring

| Check | Frequency | Tool |
|-------|-----------|------|
| `/api/health` | 1 min | External monitor |
| `health_watch` | 30 s | Internal |
| `security_watch` | Daily | Cert expiry, audit chain |
| Disk / spool loss | Continuous | System alarms |
| EMQX connections | 5 min | EMQX dashboard |
| Backup success | Daily | `hub-backups` / logs |

Engineering UI: **System → Platform** (`GET /api/system/platform`) for message rates, pairing devices, SMS queue.

---

## 8. Disaster recovery

1. **Database:** Restore latest encrypted `pg_dump` from `hub-backups` to a clean Postgres instance; point `HUB_DATABASE_URL`; start hub.  
2. **Hub spool:** Volume `hub-spool` preserves store-and-forward — restore volume with backup if used.  
3. **Certs:** Regenerate only with device CA rollout plan (devices may need trust update).  
4. **MQTT:** EMQX persistence volumes — include in backup strategy.

Test restore quarterly on a scratch instance (not production overwrite without approval).

---

## 9. Rollback triggers

- Migration failure or hub crash loop after upgrade  
- Control safety incident  
- Widespread device disconnect after broker/cert change  
- Push/SMS storm from misconfiguration  

**Action:** Stop hub → restore DB snapshot → deploy previous image/bundle → verify health → communicate window.

---

## 10. Evidence to attach after go-live

Store under operator-controlled storage (not necessarily git):

- Health check JSON  
- `hub-validate-config` output  
- First device online screenshot  
- Backup/restore test timestamp  
- APK SHA-256 and signing certificate fingerprint  
- FCM test delivery id with status `sent`  

Update `IOT_HERO_COMPLETION_TRACKER.md` and `IOT_HERO_FINAL_ACCEPTANCE_REPORT.md` when production SAT completes.