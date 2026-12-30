# IOT HERO — Production Security Readiness (Package S2/D3)

**Date:** 2026-12-19  
**Verdict:** **NOT PRODUCTION-SECURE** — configuration checklists and CI log evidence incomplete; no third-party pentest.

---

## 1. Executive verdict

Code-level controls remain **strong** (pentest suites, RLS, control layer, MQTT ACL hooks, logging redaction). **Production readiness** requires operator execution of `deploy/setup.sh` secrets, TLS, broker hooks, disabling `--dev`, and **recorded green CI on pushed commits** — **not claimed** in this package (no workflow trigger, dirty tree vs `origin`).

Safe S2 additions: **Hero `getValues` contract tests**, **multi-node rate-limit scope test**, **local** integration runs documented below.

---

## 2. Linux CI security evidence

### Workflow (authoritative)

File: `.github/workflows/ci.yml`

| Job | Runner | Security-relevant work |
|-----|--------|------------------------|
| `lint` | ubuntu-latest | ruff, **bandit**, **pip-audit** on `requirements.lock` |
| `test` | **ubuntu-latest + windows-latest** | `python -m pytest -q` **full suite including `@integration`** |
| `loadtest` | windows-latest | scheduled / tags — capacity |
| `package` / `docker` | tags / dispatch | artifact build smoke |

**Integration coverage:** `test_platform_pentest.py`, `test_mc.py` (tcp+udp), `test_pentest.py`, `test_security_phase1.py`, tenant DB tests — all run when CI `test` job runs (no `-m not integration` in CI).

**PostgreSQL on CI:**
- **ubuntu:** `pgserver` via `tests/conftest.py` when `HUB_TEST_DATABASE_URL` unset.  
- **windows:** hosted PostgreSQL service; `HUB_TEST_DATABASE_URL=postgresql://postgres:root@...`.

### Remote CI run status

| Item | Status |
|------|--------|
| Latest GitHub Actions run for current dirty tree | **NOT AVAILABLE** — no push/workflow_dispatch in this package |
| Claim “Linux CI PASS” for platform pentest | **NOT MADE** |

**Operator action to obtain evidence:**
1. Authorized commit + push to `github.com/cmuiran/iot-data-hub.git` (or fork PR).  
2. Open Actions → workflow **ci** → job **test (ubuntu-latest)**.  
3. Record: commit SHA, run URL, exit code, pytest summary line.

### Local substitute (not a substitute for CI sign-off)

| Suite | Command | Exit | Result | Note |
|-------|---------|------|--------|------|
| Platform pentest | `pytest tests/api/test_platform_pentest.py -q` | **0** | **6 passed** | 2026-12-19, local pgserver, **dirty tree** |
| MC UDP | `pytest tests/drivers/test_mc.py -k udp -q` | **0** | **2 passed** | 2026-12-19 Windows host (environment may fail with WinError 10013) |

---

## 3. Production configuration audit (code-derived)

| Control | Dev (`--dev`) | Production requirement | Evidence |
|---------|---------------|------------------------|----------|
| `HUB_JWT_SECRET` | Auto-generated if unset | **Required** ≥32 chars; `Settings.from_env` fails without | `backend/server.py` |
| `HUB_DATA_KEY` | Falls back to JWT secret | **Must set** distinct 40+ char key for TOTP/backups/push | `settings.py` L345 |
| `HUB_DATABASE_URL` | `--embedded-db` allowed | External Postgres; migrations on start | `server.py` |
| `HUB_API_DOCS` | Default **on** if `dev` | **`HUB_API_DOCS=false`** | `settings.py` L314 |
| `HUB_CONTROL_ENABLED` | Default false | Explicit enable + policies for writes | `control.py` |
| TLS | Warn if bind ≠ localhost | `HUB_TLS_*` or Caddy reverse proxy | `server.py` L105–108 |
| MQTT platform | Warning if no hook token in docs | `HUB_BROKER_HOOK_TOKEN` + EMQX hooks | `mqtt_ingest.py` docstring |
| CORS / origins | Empty = deny foreign WS | `HUB_CORS_ORIGINS`, `HUB_ALLOWED_ORIGINS` | `guards.py` |
| Rate limit | In-memory per process | `HUB_RATE_LIMIT_PER_MIN`; **HA**: see §5 | `app.py` Guards |
| Allowlist | Empty = all | `HUB_ALLOWED_NETWORKS` optional | `guards.py` |
| Login throttle | In-memory per node | `HUB_LOGIN_IP_MAX_FAILURES` | `auth.py` |
| Device auth throttle | Per client IP in ingest | `FAILURES_PER_ADDR` | `ingest.py` |
| Backups | N/A | `HUB_BACKUP_DIR`, encryption with `HUB_DATA_KEY` | `test_security_ops.py` |
| Logs | Text/json + redact | `logging_setup.redact` | code |
| Bootstrap admin | `deploy/setup.sh` one-time password | Change on first login | `deploy/setup.sh` |

**Staging note:** `.phase85` hub on **8010** with `--dev` is **not** a production configuration (**S1-008**).

No live production or staging settings were modified in S2/D3.

---

## 4. Release hardening

| Artifact | Dev default risk | Production expectation | Status |
|----------|------------------|------------------------|--------|
| hub-api / Docker | `--dev` not in compose prod | Env from `deploy/.env` | **DOCUMENTED** `deploy/` |
| Firmware hub | PIO `hub` env | Record SHA-256 at release; OTA HTTPS+hash+sig | **A2 report** |
| Customer web / ops | Static from `frontend/` | CSP via hub-api | **CODE** |
| Android APK | **Debug sign** if no `key.properties` | Release keystore + Play/App signing | **BLOCKED** C1 |
| `google-services.json` | Absent | Staging/production Firebase project | **BLOCKED** G2 |
| `requirements.lock` | CI `lock.py --check` on Windows job | Ship lockfile | **PASS** quick gate |
| Windows bundle | CI on tag | `scripts/windows/build-bundle.ps1` artifact | **CI job** `package` |

**Stale APK** (`2026-12-15`, debug-signed) must **not** be treated as a production release.

---

## 5. Multi-node rate limiting (S1-018)

| Mechanism | Storage | Scope |
|-----------|---------|--------|
| `RateLimiter` (API) | Process RAM `dict` | Per hub-api instance / client IP |
| Login IP failures | `AuthService._failures_by_addr` | Per process |
| Device auth failures | `Ingest._failures` | Per process |
| Device msg rate | `Ingest._buckets` | Per device id in process |

**HA:** `backend/ha.py` standby node; only active publishes northbound. Rate limits **do not synchronize** across active/standby or horizontally scaled nodes without external store.

**Repository:** No Redis/shared limiter dependency — **do not implement** ad hoc in S2.

**Recommendation:** Production deploy either (a) single active API behind reverse proxy with one real client IP per user, or (b) add shared store (Redis) in a **future** approved change; until then document **effective limit = N × configured cap** for N parallel nodes.

**Test:** `tests/hub/test_rate_limit_node_scope.py` — independent limiter instances.

---

## 6. Hero `getValues` (S1-013 resolved)

| Transport | Behavior | Auth |
|-----------|----------|------|
| HTTP `POST /api/platform/my/devices/{id}/rpc` | `getValues` reads **hub live cache** (`hero_rpc.get_values`) | `Sharer` + `_owner` |
| MQTT `v1/device/.../rpc/request` | **`setValues` only** via `publish_command(hero_rpc=True)` | Device receives on subscribe |
| Device MQTT handler | `getValues` → `success: false` unsupported | `native_device._hero_command` |

**Tests:** `test_hero_rpc_get_values_reads_cache` (integration); `tests/hub/test_hero_rpc_scope.py` (unit).

**Compatibility:** Legacy clients that called `getValues` over MQTT toward the device are **not** implemented on device firmware path; server-side HTTP is the supported read path.

---

## 7. OTA acceptance

See **`IOT_HERO_OTA_SECURITY_ACCEPTANCE_PLAN.md`** — procedure only.

---

## 8. Third-party pentest

See **`IOT_HERO_THIRD_PARTY_PENTEST_SCOPE.md`**.

---

## 9. Android / FCM (G1–G5)

| Gate | Status |
|------|--------|
| G-build | **BLOCKED** (CDN 403/522 local) |
| G1 device | **BLOCKED** |
| G2 Firebase JSON | **BLOCKED** |
| G3 hub secrets + restart | **BLOCKED** |
| G4 live notification | **BLOCKED** |
| G5 CI mobile workflow | **NOT RUN** (no push) |

Minimum resume path: CI `mobile.yml` **or** VPN → G-build → G2 → G3 (operator) → G1 → G4.

---

## 10. S2 test evidence

| Command | Exit | Result |
|---------|------|--------|
| `scripts/check.py --quick --offline` | **0** | **871 passed**, 2 skipped (integration excluded); lint/bandit/lock/config **PASS** — 2026-12-19 |
| `pytest tests/hub/test_hero_rpc_scope.py tests/hub/test_rate_limit_node_scope.py -q` | **0** | **3 passed** |
| `pytest tests/api/test_platform_pentest.py -q` | **0** | **6 passed** (local; **not** CI substitute) |

---

## 11. Recommended next package

**S3 / E:** Push commit for **ci** green log on ubuntu; execute production checklist on staging mirror; pentest engagement; OTA HIL on bench; FCM SAT when G2–G4 unblocked.