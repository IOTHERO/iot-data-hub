# iOS release build (BLOCKED on Windows)

**Status:** BLOCKED until a supported Mac with Xcode performs the build.  
**Project:** `mobile/` (Flutter 3.50.0 local / 3.47.x CI pin).

## Prerequisites (Mac only)

1. Install Xcode from the App Store and open it once to accept the license.
2. Install CocoaPods: `sudo gem install cocoapods` (or Homebrew `brew install cocoapods`).
3. Install Flutter stable (match `mobile/README.md` or CI pin in `.github/workflows/mobile.yml`).
4. Apple Developer account: certificates, App ID, provisioning profile for bundle id `ir.titiswitch.titiswitch` (verify in `mobile/ios/Runner.xcodeproj`).

## Commands (on Mac, from repository root)

```bash
cd mobile
flutter pub get
flutter analyze
flutter test
cd ios && pod install && cd ..
flutter build ipa --release
```

Output: `build/ios/ipa/*.ipa` (upload via Xcode Organizer or `xcrun altool` / App Store Connect API).

## Signing

- Open `ios/Runner.xcworkspace` in Xcode → **Signing & Capabilities** → select Team, enable **Automatically manage signing** or map manual profiles.
- Push notifications: enable **Push Notifications** capability; upload APNs key/cert in Apple Developer; configure Firebase iOS app (`GoogleService-Info.plist`) per `docs/mobile/FIREBASE_STAGING.md`.

## What was validated on Windows (this release run)

- `mobile/pubspec.yaml` / `pubspec.lock` present and resolved via mirror where needed.
- `mobile/ios/` project tree present (not compiled).
- Flutter unit tests: **49/49 PASS** (host-side, not device).

## Deliverable

Copy the signed IPA to:

- `D:\IOT_HERO_RELEASE\ios\`
- `help and test/RELEASE/ios/`

Record SHA-256 in `RELEASE_INVENTORY.md`.