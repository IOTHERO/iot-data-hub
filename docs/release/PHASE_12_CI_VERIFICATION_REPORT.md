# Phase 12 — CI Verification Report

**Date:** 2026-12-19  
**CI verdict:** **OPEN** — no authorized push; no workflow run on release SHA.

---

## 1. Workflows (unchanged review)

| Workflow | Trigger on `platform` push | Critical jobs |
|----------|----------------------------|---------------|
| `ci.yml` | **Yes** (Phase 11) | lint → test (ubuntu + windows, **full pytest**) |
| `mobile.yml` | **Yes** (paths: `mobile/**`, `app/i18n/**`) | analyze, test, `build apk`, artifact |
| `android.yml` | Yes | Legacy WebView app — confirm separately from Flutter G5 |

**Flutter pin (CI):** **3.47.9** vs local **3.50.0** — compatibility **unverified** until `mobile` run.

---

## 2. Remote results

| Job | SHA tested | URL / run ID | Exit | Pytest / notes |
|-----|------------|--------------|------|----------------|
| ci / lint | — | — | — | — |
| ci / test ubuntu | — | — | — | — |
| ci / test windows | — | — | — | — |
| mobile / flutter | — | — | — | — |

*Populate this table immediately after authorized `git push origin platform` using GitHub Actions UI or `gh run list --branch platform`.*

---

## 3. Required acceptance (Phase 12)

- [ ] **P12-CI-01** Ubuntu `test` job: full pytest **PASS**
- [ ] **P12-CI-02** Windows `test` job: full pytest **PASS** or documented env waiver with log
- [ ] **P12-CI-03** `lint` job: ruff, bandit, pip-audit **PASS**
- [ ] **P12-CI-04** Tested commit SHA **equals** `PHASE_12_GIT_RELEASE_MANIFEST` final SHA
- [ ] **P12-CI-05** `mobile` workflow: result recorded; APK SHA if artifact produced (**G5**)

---

## 4. Local substitute (not CI evidence)

| Suite | Result | Same as Phase 11? |
|-------|--------|-------------------|
| Quick gate | 871 pass | **Yes** |
| Integration sample (15) | pass | **Yes** |

---

## 5. Post-push operator checklist

1. Note commit SHA from `git rev-parse HEAD` after push.  
2. Open `https://github.com/cmuiran/iot-data-hub/actions` → workflow **ci** → confirm SHA on run.  
3. Copy ubuntu + windows job logs (pytest summary line).  
4. If `mobile` ran, download `titiswitch-flutter-apk`, record SHA-256.  
5. Update `PHASE_11_CI_ACCEPTANCE_REPORT.md` §3–5 templates and this file §2.  
6. Set tracker **P11-CI-01** / **GAP-D-04** to **DONE** only if ubuntu green.

---

## 6. Investigation notes (pre-push)

| Topic | Conclusion |
|-------|------------|
| MC UDP Windows local | WinError **10013** — environmental; ubuntu CI authoritative |
| Integration in CI | `pytest -q` without `-m not integration` |

---

## 7. Phase 12 CI conclusion

**CONDITIONAL** until remote runs complete on the **authorized final SHA**. Do not reference pre-`a4f3800` or dirty-tree-only local runs as CI PASS.