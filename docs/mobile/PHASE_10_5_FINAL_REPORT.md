# Phase 10.5 — Final staging push acceptance

**Date:** 2026-12-19  
**Based on:** Phase 10.3, 10.4  
**Final verdict: FAIL / BLOCKED** — no real staging FCM on device; gates **G2**, **G1**, **G3**, **G4** not cleared

Evidence: `.phase85/phase105-evidence/preflight.txt`

---

## Acceptance criterion

| Requirement | Status |
|-------------|--------|
| Real notification on authorized Android device | **NOT TESTED** |
| Hub delivery log `sent` from FCM provider success | **NOT TESTED** |
| **Phase 10.5 PASS** | **No** |

---

## Stage A — Preflight and build

| Step | Status | Result |
|------|--------|--------|
| Repository preserved | **PASS** | No git mutations; unrelated tree untouched |
| Staging `google-services.json` | **BLOCKED (G2)** | **Absent** (0 files in repo) |
| Package / Firebase consistency | **BLOCKED** | Expected `ir.titiswitch.titiswitch`; no JSON to validate project |
| AGP / Google Maven | **PARTIAL** | Added **Aliyun mirrors** (same coordinates) in `settings.gradle.kts` + `build.gradle.kts`; deferred **Google Services** plugin until G2 (avoids failed plugin download when JSON missing) |
| Fresh release APK | **FAILED** | `flutter build apk --release` exited **1** (task 462157); no new artifact |
| APK on disk | **STALE** | `app-release.apk` **LastWriteTime 2026-12-15** — do **not** use as 10.5 evidence |
| APK verification | **N/A** | Re-build after G2 + mirror/plugin fix |
| Android device | **BLOCKED (G1)** | `adb devices` → **empty** |

### Build command (executed)

```text
cd mobile
set PUB_HOSTED_URL=https://pub.flutter-io.cn
set FLUTTER_STORAGE_BASE_URL=https://storage.flutter-io.cn
D:\Tools\flutter\bin\flutter.bat build apk --release
```

### APK artifact

The **10.5** build command **did not succeed**. An older file may still exist at  
`mobile/build/app/outputs/flutter-apk/app-release.apk` (**2026-12-15**, pre–9.9/10.x FCM) — **invalid** for this acceptance.

**G-build:** Place `google-services.json`, enable Google Services per `FIREBASE_STAGING.md`, run `flutter build apk --release` until exit **0**, then record size + SHA-256.

Prepared install (requires **G1** — **not run**):

```text
D:\Android\Sdk\platform-tools\adb.exe install -r "d:\Peyman Project\1405\Yaser Mahdiyan - IOT\0. OPC Server\mobile\build\app\outputs\flutter-apk\app-release.apk"
```

Legacy `.phase85/phase92-apk/app-release.apk` must **not** be used as 10.5 evidence.

---

## Stage B — Hub staging preflight (no changes made)

| Check | Status | Notes |
|-------|--------|--------|
| Hub process | **PASS** | PID **27480**, health **200** |
| Command line | Inspected | `--env-file .phase85\e2e.env --dev --embedded-db .phase85\db --port 8010` |
| `HUB_DATA_KEY` in env files | **BLOCKED** | Not in `.phase85/e2e.env` |
| `HUB_FCM_SERVER_KEY` | **BLOCKED** | Not in env files; `.phase85/staging-push.env` **missing** |
| **PushRouter** on **running** process | **BLOCKED (G3)** | Started before 10.4; **restart required** to load `PushRouter` + new code |
| `sent` only when provider OK | **PASS** (code) | `status = "sent" if ok` in `push_delivery.py`; `no_provider` when no key |
| Retry / dedupe / invalid token | **PASS** (tests) | `pytest` **12/12** (mock providers) |

### Backup before G3 (documented — **not executed**)

```text
$ts = Get-Date -Format yyyyMMdd-HHmmss
Copy-Item -Recurse ".phase85\db" ".phase85\backups\db-pre-push-$ts"
Copy-Item ".phase85\e2e.env" ".phase85\backups\e2e.env.$ts" -ErrorAction SilentlyContinue
```

### Rollback after G3

1. Stop hub.  
2. Remove/rename `.phase85/staging-push.env`.  
3. Restore DB from backup if needed.  
4. Restart with **only** `.phase85\e2e.env` on port **8010**.

### Staging env merge (when **G3** approved)

Create gitignored `.phase85/staging-push.env` with `HUB_DATA_KEY` and `HUB_FCM_SERVER_KEY` (operator vault). Start:

```text
.venv\Scripts\python.exe -m backend.server --config-dir config ^
  --env-file .phase85\e2e.env ^
  --env-file .phase85\staging-push.env ^
  --dev --embedded-db .phase85\db --port 8010
```

---

## Stage C — Controlled acceptance

**Not executed.** This task did not include explicit operator approval for **G1**, **G3**, or **G4** (install, hub restart/env, one send). Per-gate independence enforced.

| Gate | Status |
|------|--------|
| **G2** Firebase JSON + FCM-enabled rebuild | **BLOCKED** |
| **G-build** FCM-ready APK | **BLOCKED** (compile-only APK exists) |
| **G1** Install | **BLOCKED** (no device) |
| **G3** Hub staging + restart | **BLOCKED** |
| **G4** One staging notification | **BLOCKED** |

### Planned first notification (when gates open)

1. **Non-destructive:** enable `telemetry_alarm` or `security` preference; publish bus event or trigger threshold / test sensor **without relay/control**.  
2. Confirm recipient user and preference **on**.  
3. After **G4**, confirm FCM HTTP success → delivery row **`sent`** (not `no_provider` / `failed`).  
4. Device: foreground, background, tap → `/hero/alarms` (or configured route).  
5. Logout → local token cleared.

| Verification | Device test |
|--------------|-------------|
| Foreground / background / tap | **NOT TESTED** |
| Token register / refresh | **NOT TESTED** |
| Logout / account switch | **NOT TESTED** |
| Mocked pytest / Flutter | **PASS** (12 + 49 automated) |

---

## Automated preflight results

| Suite | Result |
|-------|--------|
| `tests/api/test_push_tokens.py` + `test_push_router.py` | **12/12 PASS** |
| Real FCM / device | **NOT TESTED** |

---

## Operator actions to reach PASS

1. [ ] **G2** — Place staging `google-services.json`; enable Google Services in Gradle; **rebuild** APK.  
2. [ ] **G1** — Connect device; approve `adb install`.  
3. [ ] **G3** — Create `staging-push.env`; backup `.phase85/db`; restart hub.  
4. [ ] **G4** — Approve one controlled notification; verify device + delivery log `sent`.

---

## Restrictions compliance

No hub restart, env modification, secret disclosure, APK install, FCM send, relay/control, DB destructive ops, production deploy, or git mutations.

**Re-issue Phase 10.5 execution** with explicit **G1/G3/G4** (and **G2** completion) when ready.