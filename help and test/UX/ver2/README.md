# Customer UI — version 2 (in progress)

Phased dark/glass refresh and login OTP UX. **Active code** is the live tree:

| Layer | Paths |
|-------|--------|
| Web | `app/css/app.css`, `app/js/views.js`, `app/js/otp.js`, `app/i18n/` |
| Flutter | `mobile/lib/ui/theme.dart`, `mobile/lib/ui/motion.dart`, `mobile/lib/ui/otp_input.dart`, `mobile/lib/screens/login.dart` |
| Plan | `help and test/UX/UI_EXECUTION_PHASES_FA.md` |
| ver1 baseline | `help and test/UX/ver1/` |

## Status

| Phase | Scope | State |
|-------|--------|--------|
| 0 | Motion + elevation tokens, reduced-motion | Done |
| 1 | Login L0 panel + L1 segmented OTP (web + Flutter, phone login) | Done |
| 2 | Splash gradient/fade, home stat/device elevation, dock shadows + motion | Done |
| 3 | Output tiles + alarm list elevation/motion (level-B icon pulse unchanged) | Done |
| 4 | Login L2 step transition, signup/forgot panels, Flutter haptics on auth/write | Done |
| 5 | Parity QA + closure | Done — see `PHASE5_CLOSURE.md` |

Design token names (web CSS variables): `--motion-*`, `--elev-*`, classes `.elev-1` … `.elev-3`, `.motion-surface`.