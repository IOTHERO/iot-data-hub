# Phase 8.17 — Customer Web blank screen (`hero.js` syntax)

**Date:** 2026-12-17  
**Branch:** `platform` @ `f9284b3` (remote unchanged)  
**Hub:** `http://127.0.0.1:8010` — **not** restarted  
**Database:** `.phase85/db` / `.sim/db` — **not** modified  
**Git:** No commit/push; unrelated working-tree changes preserved.

---

## Root cause

| Item | Detail |
|------|--------|
| Symptom | Blank dark Customer Web at `/app/`; Chrome console: `Uncaught SyntaxError: missing ) after argument list (at hero.js:60:54)` |
| Loaded asset | **Direct ES module** `app/js/hero.js` (imported from `app/js/main.js`; not bundled) |
| Served version | Hub static mount matches repo on disk (`GET /app/js/hero.js` line 60 verified) |
| Defect | Third stat card in `home()` closed the inner `h("span", …)` and the card `h("div", …)` but **omitted one `)`** closing the outer `h("div", { class: "grid three" }, …)` that starts at line 54 |

Malformed tail (before fix):

```javascript
h("div", { class: "grid three" },
  …card1…,
  …card2…,
  h("div", { class: "card tight" }, …, h("span", …, list.length)));  // only closes card + span, not grid
```

Fix: line 60 ends with `list.length)));` (three closing parens after `length`).

**Secondary blocker (post-parse):** `hero.js` and `hero_telemetry.js` import `{ header }` from `./more.js`, but `header` was a non-exported function. After the syntax fix, module evaluation would fail with *does not provide an export named 'header'* until `more.js` exports it. Minimal one-word change: `export function header(…)`.

---

## Files changed

| File | Change |
|------|--------|
| `app/js/hero.js` | Line 60: add missing `)` on `grid three` `h()` call |
| `app/js/more.js` | `export function header` so hero modules can import it |

No API, auth, routing, backend, or dependency changes.

---

## Automated validation

| Check | Result |
|-------|--------|
| `node --check app/js/hero.js` | **PASS** |
| `node --check app/js/more.js` | **PASS** |
| `pytest tests/frontend/` | **54 passed** |
| `pytest tests/frontend/test_hero_client_parity.py tests/frontend/test_app.py` | **7 passed** |
| Served `hero.js` / `more.js` on 8010 | Match fixed sources |

Similar `list.length` / unbalanced `h(` patterns in other `app/js/*` files: **none found**.

---

## Browser verification (separate from pytest)

| Environment | Result |
|-------------|--------|
| **User Chrome (pre-fix)** | Syntax error at `hero.js:60:54`; blank screen (**reported**) |
| **Cursor embedded browser (8.17)** | Before fix / stale module cache: empty `#app` or import error on `header`. After fix + navigation to `http://127.0.0.1:8010/app/?v=817#/login`: **login UI mounts** (email/password fields, Persian copy, links). **Not** a full manual SAT (no login submit, hero routes, or alarms/charts exercised). |
| **Real Chrome re-test by operator** | **NOT EXECUTED** in this phase session |

Do **not** treat embedded-browser login render as production SAT **PASS**.

---

## Acceptance blockers (unchanged from 8.16)

- Full **Chrome/Edge** manual checklist (`PHASE_8_15_WEB_MANUAL_SAT.md`) after this fix  
- Offline **APK** (AGP 9.1.0 cache)  
- **FCM** / physical device  
- Operator should hard-refresh or cache-bust if an old `hero.js` remains in the tab

---

## Verdict

**CONDITIONAL**

- **PASS (automated):** Syntax and frontend test suite; served files updated; embedded browser shows login shell.  
- **BLOCKED for closure:** Operator Chrome confirmation that `/app/` mounts without console errors and hero routes work end-to-end.

---

## Phase 9

Not started (per scope).