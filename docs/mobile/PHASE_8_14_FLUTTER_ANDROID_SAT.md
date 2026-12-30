# Phase 8.14 — Flutter/Android manual SAT (prepared, not executed)

**Prerequisites (when environment is ready):**

| Item | This workstation |
|------|------------------|
| Flutter SDK | `D:\Tools\flutter` (see `mobile/android/local.properties`) |
| Android SDK | `D:\Android\Sdk` (`ANDROID_HOME` / `ANDROID_SDK_ROOT`) |
| `adb` | `D:\Android\Sdk\platform-tools\adb.exe` |
| Device/emulator | **None** (`adb devices` empty) |

**When `flutter pub get` succeeds (pub.dev reachable):**

```powershell
cd mobile
$env:PATH = "D:\Tools\flutter\bin;" + $env:PATH
flutter pub get
flutter analyze
flutter test
flutter build apk --debug
```

**Install on authorized test device:**

```powershell
& "$env:ANDROID_HOME\platform-tools\adb.exe" install -r build\app\outputs\flutter-apk\app-debug.apk
```

Point the app at `http://127.0.0.1:8010` (or plant URL) and execute the hero checklist in `PHASE_8_8_ACCEPTANCE_REPORT.md` §4 (F1–F6).

**Hub account:** use disposable customer account on the same hub as Web SAT.

*Prepared in Phase 8.14; manual rows remain NOT TESTED until device + pub get succeed.*