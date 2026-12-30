# Autonomous release run — 2026-12-20

| Field | Value |
|-------|--------|
| Git branch | `platform` |
| Git commit | `efa8873` |
| Hub package version | `0.6.0` |
| Host OS | Windows 10 |
| D: free space (start) | ~170 GB |

## Environment policy

- Tool junctions under `D:\IOT_HERO_TOOLS\` → existing `D:\Tools\*` and `D:\Android\Sdk` (reuse, no duplicate SDK install).
- Build caches: `D:\IOT_HERO_TOOLS\pub-cache`, `gradle-cache`, logs under `logs\`.

## Software verification (this run)

| Gate | Result | Evidence |
|------|--------|----------|
| `scripts/check.py --quick --offline` | **PASS** | 872 passed, 2 skipped — `D:\IOT_HERO_TOOLS\logs\check-quick-20261220.log` |
| Frontend static tests | **PASS** | 59 passed |
| Flutter unit tests | **PASS** | 49 passed |
| ESP32 hub (PIO `hub`) | **PASS** | Flash 86.3% — bins in `RELEASE/firmware/esp32-hub/` |
| TiTiRelay8 release | **PASS** | `TiTiRelay8-1.1.0` Arduino CLI package |
| TiTiInput8 release | **PASS** | `TiTiInput8-1.1.0` Arduino CLI package |
| Windows offline bundle | **PASS** | `iot-data-hub-0.6.0-windows.zip` (24.3 MB) |
| Flutter release APK | **BLOCKED (G-build)** | Gradle: `storage.googleapis.com` **403**, `storage.flutter-io.cn` **522** on Flutter engine `1.0.0-371f77202a…`; only **STALE** APK from 2026-12-15 packaged (debug-signed) |
| Hub API + `release-smoke` | **PASS** | `GET /api/health` → `status:ok`, version `0.6.0`, database true — `D:\IOT_HERO_TOOLS\simulators\release-smoke` (first `hub-sim` + start ~55 min; shell exit `-1` from process stop, not API failure) |
| Hub API + legacy `.sim/db` | **FAIL** (env) | Stale embedded PG — `hub-api-sim-smoke.log.err`; not reset in this run |
| iOS IPA | **BLOCKED** | `RELEASE/ios/IOS_BUILD_ON_MAC.md` |

## Simulation scope

- Automated pytest and simulators per `check.py` (no physical devices).
- Full stack browser SAT not re-run in this session (see `docs/release/WEB_BROWSER_SAT_REPORT.md`).
- No production MQTT, FCM, or customer notifications sent.

## Remaining external gates (unchanged)

- G1 physical Android install SAT
- G2 `google-services.json`
- G3 staging push secrets + hub restart
- G4 live FCM delivery
- Production signing keystore for Play Store
- macOS/Xcode for IPA

See `RELEASE_INVENTORY.md` for artifact checksums and paths.