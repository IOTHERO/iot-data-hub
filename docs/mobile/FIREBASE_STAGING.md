# Firebase staging (Android push)

Staging credentials are **never** committed. Production Firebase must not be reused for SAT without an explicit decision.

## Android app identity

| Field | Value |
|-------|--------|
| `applicationId` | `ir.titiswitch.titiswitch` |
| Config file | `mobile/android/app/google-services.json` (gitignored) |
| Template | `mobile/android/app/google-services.json.example` |

## Operator steps

1. In the **staging** Firebase project, register an Android app with package name `ir.titiswitch.titiswitch`.
2. Download `google-services.json` from the console and copy it to `mobile/android/app/google-services.json`.
3. Ensure the legacy **server key** (or HTTP v1 service account planned separately) is available for the hub as `HUB_FCM_SERVER_KEY` — env only, not in the repo.
4. Add to `mobile/android/settings.gradle.kts` plugins block:  
   `id("com.google.gms.google-services") version "4.4.2" apply false`  
   and uncomment the apply block at the end of `android/app/build.gradle.kts`.
5. Build: `flutter pub get` then `flutter build apk --release`. If Google Maven is unreachable, the repo already lists Aliyun mirrors (same artifact coordinates).
6. Hub must run with `HUB_DATA_KEY` and `HUB_FCM_SERVER_KEY` loaded (requires authorized process restart).

## iOS

`GoogleService-Info.plist` is not wired in this phase. FCM bootstrap runs on iOS when Firebase is added later.

## Acceptance gates (G1–G5)

| Gate | Requirement |
|------|-------------|
| **G-build** | Fresh `flutter build apk --release` (exit 0) or CI artifact `titiswitch-flutter-apk`; record SHA-256 — not the 2026-12-15 on-disk APK |
| **G1** | USB device; `D:\Android\Sdk\platform-tools\adb.exe devices`; authorized `adb install` |
| **G2** | This file’s steps 1–4 (`google-services.json` + Gradle plugin) |
| **G3** | `.phase85/staging-push.env` (`HUB_DATA_KEY`, `HUB_FCM_SERVER_KEY`); DB backup; authorized hub restart |
| **G4** | One approved staging notification; delivery log status **`sent`** |
| **G5** | GitHub Actions **mobile** workflow success on pushed tree (see `docs/release/ANDROID_RELEASE_AND_FCM_READINESS_REPORT.md`) |

If local build fails with Flutter engine **403/522**, use CI or VPN to reach `download.flutter.io` — see the same report.

## Verification

Real device acceptance requires authorized `adb install`, login, token visible under Me → push settings (device list metadata), and one approved staging send logged as `sent` in delivery history.