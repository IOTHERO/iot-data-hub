# Phase 8.7 — Release B (push notifications)

**Status:** **NOT COMMITTED** — stopped at authorization gate.

## Intended scope

Migration **0026**, push API/delivery/store, Flutter `push.dart`, push tests, `scripts/phase83_e2e_api.py` extensions, push docs — per Phase 8.6 manifest **B**.

## Dependency on Release A

- **Git order:** Commit A first, then B (B parent = A SHA).
- **Runtime:** Push is additive; **0026** applies after **0025** on fresh DB.
- **Shared files:** Second commit with `git add -p` for B hunks in `app.py`, `services.py`, `postgres.py`, `app_state.dart`, db test rollback lists.

## Tests (working tree)

```text
.venv\Scripts\python.exe -m pytest tests/api/test_push_tokens.py -q
```

**Result:** **6 passed** (included in 21-test combined run on 2026-12-17).

## Commit

| Field | Value |
|-------|--------|
| SHA | — |
| Parent | — (expected: Release A commit) |
| Staged | — |

## Blocked actions

- Release B `git add` / `git commit` without authorization
- B commit before A (would mis-order shared-file hunks)

## Ready-to-run staging list (when authorized)

See `PHASE_8_6_CI_PLAN.md` Commit 2 example paths.