# Phase 8.7 — CI results

**Status:** **NOT RUN** — push to `origin` not authorized; no new commits on `platform` beyond `ee3b37e`.

## Remote workflows

| Workflow | Triggered? | Commit SHA | Run ID | URL | Result |
|----------|------------|------------|--------|-----|--------|
| `ci.yml` | No | — | — | — | — |
| `mobile.yml` | No | — | — | — | — |

Prior runs (e.g. `49983964274` on `56f6a467`) are **invalid** evidence for this release.

## Local pre-push tests (2026-12-17, working tree)

| Suite | Command summary | Result |
|-------|-------------------|--------|
| Release A + B API/frontend subset | 21 pytest files | **21 passed** |

Flutter **3.47.9** analyze/test/APK: **NOT RUN** locally (no SDK on audit host).

## After authorization

```text
git push -u origin platform
gh workflow run ci.yml
gh workflow run mobile.yml
gh run list --workflow=ci.yml --limit 1
gh run list --workflow=mobile.yml --limit 1
```

Update this file with SHA, run IDs, URLs, and conclusions.