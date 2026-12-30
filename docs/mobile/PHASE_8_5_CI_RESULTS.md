# Phase 8.5 — CI results

## Requirement

A **fresh** GitHub Actions **mobile** workflow must run on the **exact commit** that contains the Phase 8.4/8.5 delta. Prior green runs on other SHAs are **invalid** as release evidence.

## Authorization status

| Action | Status |
|--------|--------|
| Commit local changes | **Not done** — awaiting explicit user authorization |
| Push to `origin` | **Not done** |
| Fresh workflow on new SHA | **NOT TESTED** |

## Historical reference (not valid for current working tree)

| Run | SHA | Result | Note |
|-----|-----|--------|------|
| [49983964274](https://github.com/IOTHERO/iot-data-hub/actions/runs/49983964274) | `56f6a467` (`master`) | **PASS** | Does **not** include uncommitted Phase 8.4 push + hero delta |
| [49323048393](https://github.com/IOTHERO/iot-data-hub/actions/runs/49323048393) | `platform` | **FAIL** | `add_device.dart` analyze (fixed locally) |

## Steps after authorization

```text
git add <approved paths>
git commit -m "Phase 8: hero clients, push backend, validation fixes"
git push -u origin <branch>
gh workflow run mobile.yml
gh run watch <run-id> --exit-status
```

Record:

- Commit SHA
- Run ID and URL
- Flutter **3.47.9**
- `flutter analyze` / `flutter test` / APK artifact outcome

## Local Flutter SDK

**NOT TESTED** — `flutter` not on PATH on the audit workstation.