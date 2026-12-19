# IOT HERO — Session handoff (2026-12-19)

**Purpose:** Close session safely; resume tomorrow from one baseline.

---

## Where everything lives

| What | Location |
|------|----------|
| **Remote source (canonical)** | GitHub `platform` branch — org **IOTHERO/iot-data-hub** (push via `origin`) |
| **Release tip (code + CI)** | `22ca775514304b836ef3cad6e78c8e40d954d803` |
| **Docs tip on remote** | `d3034e1243896bdd61568db4ada1b857a71e343f` |
| **Baseline release commit** | `94ae943` (192 files — firmware A1, PushRouter, FCM, tests, `docs/release/`) |
| **Local workspace** | `d:\Peyman Project\1405\Yaser Mahdiyan - IOT\0. OPC Server` |
| **Local-only (not in git)** | `.phase85/` (staging DB, old APK copy), `.phase811/` — **do not delete** if you need staging SAT |

**Working tree:** clean vs `origin/platform` at end of session.

---

## CI evidence (done)

- **ci** ubuntu: **1319** passed @ `94ae943` — https://github.com/IOTHERO/iot-data-hub/actions/runs/50506152788  
- **ci** windows: **1322** passed @ `94ae943`  
- **mobile** green @ `22ca775` — https://github.com/IOTHERO/iot-data-hub/actions/runs/50508829450  
- Fresh CI APK SHA-256: `ded9978f…c9ab5` (**debug-signed**) — not `.phase85/phase92-apk` (stale)

---

## Read first tomorrow

1. `docs/release/IOT_HERO_COMPLETION_TRACKER.md`  
2. `docs/release/IOT_HERO_FINAL_REMAINING_WORK_PLAN.md` (packages **R3** FCM, **R4** firmware HIL)  
3. `docs/release/PHASE_12_CI_VERIFICATION_REPORT.md`

---

## Not done (still OPEN/BLOCKED)

- G2 `google-services.json`, G3 staging-push env + **hub restart**, G1 device, G4 live FCM  
- Firmware hardware / OTA HIL  
- Pentest, production deploy  
- Product **NOT ACCEPTED** — see `IOT_HERO_FINAL_ACCEPTANCE_REPORT.md`

---

## Quick commands (Windows)

```powershell
cd "d:\Peyman Project\1405\Yaser Mahdiyan - IOT\0. OPC Server"
git pull origin platform
.venv\Scripts\python.exe scripts\check.py --quick --offline
```

**Product verdict:** traceability + CI OK; final acceptance continues next session.