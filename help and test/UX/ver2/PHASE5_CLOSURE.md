# UI ver2 — phase 5 closure (QA)

Customer web (`app/`) + Flutter (`mobile/`). Baseline: `help and test/UX/ver1/`.

## Checklist

| Item | Result |
|------|--------|
| i18n keys `auth.login_step_*`, `auth.otp_digit` in `app/i18n/fa.json` + `en.json` | OK |
| `mobile/assets/i18n` byte-identical to `app/i18n` (`tests/frontend/test_mobile.py`) | OK |
| CSP / no `innerHTML` / no inline `style=` (`tests/frontend/test_static.py`, `test_app.py`) | OK |
| `prefers-reduced-motion` + Flutter `MediaQuery.disableAnimations` (`AppMotion.reduce`) | OK |
| Phases 0–4 scope (tokens, login L0–L2, splash/home/dock, outputs/alarms, haptics) | OK |
| `ruff` + `pytest tests/frontend` (59) + hub adapter test | **2025-12-28:** 65 passed, ruff clean |
| Full `python scripts/check.py` + `pytest` | CI on `platform` (local full suite slow) |
| `flutter analyze` (mobile workflow) | CI `mobile` when engine download works |

## Commands (repeat before release)

```text
.venv\Scripts\python.exe -m pytest tests/frontend -q
.venv\Scripts\python.exe scripts/check.py
cd mobile && flutter pub get && flutter analyze && flutter test
```

## Status

Phases **0–5** documented complete after the closure commit on branch `platform`. Further visual work is **ver2.1** or phase 6+, not blockers for ver2 ship.