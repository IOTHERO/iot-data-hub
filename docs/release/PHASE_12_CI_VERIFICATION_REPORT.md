# Phase 12 — CI Verification Report

**Date:** 2026-12-19  
**Release tip SHA:** `22ca775514304b836ef3cad6e78c8e40d954d803`  
**Primary release commit:** `94ae9434b1cdc607cf082afc493a09e54fccb9dc` (IOT HERO baseline)  
**CI verdict:** **PASS** (hub `ci` ubuntu + windows on both SHAs; `mobile` **PASS** on tip after analyze fix)

---

## 1. Commit lineage

| SHA | Message | Role |
|-----|---------|------|
| `a4f3800` | Phase 8.13–9.2 docs | Phase 11 base |
| `94ae943` | IOT HERO release baseline (192 files) | **R1 release body** |
| `22ca775` | fix(mobile): flutter analyze for CI | **Release tip** |

---

## 2. Workflow `ci` — run `50506152788` @ `94ae943`

| Job | Conclusion | Evidence |
|-----|------------|----------|
| lint | **success** | https://github.com/IOTHERO/iot-data-hub/actions/runs/50506152788 |
| test (ubuntu-latest) | **success** | **1319 passed**, 5 skipped (~7m01s) |
| test (windows-latest) | **success** | **1322 passed**, 2 skipped (~20m19s) |
| package / loadtest / docker | skipped | push (no tag) |

**headSha verified:** `94ae9434b1cdc607cf082afc493a09e54fccb9dc`

---

## 3. Workflow `mobile` — run `50506152794` @ `94ae943`

| Step | Conclusion |
|------|------------|
| flutter analyze | **failure** | `unnecessary_null_comparison` in `fcm.dart:86` |

**Remediation:** commit `22ca775` (FCM + `notify.dart` const).

---

## 4. Workflow `ci` — run `50508832699` @ `22ca775`

| Job | Conclusion |
|-----|------------|
| lint | **success** |
| test (ubuntu-latest) | **success** |
| test (windows-latest) | **success** |

URL: https://github.com/IOTHERO/iot-data-hub/actions/runs/50508832699

---

## 5. Workflow `mobile` — run `50508829450` @ `22ca775`

| Step | Conclusion |
|------|------------|
| flutter analyze | **success** |
| flutter test | **success** |
| build apk | **success** |
| artifact upload | **success** |

URL: https://github.com/IOTHERO/iot-data-hub/actions/runs/50508829450

**APK artifact** `titiswitch-flutter-apk` (CI-built, **debug-signed** without keystore secrets):

| Field | Value |
|-------|--------|
| SHA-256 | `ded9978f1360086ce8b5ff19f3b50394f8448b51f4d6f55f888c162c78fc9ab5` |
| Use for G1/G4 | **Fresh CI artifact** — not stale 2025-12-15 APK; production still needs release keystore |

---

## 6. Acceptance checklist

- [x] **P12-CI-01** Ubuntu full pytest **PASS** (`94ae943`, `22ca775`)
- [x] **P12-CI-02** Windows full pytest **PASS**
- [x] **P12-CI-03** Lint / bandit / pip-audit **PASS**
- [x] **P12-CI-04** Documented SHAs match pushed commits
- [x] **P12-CI-05** Mobile workflow **PASS** on `22ca775` (G5 **PARTIAL** — debug-signed APK)

---

## 7. Local vs remote

| Suite | Local (pre-push) | Remote |
|-------|------------------|--------|
| Quick gate 871 | yes | CI full **1319+** |
| MC UDP Windows | env error | **PASS** in ubuntu job (included in full count) |

---

## 8. Phase 12 CI conclusion

**Hub/backend CI acceptance: DONE** on release SHAs. **Mobile CI: DONE** on `22ca775`. G1/G4 device SAT and release signing remain **BLOCKED**.