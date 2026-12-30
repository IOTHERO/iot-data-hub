# Android APK (this folder)

| File | Meaning |
|------|---------|
| `titiswitch-STALE-20261215-debug-signed.apk` | Last successful local APK on disk (**2026-12-15**). **Not** built from commit `efa8873` (2026-12-20). Debug-signed. |

**Fresh release build on this Windows host:** **BLOCKED** (G-build) — Gradle cannot download Flutter engine artifacts (`io.flutter:*_release:1.0.0-371f77202a…`):

- `storage.googleapis.com/download.flutter.io` → **403**
- `storage.flutter-io.cn/download.flutter.io` → **522**

**Recovery:** run GitHub Actions workflow **`mobile`** on branch `platform` and download artifact `titiswitch-flutter-apk`, or build on a host with access to Google Flutter CDN (VPN).

Unit tests on current tree: **49/49 PASS** (`flutter test`).