# Production incident RCA — intermittent “server connection lost” (Customer Web + Maker)

| Field | Value |
|--------|--------|
| Incident ID | PROD-CONN-2026-12-21 |
| Priority | CRITICAL |
| Investigation mode | READ-ONLY (no production changes applied) |
| Repository branch (investigator) | `platform` |
| Repository HEAD (investigator) | `4e1bbcb4e7e0f6c13ae22b2274442e390ee26896` |
| Report date | 2026-12-21 |
| Last updated | 2026-12-21 — targeted H1 / rate-limit verification pass |
| Production server access | **BLOCKED — EVIDENCE UNAVAILABLE** (no SSH, `deploy/.env`, hub logs, or public production URL in investigator environment) |
| Deployed backend code reviewed | **Repository `platform` @ `4e1bbcb`** (same application paths as baseline `06c4eb6`; not verified on production host) |

---

## 1. Incident summary

After updating the production host from Git, users of **Customer Web** (`/app/`) and **Maker** (`/maker/`) report that login succeeds and the UI works briefly, then a message indicates the **server connection is lost**. The failure has recurred in both apps on the **same server**. Whether the backend process stops, the reverse proxy drops streams, or the UI over-reports failure is **not yet proven** on production.

This report maps architecture, pinpoints how each UI decides “disconnected,” lists **testable hypotheses** ranked by evidence, and documents **missing production evidence** required to confirm a root cause.

---

## 2. Deployment state (investigator environment only)

### 2.1 What Git shows locally

| Item | Evidence |
|------|----------|
| Remote / branch | Not verified against production remote in this session |
| HEAD | `4e1bbcb` — `docs(help-center): add bilingual help and test documentation tree` |
| Prior release baseline (docs) | `06c4eb6` — Phase 13–16 acceptance / closure |
| Diff `06c4eb6..HEAD` for `backend/`, `app/js`, `maker/js`, `deploy/`, `frontend/js` | **Empty** — latest commits on this machine are **documentation-only** relative to the software baseline |

**Conclusion (local repo only):** Pulling “latest Git” to `4e1bbcb` does **not** by itself change Customer Web, Maker, or `hub-api` application code compared with `06c4eb6`. If production was updated to the same range, a regression **in application source** from that update is **unlikely** unless production runs a **different commit**, **dirty tree**, or **incomplete artifact copy** (static files vs Python package).

### 2.2 Production deployment state — BLOCKED

The following were **not** observed on the production host. **Production effective values must not be inferred from repository defaults** (see §19–§22).

| Item | Status | Notes |
|------|--------|--------|
| `git rev-parse HEAD` on server | **BLOCKED** | Investigator workspace: `4e1bbcb` only |
| `GET /api/versions` on production | **BLOCKED** | No production base URL configured here |
| `deploy/.env` on investigator PC | **Absent** | Not present under `deploy/` |
| `HUB_TRUSTED_PROXIES` (effective) | **BLOCKED** | Set in `deploy/docker-compose.yml` template only (`172.30.0.0/24`); not proof of running env |
| `HUB_RATE_LIMIT_PER_MIN` (effective) | **BLOCKED** | Root `.env.example` documents key; production value unknown |
| Reverse-proxy effective config | **BLOCKED** | Repo `deploy/Caddyfile` is a template |
| Access/error/application logs | **BLOCKED** | No log files or SSH in this session |
| Browser reproduction | **BLOCKED** | No authorized production URL or test account in this environment |

---

## 3. Architecture and shared dependencies

Both UIs are **static ES modules** served by the same `hub-api` process (`backend/app.py`):

| Surface | Mount | Real-time transport | Connection UI |
|---------|--------|---------------------|----------------|
| Customer Web | `/app/` | **SSE** via `fetch` → `GET /api/platform/my/stream` | **No** global “live/down” chip; **local mode strip** on API network failure; device chips use `link.down` for **device** offline |
| Maker | `/maker/` | **None** (HTTP JSON only) | Errors via **toasts** / page error panel — `errors.network` → “Cannot reach the server” |
| Engineering dashboard | `/` | **WebSocket** `GET /api/ws` | `connection.down` → “Disconnected” (`frontend/i18n`) — **not in scope** unless operators confuse it with Maker |

```mermaid
flowchart TB
  subgraph browser [Browser]
    CW[Customer Web /app]
    MK[Maker /maker]
  end
  subgraph edge [Edge TLS]
    RP[Caddy or Nginx reverse_proxy]
  end
  subgraph hub [Single hub-api process]
    API[REST /api/*]
    SSE["SSE /api/platform/my/stream"]
    AUTH[/api/auth/*]
    STATIC[StaticFiles app + maker]
  end
  DB[(PostgreSQL)]
  MQTT[EMQX / platform broker]
  CW -->|HTTPS fetch + SSE| RP
  MK -->|HTTPS fetch only| RP
  RP --> API
  RP --> SSE
  RP --> STATIC
  API --> DB
  API --> MQTT
  SSE --> DB
  AUTH --> DB
```

**Shared failure points** (both apps hit these on every authenticated action):

1. Reverse proxy → upstream reachability, timeouts, buffering/compression on long requests  
2. `Guards` middleware — network allowlist, **per-client IP rate limit**, HA standby `503` (`backend/app.py`)  
3. **Client IP derivation** — `uvicorn` `forwarded_allow_ips` = `HUB_TRUSTED_PROXIES` (`backend/server.py`, `backend/settings.py`)  
4. PostgreSQL availability / pool exhaustion  
5. Auth — access token refresh (`POST /api/auth/refresh`); refresh-token reuse revokes **all** sessions (`backend/auth.py`)  

**Not shared:** Customer SSE stream (Maker does not use it). Engineering WebSocket (Maker does not use it).

---

## 4. Customer Web — connection analysis

### 4.1 Login and session

- Tokens in `localStorage` (`app.refresh`). Access token in memory.  
- `POST /api/auth/refresh` with **single-flight** `refreshing` promise — parallel refresh with one rotating refresh token would trigger server-side reuse detection (`app/js/core.js`).  
- On refresh **401/403** only → `session.clear()`. On **429/5xx/network** → session **kept** (by design).  

### 4.2 “Server lost” UX (code paths)

| User-visible signal | Trigger | Classification |
|--------------------|---------|----------------|
| Yellow **local strip** — `local.readonly` / `local.mode` | Any `api()` call where `fetch` throws → `ApiError(0, network)` → `localMode(true)` | **F. Frontend reports offline after failed fetch** (server may still be up for other routes) |
| Toast `errors.network` — “Cannot reach the server” | `errorText()` on failed operations | Same as above |
| Device chip `link.down` — “Disconnected” | Device not online in model | **E. Device path**, not platform server |
| `window` `offline` event | Browser thinks NIC is offline | **G. Browser network state** — adds `is-offline` class (no dedicated banner in CSS beyond strip) |

Customer Web **does not** show engineering’s `connection.down` (“اتصال قطع است”) for SSE state. SSE failures in `live()` **reconnect silently every 3 s** without a global banner (`app/js/core.js`).

### 4.3 SSE lifecycle

- Started once after successful `GET /api/auth/me` (`app/js/main.js`).  
- Backend: 15 s keep-alive comments, **5 min** max stream then end (`STREAM_S = 300`, `backend/api/home.py`). Client reconnect loop handles end-of-stream.  
- Headers: `Cache-Control: no-store`, `X-Accel-Buffering: no`.  
- **Not proven on production:** proxy buffering, gzip on `text/event-stream`, or idle timeouts.

### 4.4 Post-login API burst

After login: `refreshKeys`, `prepare`, `live()` stream, `loadAlerts`, `checkPresence`, route-specific `/api/platform/my/*` (e.g. views). Navigation retriggers `render()` and more API calls. A **shared per-IP rate limit** can surface within seconds as widespread `fetch` failures → **local strip** and toasts.

---

## 5. Maker — connection analysis

### 5.1 No SSE / WebSocket

`maker/js/core.js` — `api()` only. No live connection indicator in the shell.

### 5.2 “Server lost” UX

| Signal | Trigger |
|--------|---------|
| Toast / `errorText(err)` | `fetch` throws → `ApiError(0, network)` → `t("errors.network")` → FA: **«ارتباط با سرور برقرار نشد»** |
| Full-page error on `loadContext()` | Failed `GET /api/auth/me` or org list after login |
| View load failure | e.g. dashboard `Promise.all` of many `/api/platform/stats` calls — **one failure fails the page** |

`window.addEventListener("unhandledrejection")` → toast (`maker/js/main.js`).

### 5.3 Refresh policy

Same pattern as Customer Web: only **401/403** on refresh clears session; other failures throw `refresh_failed` / network errors without signing out.

---

## 6. Browser network evidence — BLOCKED

Required captures (both apps, same time window) — **not performed** in this investigation:

| # | Capture |
|---|---------|
| 1 | First failing request URL, status, timing, response body (`error` field), **no** secrets |
| 2 | Whether failure is **429** `rate_limited`, **503** `standby`, **403** `network_not_allowed`, **5xx**, or client **(failed)** |
| 3 | Customer: `/api/platform/my/stream` — status, `Content-Type`, duration until close |
| 4 | Parallel `GET /api/health` while UI shows “lost” |
| 5 | Console unhandled rejections |

---

## 7. Reverse proxy and infrastructure — code + deploy artifacts

### 7.1 Bundled Caddy (`deploy/Caddyfile`)

- `encode gzip` on the site block — **POSSIBLE CAUSE — NOT PROVEN** for SSE if encoder buffers `text/event-stream` (must verify Caddy version behavior and response headers on production).  
- `reverse_proxy hub:8000` — no explicit `flush_interval` / timeout overrides in repo file.  
- Docker compose sets `HUB_TRUSTED_PROXIES: "172.30.0.0/24"` for Caddy on `edge` network (`deploy/docker-compose.yml`).

### 7.2 Manual / Nginx installs — documented gap

`backend/settings.py` default `trusted_proxies = "127.0.0.1"`. Comment explicitly warns: behind a reverse proxy, without trusting the proxy network, **all users share one IP** for rate limiting and allowlists.

`docs/features-and-status.md` §4 documents this as a **fixed** issue for Docker (`HUB_TRUSTED_PROXIES`). **Non-Docker** or custom Nginx without `HUB_TRUSTED_PROXIES` aligned to the proxy hop remains a **high-priority hypothesis**.

### 7.3 Rate limit

- `HUB_RATE_LIMIT_PER_MIN` default **600** per client address (`Guards` + `RateLimiter`).  
- Login works (few requests); burst after login + multiple users → **429** with `Retry-After` — both apps surface as “cannot reach server” unless JSON body is inspected.

### 7.4 HA standby

If `HUB_HA=on` and traffic hits a **non-active** node: `503` `standby` for most `/api/*` (`Guards`). Would affect **both** apps simultaneously.

---

## 8. Authentication and session — findings

| Topic | Finding |
|-------|---------|
| Access token TTL | Default 15 min — **unlikely** to explain “few seconds” unless clock skew (not observed) |
| SSE vs auth | Stream uses bearer header; 401 triggers refresh in `live()` loop |
| Refresh rotation | Reuse of old refresh token revokes **all** user sessions — could feel like “kicked out” / repeated login; distinct from transient network toast unless session cleared |
| Maker vs Customer storage | Separate refresh keys (`maker.*` vs `app.*`) — same browser can hold two sessions |

---

## 9. Timeline of failures — BLOCKED

No production timestamps. Suggested correlation template:

| Time (UTC+3:30) | Customer symptom | Maker symptom | `/api/health` | Upstream log | Proxy log | DB |
|-----------------|------------------|---------------|---------------|--------------|-----------|-----|

---

## 10. Root causes and classification (verification pass)

| ID | Hypothesis | Verdict | Evidence |
|----|------------|---------|----------|
| **H1** | Wrong proxy IP attribution → **shared** `Guards` rate bucket → **`429 rate_limited`** | **STILL POSSIBLE** (incident) — **not CONFIRMED** | Mechanism **CONFIRMED in code** (§19); **no production `429` or logs** |
| **H1m** | Mechanism: if `HUB_TRUSTED_PROXIES` does not trust the proxy hop, **all browsers share one limiter key** | **CONFIRMED** (code) | `uvicorn` `proxy_headers` + `Guards` uses `scope["client"][0]` only (§19) |
| **H2** | `HUB_ALLOWED_NETWORKS` + wrong client IP → **403** `network_not_allowed` | **STILL POSSIBLE** | Same IP attribution path; **no production 403** |
| **H3** | HA **standby** → **503** `standby` | **STILL POSSIBLE** | `Guards`; **no production 503** |
| **H4** | Database / pool → **5xx** | **STILL POSSIBLE** | **BLOCKED** — no DB logs |
| **H5** | Proxy upstream **502/504**, gzip/buffering on SSE, idle timeout → **`fetch` status 0** or aborted stream | **STILL POSSIBLE** | Customer **local strip** = status **0** only (§19.9); **no proxy logs** |
| **H6** | UI maps many failures to “server unreachable” | **CONFIRMED** (contributing) | `api()` / `errorText()` (§4–5, §19.9) |
| **H7** | App regression `06c4eb6..4e1bbcb` | **RULED OUT** (local repo) | Empty diff on application paths |
| **H8** | `hub-api` restart / crash | **BLOCKED** | No process evidence |
| **H9** | Browser `offline` / NIC | **STILL POSSIBLE** | `main.js` `offline` listener |

**CONFIRMED ROOT CAUSE for this incident:** **none** (missing production HTTP/log correlation).

**H1 is not CONFIRMED** per investigation rules: **no observed `429` with `error: "rate_limited"`** on production.

### Rejected as sole explanation (without extra evidence)

- **SSE 5-minute rotation alone** — designed; client reconnects; should not persist as total outage.  
- **Access token 15 min expiry alone** — wrong timescale for “few seconds.”

---

## 11. Impact assessment

- **User:** Intermittent loss of cloud features; Customer may enter **local readonly** mode; Maker workflows blocked by error panels/toasts.  
- **Devices:** Ingest/MQTT paths are separate; incident description (“no field devices”) does not prove device pipeline affected.  
- **Data:** No evidence of data loss; possible missed live updates during outages.

---

## 12. Affected code and configuration locations

| Component | Path |
|-----------|------|
| Rate limit + allowlist + standby | `backend/app.py` (`Guards`) |
| Trusted proxies | `backend/settings.py`, `backend/server.py` |
| SSE stream | `backend/api/home.py` (`_events`, `STREAM_S`) |
| Customer API + SSE client | `app/js/core.js`, `app/js/main.js` |
| Maker API client | `maker/js/core.js`, `maker/js/main.js`, views using `Promise.all` |
| Caddy | `deploy/Caddyfile` |
| Docker env | `deploy/docker-compose.yml` (`HUB_TRUSTED_PROXIES`) |
| Engineering WS (reference) | `frontend/js/store.js`, `backend/api/ws.py` |

---

## 13. Recommended corrective actions (proposal only — not applied)

**Do not execute without separate authorization.** Ordered by likelihood vs effort:

1. **Verify client IP at hub** (read-only): log or inspect one request’s resolved IP from hub vs real browser IP; check `HUB_TRUSTED_PROXIES` matches proxy subnet.  
2. **If single IP for all users:** set `HUB_TRUSTED_PROXIES` to proxy CIDR; ensure proxy sends `X-Forwarded-For`; restart **only** per change window (authorized).  
3. **If 429:** raise `HUB_RATE_LIMIT_PER_MIN` temporarily or fix IP attribution first (preferred).  
4. **Proxy SSE:** disable buffering/gzip for `/api/platform/my/stream` (Nginx: `proxy_buffering off`, `gzip off` for location; Caddy: validate `encode` exclusions).  
5. **If 503 standby:** fix LB health check / advisory lock / single active node.  
6. **UX hardening (code deploy):** distinguish `rate_limited` / `standby` from `network` in Customer strip and Maker toasts (requires authorized release).

---

## 14. Regression tests required (after fix)

| Test | Type |
|------|------|
| API behind reverse proxy with XFF — distinct IPs get distinct rate buckets | Integration / staging |
| Customer `live()` through Caddy — 10+ min stream, keep-alives received | Manual / automated curl |
| Maker dashboard load under rate limit — expect 429 body, not generic network only | API |
| `HUB_TRUSTED_PROXIES` negative test — wrong value → 429 under multi-user load | Staging |
| Re-run `tests/api/test_platform_stream_hero.py` + `phase822_hero_api_smoke.py` | CI |

Historical gaps (`docs/release/WEB_AND_MANAGEMENT_ACCEPTANCE_REPORT.md`): **SSE reconnect browser SAT = PARTIAL**; Maker browser acceptance **limited** — do not treat as production proof.

---

## 15. Remaining unknowns

1. Production commit SHA and static asset versions actually served.  
2. Exact HTTP status of first failing request in Customer vs Maker.  
3. Whether `hub-api` stays up (health, restart count).  
4. Effective reverse-proxy config (not just repo template).  
5. Correlation of failures with DB metrics, OOM, or 429 spikes in logs.

---

## 16. Integrated corrective-work proposal (awaiting authorization)

| Work package | Scope | Risk if deferred |
|--------------|--------|------------------|
| WP1 — Proxy + env audit | `HUB_TRUSTED_PROXIES`, XFF, allowlist, rate limit, HA role | Recurrent multi-app “outages” under normal use |
| WP2 — Proxy streaming policy | SSE location tuning | Degraded live data, unnecessary reconnect churn |
| WP3 — Evidence runbook | Standard log/Network capture for next incident | Repeated blind investigations |
| WP4 — UI error taxonomy | Customer + Maker show `rate_limited` / `standby` | Operators misdiagnose as total server down |

---

## 17. Comparison matrix

| Area | Customer Web | Maker | Shared? |
|------|--------------|-------|---------|
| Authentication | Bearer + rotating refresh | Same | **Yes** |
| Backend API | `/api/platform/my/*`, SSE stream | `/api/platform/*`, `/api/auth/*` | **Yes** (`hub-api`) |
| Database | Yes | Yes | **Yes** |
| Reverse proxy | Yes | Yes | **Yes** |
| SSE / WebSocket | SSE only | Neither | **No** |
| Session handling | `app.refresh` | `maker.refresh` | Same server session store |
| Browser errors | Local strip + toasts | Toasts + page errors | **Similar perception** |
| Backend exceptions | Unknown | Unknown | — |
| Connection monitoring | Implicit via `api()` | Implicit via `api()` | **Same pattern** |

**Why both apps look similar on one server:** they share **the same REST auth stack, guards, database, and reverse proxy**. Neither uses a dedicated “server heartbeat” UI; both map **many failure modes** to the same **network** messaging. **CONFIRMED (architecture).** The **first failing shared request** is still **BLOCKED** without browser logs.

---

## 18. Answers to required questions

| Question | Answer |
|----------|--------|
| Why similar behavior? | Shared `hub-api` + guards + proxy; similar `api()` error handling |
| Common failure point? | **Most likely** shared HTTP path (proxy IP/rate limit, standby, DB) — **not proven** |
| Backend restart? | **Unknown** |
| Exact triggering request? | **Unknown** — candidates: any `/api/platform/*` 429/503/5xx or `fetch` network error |
| Latest Git deployment cause? | **Unlikely** for `06c4eb6..4e1bbcb` code delta; **possible** for **config/env/deploy procedure** during upgrade |

---

---

## 19. Rate limiter implementation (deployed code path @ `4e1bbcb`)

Source of truth for behavior below: `backend/guards.py`, `backend/app.py` (`Guards`), `backend/settings.py`, `backend/server.py` (uvicorn). Automated contract: `tests/api/test_security_phase1.py::test_rate_limit`.

### 19.1 Algorithm and scope

| Property | Value |
|----------|--------|
| Algorithm | **Sliding window** over **60 seconds** (`RateLimiter.check`, monotonic clock) |
| Scope | **Per string key** = client IP from ASGI `scope["client"][0]`, or `"-"` if missing |
| Global vs per-user | **Per client IP only** — **not** per user, session, or endpoint |
| Per-node | **In-memory per `hub-api` process** — not shared across HA nodes (`tests/hub/test_rate_limit_node_scope.py`) |
| Default limit (env unset) | Code default `600` via `HUB_RATE_LIMIT_PER_MIN` in `Settings.from_env` — **production effective value: BLOCKED** |
| Response when exceeded | HTTP **429**, JSON `{"error":"rate_limited","message":"too many requests","retry_after_s":…}`, header **`Retry-After`** |

### 19.2 Which requests count toward `Guards` limit

| Path pattern | Counted? |
|--------------|----------|
| `/api/*` except `/api/health` | **Yes** — each HTTP request that passes allowlist calls `limiter.check()` once |
| `/api/health` | **No** |
| `/metrics` | **Yes** |
| Static UI `/`, `/app/*`, `/maker/*` | **No** (not `/api/`) |
| **WebSocket** `/api/ws` | **No** — `Guards` returns early for `scope["type"] != "http"` |
| Long-lived **SSE** `/api/platform/my/stream` | **One** count at stream **open**; keep-alives inside the stream do not re-enter `Guards`; **reconnect** = new count |
| `/ingest/*` | **Yes** if under `/api/` |

**Order:** network allowlist is evaluated **before** rate limit. A **403** allowlist refusal does **not** call `limiter.check()`.

**When already at limit:** `check()` returns `Retry-After` **without** appending another hit (no amplification on repeated 429).

**When under limit:** each request **appends one timestamp** before handler runs — includes requests that later return **401**, **404**, **5xx**, etc.

**Retries:** Customer `api()` may issue a **second** request after **401** refresh — **two** counts if both reach `Guards`.

### 19.3 Separate throttles (same client IP, different counters)

| Throttle | Trigger | Code | Typical HTTP |
|----------|---------|------|----------------|
| `Guards` API limit | All guarded `/api/*` | `RateLimiter` in `Guards` | **429** `rate_limited` |
| Login IP failures | Failed logins from IP | `AuthService` | **429** `login_throttled` |
| Account self-service | Account endpoints | `accounts.py` | **429** `account_throttled` |
| Device ingest | Messages per device | `ingest.py` | **429** `device_rate_limited` |

These do **not** share the `Guards` deque.

### 19.4 Client IP extraction and `HUB_TRUSTED_PROXIES`

| Step | Behavior |
|------|----------|
| Env var | `HUB_TRUSTED_PROXIES` read as a **single string** passed to uvicorn `forwarded_allow_ips` (`settings.py` L317; default string `"127.0.0.1"` if unset — **not production effective value**) |
| Parsing | **No hub-side split** — uvicorn interprets the string (IPs, CIDRs, or `*` per uvicorn docs) |
| Uvicorn | `proxy_headers=True`, `forwarded_allow_ips=settings.trusted_proxies` (`server.py` L111) |
| Trust model | If the **immediate peer** (e.g. Caddy container IP) is **not** in `forwarded_allow_ips`, **X-Forwarded-For is ignored** and `scope["client"]` stays the **proxy IP** |
| Rate limiter input | `Guards` uses **only** `scope["client"][0]` — **does not** read `X-Forwarded-For` itself |

**Docker template (not production proof):** `deploy/docker-compose.yml` sets `HUB_TRUSTED_PROXIES: "172.30.0.0/24"` for the hub service. **Windows bundle / manual `.env` often omit this key** (not in root `.env.example`; not in `scripts/windows/`).

**Note:** `.env.example` L45 claims rate limit applies to “WebSocket handshake”; **implementation does not rate-limit WebSockets** (`Guards` HTTP-only).

---

## 20. Production configuration inspection — BLOCKED

| Variable / setting | Effective production value | Status |
|--------------------|----------------------------|--------|
| `HUB_TRUSTED_PROXIES` | — | **BLOCKED** |
| `HUB_RATE_LIMIT_PER_MIN` | — | **BLOCKED** |
| `HUB_ALLOWED_NETWORKS` | — | **BLOCKED** |
| `HUB_HA` / node role | — | **BLOCKED** |
| Reverse proxy type | — | **BLOCKED** (template: Caddy in `deploy/`) |
| `X-Forwarded-For` / `Forwarded` on proxy | — | **BLOCKED** |
| Production commit / image digest | — | **BLOCKED** |
| `PUBLIC_HOST` / `HUB_PUBLIC_URL` | — | **BLOCKED** |

**Read-only commands for operators** (not run here): `docker compose exec hub env | grep -E 'HUB_TRUSTED|HUB_RATE|HUB_ALLOWED|HUB_HA'`; `curl -sS https://<host>/api/versions`; compare hub access log peer IP vs `X-Forwarded-For` (redacted).

---

## 21. HTTP failure correlation — evidence table

No production logs or browser capture in this pass. Template for the next collection:

| # | App | Time (UTC+3:30) | URL | Status | Body `error` (sanitized) | Duration | Backend log | Proxy log |
|---|-----|----------------|-----|--------|---------------------------|----------|-------------|-----------|
| — | — | — | — | — | **No rows collected** | — | **BLOCKED** | **BLOCKED** |

**What to grep (read-only):** `rate_limited`, `" 429 "`, `standby`, `network_not_allowed`, `502`, `503`, `504`, `connection`, `upstream`, PostgreSQL errors, OOM, container restart.

**Login succeeded** → `login_throttled` / global `rate_limited` on **first** API after login are both relevant; distinguish by JSON `error` field.

---

## 22. Client IP attribution comparison — BLOCKED

| Layer | Observed value | Status |
|-------|----------------|--------|
| Browser public IP | — | **BLOCKED** |
| Reverse proxy log (client) | — | **BLOCKED** |
| Hub `Guards` key (effective) | — | **BLOCKED** — requires hub-side logging or test request with known IP |
| Multiple users → same key? | — | **BLOCKED** |

**Do not** infer limiter key from proxy access logs alone; confirm what **`scope["client"]`** is after uvicorn forwarded-header processing.

---

## 23. UI symptom vs HTTP status (code — aids log interpretation)

| Symptom (reported) | Likely HTTP layer | Customer UI | Maker UI |
|--------------------|-------------------|-------------|----------|
| Yellow **local / offline** strip | **`fetch` threw** → status **0** | `localMode(true)` | N/A (toast unless thrown) |
| “Too many requests” / `rate_limited` | **429** + body `rate_limited` | `errorText` → `errors.rate_limited` | same i18n key |
| “Cannot reach server” toast | **0** or unknown message | `errors.network` | `errors.network` |
| 503 standby | **503** `standby` | generic API error unless code mapped | same |

If users describe “connection lost” but DevTools shows **`429 rate_limited`**, H1 is **supported** (still correlate IP). If DevTools shows **(failed)** or **502/504** with no JSON, prioritize **H5/H8** over H1.

---

## 24. Executive decision — WP1 (proxy and rate-limit correction)

| Decision | Guidance |
|----------|----------|
| **Implement WP1 config changes now?** | **No** — read-only phase; no production changes authorized |
| **Next step** | Run **WP1 read-only checklist** on production: effective `HUB_TRUSTED_PROXIES`, one multi-user IP comparison, grep logs for **`429` + `rate_limited`**, capture **first failing request** in Customer and Maker |
| **If `429 rate_limited` confirmed** and single hub IP for all users | **Then** authorize WP1 **remediation** (align `HUB_TRUSTED_PROXIES` + proxy XFF; avoid raising limit before IP fix) |
| **If no `429` in incident window** | **Do not** treat H1 as confirmed; investigate **H5** (proxy upstream / connection reset → status 0), **H3** (503), **H4** (DB) **first** |
| **Safe preparatory work** | Staging reproduction: wrong `HUB_TRUSTED_PROXIES` + two synthetic clients → shared 429 (`tests/api/test_security_phase1.py` pattern behind real Caddy) |

**Summary:** WP1 **proceed as investigation and conditional remediation**, not blind production tuning. **Another root cause may be primary** until HTTP/log evidence is collected; H1 mechanism is **CONFIRMED in code** but **incident causation remains STILL POSSIBLE**.

---

*Pass 2 complete without production host access. Close H1 with one production `429`/`rate_limited` line or hub log proving shared limiter key during the incident window.*