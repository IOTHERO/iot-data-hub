# Phase 11 — CI Acceptance Report

**Date:** 2026-12-19  
**Overall CI verdict:** **OPEN / CONDITIONAL** — workflows reviewed and locally aligned; **no remote run** on candidate SHA.  
**Phase 12:** Release manifest prepared — see `PHASE_12_GIT_RELEASE_MANIFEST.md`; remote verification tracked in `PHASE_12_CI_VERIFICATION_REPORT.md` (still **OPEN** until push).

---

## 1. Workflow review

### 1.1 `ci.yml`

| Aspect | Finding |
|--------|---------|
| Triggers | push `main`, `master`, **`platform`** (P11), PR, weekly schedule, `workflow_dispatch`, tags `v*` |
| Lint | ruff, bandit, pip-audit on `requirements.lock` |
| Test matrix | **windows-latest**, **ubuntu-latest** |
| Pytest | **Full suite** `python -m pytest -q` — **includes** `@integration` |
| Postgres | Windows: service; Ubuntu: **pgserver** via conftest |
| Lock check | Windows job only (`lock.py --check`) |
| Artifacts | loadtest JSON, windows bundle zip, docker smoke on tags/dispatch |

### 1.2 `mobile.yml`

| Aspect | Finding |
|--------|---------|
| Triggers | push `platform` + path filter `mobile/**`, `app/i18n/**` |
| Steps | Java 17, Flutter **3.47.9**, i18n cmp, pub get, analyze, test, release APK |
| Signing | Actions secrets → `key.properties`; else **debug-signed** APK |
| Artifact | `titiswitch-flutter-apk` / `app-release.apk`, 30-day retention |

### 1.3 Gaps / notes

| Gap | Severity | Mitigation |
|-----|----------|------------|
| No remote run on RC SHA | **High** | Authorized push (R1) |
| Flutter **3.47.9** CI vs **3.50.0** local | Low | Monitor analyze/test on CI; bump pin when stable |
| Untracked tests not on remote until commit | **High** | R1 manifest |
| `android.yml` parallel to `mobile.yml` | Info | Confirm which artifact is canonical for G5 |

---

## 2. Local vs remote results

| Suite | Local (2026-12-19) | Remote CI |
|-------|-------------------|-----------|
| Quick gate (`not integration`) | **871** pass, exit 0 | N/A (CI runs **full**) |
| Lint/bandit/lock/config | PASS (in quick gate) | Expected PASS |
| `test_platform_pentest.py` | **6** pass (S2 local) | **Pending** ubuntu job |
| MC UDP | **ERROR** WinError 10013 (Windows) | Expected **PASS** linux |
| Full pytest | Not run locally (time) | **Pending** |
| `mobile` workflow | Not triggered | **Pending** G5 |

**Rule:** Local quick gate **does not** substitute for ubuntu full pytest.

---

## 3. Linux CI evidence template (operator fill after push)

```
Workflow: ci
Run URL: ____________________
Commit SHA: ____________________
Job: test (ubuntu-latest)
Exit code: ____
Pytest summary: ____ passed, ____ failed, ____ skipped
MC UDP tests/drivers/test_mc.py: pass / fail
test_platform_pentest.py: pass / fail
```

---

## 4. Windows CI evidence template

Same as §3 for **windows-latest** — validates MC UDP on hosted runner and lockfile check.

---

## 5. Mobile CI evidence template (G5)

```
Workflow: mobile
Run URL: ____________________
Commit SHA: ____________________
flutter test: ____
flutter analyze: ____
APK artifact SHA-256: ____________________
Release signed: yes (secrets) / no (debug)
```

---

## 6. Remaining CI gates

| ID | Gate | Status |
|----|------|--------|
| P11-CI-01 | First green `ci` on post-commit SHA | **OPEN** |
| P11-CI-02 | Ubuntu job includes integration security tests | **OPEN** (expected PASS) |
| P11-CI-03 | Windows job full pytest | **OPEN** |
| P11-CI-04 | `mobile` artifact on same SHA | **OPEN** (G5) |
| P11-CI-05 | Tag `v*` bundle + docker smoke | **OPTIONAL** until release tag |

---

## 7. Phase 11 CI conclusion

Workflow configuration is **ready** for authorized execution after commit. Phase 11 **does not** claim CI acceptance. Update this report and `S2-001` / `GAP-D-04` when run URLs exist.