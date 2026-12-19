# Phase 8.4 — Security regression

## Push tokens

| Control | Status | Evidence |
|---------|--------|----------|
| Auth required on all push routes | **PASS** | `require("self")` on `backend/api/push.py` |
| User cannot revoke another user's token | **PASS** | `test_push_preferences_and_cross_user` → 404 |
| Tokens encrypted at rest | **PASS** | `seal(..., "push_token")` when `HUB_DATA_KEY` set |
| No provider secrets in clients | **PASS** | `.env.example` only; Flutter registers token string |
| No sensitive payload in API list | **PASS** | List omits `token_sealed` / raw token |

## Broader Phase 8 regression (API + static)

Executed on audit host (PostgreSQL via test harness):

```text
.venv\Scripts\python.exe -m pytest ^
  tests/api/test_push_tokens.py ^
  tests/api/test_telemetry_history_range.py ^
  tests/api/test_platform_stream_hero.py ^
  tests/frontend/test_hero_client_parity.py ^
  tests/frontend/test_hero_telemetry_range.py ^
  tests/frontend/test_hero_telemetry_normalize.py ^
  tests/frontend/test_mobile_api.py -q
```

**12 passed** (2026-12-17).

## Not executed here

- Full `scripts/check.py` bandit/pip-audit sweep (**NOT TESTED** this session).
- Penetration / cross-tenant fuzz beyond existing integration tests.