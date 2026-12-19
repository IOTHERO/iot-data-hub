# Package C2b — Web Browser SAT Report

**Date:** 2026-12-19  
**Verdict:** **CONDITIONAL PASS** — customer Hero flows **browser-verified** for ack, charts, and navigation; SSE reconnect **partial**; maker and engineering ops **blocked** on credentials.  
**Hub:** PID **27480**, `http://127.0.0.1:8010`, health **ok**, **no restart**.

**Evidence root:** `.phase85/phase102b-evidence/`  
**Machine summary:** `.phase85/phase102b-evidence/browser-sat-summary.json`

---

## 1. C2b verdict (managerial)

Browser acceptance closed the **highest-priority gaps** called out in Package C2: **ACTIVE unified alarm acknowledge**, **invalid / >31d chart validation UI**, and **valid custom/history charts**. Alarm raising used the **approved ingest fixture** (`scripts/phase820_sse_sat.py`) — resolve via sub-threshold telemetry, then breach — **not** direct SQL.

**SSE disconnect/reconnect** was **attempted** with CDP `Network.emulateNetworkConditions` and a `core.js` `live()` tap; full before/after event counts were **not captured** after tooling rejection — classify **PARTIAL**, not PASS.

**Maker** (`/maker/`) and **engineering plant UI** (`/`) were **not logged in** — no `MAKER_USER` or engineering operator credentials in approved env. Engineering login screen was photographed only.

**IOT HERO remains NOT COMPLETE** (mobile FCM, full ops SAT, production deploy).

---

## 2. D0 integration pytest — final status

| Item | Value |
|------|--------|
| Command | `pytest -q -m integration --ignore=tests/hardware -p no:cacheprovider` |
| Log | `.phase85/regression-integration.log` |
| Completed | **2026-12-19** ~16:16 local (log mtime) |
| Duration | **2654.85 s** (~44 min) |
| Outcome | **449 passed**, **858 deselected**, **2 errors** |
| Exit | **Non-zero** (errors) |

### Failures (classified)

| Test | Error | Classification |
|------|--------|----------------|
| `tests/drivers/test_mc.py::test_reads[udp]` | `PermissionError: WinError 10013` on UDP `sock.bind` | **Environmental** (Windows socket / port access) |
| `tests/drivers/test_mc.py::test_writes[udp]` | Same | **Environmental** |

**Not** claimed as full D0 PASS. **Quick gate** remains **`scripts/check.py --quick --offline` PASS** (856 unit tests). Integration suite is **CONDITIONAL** pending UDP MC tests on a host without bind restrictions (or marked `hardware`/platform skip policy).

---

## 3. Customer web browser matrix

| # | Workflow | Route | Method | Result | Evidence |
|---|----------|-------|--------|--------|----------|
| B1 | Session / navigation | `#/home`, `#/hero/*` | Refresh token injection + multi-route nav | **PASS** | No redirect to `#/login`; Phase 9.7.1 + this session |
| B2 | Hero dashboard | `#/hero` | Browser snapshot | **PASS** | DOM: dashboard links; screenshot partial render |
| B3 | Unified alarms list | `#/hero/alarms` | Browser | **PASS** | `01` flow; telemetry source chips |
| B4 | **ACTIVE ack** | `#/hero/alarms` | Browser click **تأیید** | **PASS** | `02-alarms-active-before-ack.png`, `03-alarms-after-ack.png`, `api-post-ack.json` |
| B5 | Ack endpoint | API | POST `.../devices/{id}/alarms/5/acknowledge` | **PASS** | State **ACKNOWLEDGED** after click |
| B6 | Active-only filter | `#/hero/alarms` | Browser + API | **PARTIAL** | Toggle in DOM; automated click **blocked** (opacity 0); API `active_only=true` **PASS** |
| B7 | Charts valid range | `#/hero/charts` | Browser | **PASS** | `04-charts-valid-24h.png` |
| B8 | Invalid range (end ≤ start) | `#/hero/charts` custom | Browser | **PASS** | `05-charts-invalid-range.png` — `پایان باید بعد از شروع باشد` |
| B9 | Range > 31 days | `#/hero/charts` custom | Browser | **PASS** | `06-charts-over-31d.png` — `بازه بیش از ۳۱ روز مجاز نیست` |
| B10 | Tenant isolation | API | `HUB_USER2` device view | **PASS** | `api-pre-browser.json` → HTTP **404** |
| B11 | SSE reconnect | `#/hero/alarms` | CDP network offline/online | **PARTIAL** | Hook installed; event count not asserted |
| B12 | Plant vs unified mix | N/A | Code + API | **PASS** | Customer list uses `/api/alarms/unified` only (C2 audit) |

### ACTIVE alarm fixture (authorized)

1. `phase820_sse_sat.py telemetry --power 0.5` — resolve prior open alarm.  
2. `phase820_sse_sat.py alarm --power 9.4+` — new **ACTIVE** telemetry alarm (alarm_id **5** in this run).  
3. Device: `dx4laimefmzpbo6vwwvkp` (phase819 fixture). Secret file: `.phase85/phase819-device-secret.json` (not copied to docs).

---

## 4. Maker browser

| Workflow | Result | Blocker |
|----------|--------|---------|
| Login `/maker/` | **BLOCKED** | `MAKER_USER` unset |
| Product / batch / firmware UI | **OPEN** | Needs maker org operator account |

**Minimum operator action:** Provide maker-panel test account (email + password) via secure channel; re-run browser walk without storing secrets in repo.

---

## 5. Engineering operations (`frontend/` at `/`)

| Workflow | Result | Evidence |
|----------|--------|----------|
| Login screen | **OBSERVED** | `07-engineering-login.png` |
| Plant dashboard / `#/alarms` / WebSocket | **OPEN** | No engineering credentials in env |
| Plant vs customer alarms | **DOCUMENTED** | Plant `/api/alarms`; customer unified API — separate |

---

## 6. Test commands (this package)

```text
.venv\Scripts\python.exe scripts\phase820_sse_sat.py threshold
.venv\Scripts\python.exe scripts\phase820_sse_sat.py alarm
.venv\Scripts\python.exe scripts\phase102b_api_evidence.py
.venv\Scripts\python.exe scripts\phase102b_post_ack.py
```

Browser: Cursor IDE browser MCP on `http://127.0.0.1:8010/app/`.

---

## 7. Remaining dependencies

| Gap | Type |
|-----|------|
| Maker browser SAT | Operator credentials |
| Engineering ops SAT | Plant operator account |
| SSE reconnect PASS | Chrome DevTools offline + event log capture |
| MC UDP integration tests | Windows bind policy / Linux CI |
| FCM / APK | Package C1 |

---

## 8. Recommended next package

**Package C3** — Android G-build + G1–G4 FCM with operator approval.  
**Package C2c** (optional) — engineering + maker browser SAT when credentials are available; SSE reconnect in full Chrome with `phase820_sse_browser_hook.js` served from `/app/` static if needed.