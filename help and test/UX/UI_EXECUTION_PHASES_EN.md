# UI/UX execution phases (customer web + Flutter)

**ver1** frozen snapshot: `help and test/UX/ver1/`. **ver2** live code: `app/`, `mobile/` (status: `help and test/UX/ver2/README.md`). Phases 0–4 implemented in ver2; phase 5 QA remains.

Planning artifact from the design discussion: dark/glass layer, elevation tokens, micro-motion, priority screens, and login “dots → MFA code” flow.  
**Rule:** each phase closes on **web** (`app/`) and **Flutter** (`mobile/`) with matched feel and `fa`/`en` i18n unless noted.

See [UI_EXECUTION_PHASES_FA.md](./UI_EXECUTION_PHASES_FA.md) for the full Persian checklist (same phase numbers).

| Phase | Focus | Rough effort |
|-------|--------|--------------|
| 0 | Design tokens, motion system, a11y | 1–2 d |
| 1 | Login L0–L1 (segmented OTP, step swap) | 2–3 d |
| 2 | Splash, home, bottom dock | 3–4 d |
| 3 | Outputs, alarms, level-B living icons | 2–3 d |
| 4 | Login L2/L3 polish, Flutter haptics | 1–2 d |
| 5 | Parity QA, frontend tests, analyze | 1–2 d |

**Start implementation after commit:** phase 0, or phase 1 L0 in parallel if you only want visual login tweaks first.

Key paths: `app/css/app.css`, `app/js/views.js`, `mobile/lib/ui/theme.dart`, `mobile/lib/screens/login.dart`.