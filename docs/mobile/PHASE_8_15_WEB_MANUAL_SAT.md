# Phase 8.15 — Customer Web manual SAT (executable checklist)

**Hub:** `http://127.0.0.1:8010/app/` (do not restart hub during SAT)  
**Browser:** Chrome or Edge (supported on this PC per `flutter doctor`)  
**Account:** Use an authorized disposable customer account already on `.phase85/db` (credentials from your secure store — not committed).

## Before starting

- [ ] `GET http://127.0.0.1:8010/api/health` → `status: ok`
- [ ] Open DevTools → Network; confirm API calls stay on same origin
- [ ] Optional: Application → Service worker / manifest for PWA offline shell

## Checklist

| # | Steps | Expected | Pass? |
|---|-------|----------|-------|
| W1 | `#/login` → sign in → refresh | Session survives; signed-in home/hero | |
| W2 | Open **IOT HERO** (`#/hero` or Me entry) | Dashboard loads | |
| W3 | Devices list vs `GET /api/platform/my/devices` | Same count/names | |
| W4 | Telemetry chart, preset range | History loads | |
| W5 | Invalid or >31-day range | Localized `hero.range_*` error | |
| W6 | Unified alarms | List matches API | |
| W7 | Events | List loads | |
| W8 | Command center (if devices + permissions) | Lifecycle visible | |
| W9 | Notification preferences (if exposed) | Toggles persist after reload | |
| W10 | Keep hero open; trigger alarm (sim/MQTT) | SSE or refetch updates UI | |
| W11 | Offline tab / airplane mode briefly | Offline shell or clear error (i18n) | |

Record **PASS/FAIL/NOT TESTED** per row in `PHASE_8_15_FINAL_REPORT.md`.

*Automated browser MCP cannot drive this SPA (zero accessibility refs in Phase 8.14); manual execution required.*