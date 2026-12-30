# RELEASE_INVENTORY.md

Generated: 2026-12-20T13:16:37.0747898+03:30
Git: platform @ efa8873
Hub version: 0.6.0

## Development tools (reuse / junctions)

| Tool | Version | Install path |
|------|---------|--------------|
| Python (venv) | Python 3.12.10 | .\.venv |
| Flutter | Flutter 3.50.0 • channel stable • https://github.com/flutter/flutter.git | D:\IOT_HERO_TOOLS\flutter |
| Android SDK | cmdline+platforms (existing) | D:\IOT_HERO_TOOLS\android-sdk |
| JDK | openjdk version "17.0.13" 2024-10-15 LTS | D:\IOT_HERO_TOOLS\java |
| Node.js | v26.13.1 | D:\IOT_HERO_TOOLS\nodejs |
| PlatformIO | PlatformIO Core, version 6.2.0 | C:\Users\Parisa\AppData\Local\Programs\Python\Python312\Scripts |
| Arduino CLI | C:\Users\Parisa\AppData\Local\Programs\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe | bundled with Arduino IDE |


## Deliverables

| Category | Path | Size (bytes) | SHA-256 | Build status | Test status |
|----------|------|--------------|---------|--------------|-------------|
| android | `android\titiswitch-STALE-20261215-debug-signed.apk` | 76250750 | `C1D3A3E486765F22C0803BA518FE4D05CC43853EA01785388634D40D632FF6E1` | STALE / G-build BLOCKED | flutter test 49 pass |
| backend | `backend\iot-data-hub-0.6.0-windows.zip` | 25509464 | `F5A3220C69E8088AA9F0539AD5438FF0EE84F719630A75A1212091FA11AA6835` | PASS | bundle script PASS |
| backend | `backend\iot-data-hub-0.6.0-windows.zip.sha256` | 98 | `F208687A791228A3F99AE98A2CDA9A7CBC3F1EF4B8ED09712DC5249B73E3DE30` | PASS | bundle script PASS |
| firmware | `firmware\esp32-hub\firmware.bin` | 1560256 | `DB0CC54454A82C5039FEAB7C446FA295E780FA90967EB6D9B3A9BABD1944F7E7` | PASS | PIO/Arduino build PASS |
| firmware | `firmware\esp32-hub\firmware.elf` | 22053700 | `DE04A1F6C5B34444A115B166861B61C87CC6B3B0C5486CE09FC40F81A65445A0` | PASS | PIO/Arduino build PASS |
| firmware | `firmware\esp32-hub\firmware.factory.bin` | 1691328 | `B2AF0ABAA92A2C5900F9ED1C45989A3CEA4A52AED44BA474931BD45A09A59DCF` | PASS | PIO/Arduino build PASS |
| firmware | `firmware\TiTiInput8-1.1.0\esptool.exe` | 14254824 | `C674F46A5D7DC2AD70A0D306A7A4B6B5F8B014B4089C6B46D33F75DEF48AE514` | PASS | PIO/Arduino build PASS |
| firmware | `firmware\TiTiInput8-1.1.0\flash.bat` | 618 | `952CF9B5D742B6423EB15B06BE11051B1194BD493A4FC98FDC7055C4F4DB83A5` | PASS | PIO/Arduino build PASS |
| firmware | `firmware\TiTiInput8-1.1.0\flash-firmware.bat` | 655 | `2E07069F3D2B31718759AE8989DB6DB2C98685414AE16ABA57ECB15FA74392B0` | PASS | PIO/Arduino build PASS |
| firmware | `firmware\TiTiInput8-1.1.0\flash-web.bat` | 570 | `D47E5C22433D11AE2E6DBFECE29C2AD9A6C80DB55533670E94DF9A803459AE7C` | PASS | PIO/Arduino build PASS |
| firmware | `firmware\TiTiInput8-1.1.0\product-template.json` | 9171 | `A8219C7C0BDA6CF545A90ABAC335CCF06B500C34F137EA0EF91CA66BD7FA19E4` | PASS | PIO/Arduino build PASS |
| firmware | `firmware\TiTiInput8-1.1.0\README-fa.md` | 2741 | `A270026E3A59FA70F98689D95062E115B241887F5B9184CE6CE8A34A796F4340` | PASS | PIO/Arduino build PASS |
| firmware | `firmware\TiTiInput8-1.1.0\SHA256SUMS.txt` | 282 | `CD89B54FF3DCB4E0C3E4DE2EC8BA7E257F5A6E8D0D718437119B68EF9EA63399` | PASS | PIO/Arduino build PASS |
| firmware | `firmware\TiTiInput8-1.1.0\TiTiInput8-1.1.0-full.bin` | 4128768 | `9AE2B997C5F4692694815F34F22D818DD04F525E276423559523E21491A9723C` | PASS | PIO/Arduino build PASS |
| firmware | `firmware\TiTiInput8-1.1.0\TiTiInput8-1.1.0-littlefs.bin` | 131072 | `1F52EBA289C21C05E6BE90CFD588C722E5894B8E7AF5B87C7C8F9173BA5F29C9` | PASS | PIO/Arduino build PASS |
| firmware | `firmware\TiTiInput8-1.1.0\TiTiInput8-1.1.0-ota.bin` | 1501344 | `9B438FB1F76DD33AB3072CC7858CB7C70A667AEF36F8CCB00E0C15519F66B119` | PASS | PIO/Arduino build PASS |
| firmware | `firmware\TiTiRelay8-1.1.0\esptool.exe` | 14254824 | `C674F46A5D7DC2AD70A0D306A7A4B6B5F8B014B4089C6B46D33F75DEF48AE514` | PASS | PIO/Arduino build PASS |
| firmware | `firmware\TiTiRelay8-1.1.0\flash.bat` | 618 | `59835C9C34DC57A13CE791D04EFB949940F1AAB359AF4139E30075CDC094B696` | PASS | PIO/Arduino build PASS |
| firmware | `firmware\TiTiRelay8-1.1.0\flash-firmware.bat` | 655 | `ED4D4CBAA15D5097DBE073A4257AEF80CFE51A3FEB534D511427925D99B042E6` | PASS | PIO/Arduino build PASS |
| firmware | `firmware\TiTiRelay8-1.1.0\flash-web.bat` | 570 | `3DF7CF7EA2585775F6B74EAB922C3AF30254D4A40490650C49D7DC37A38C91C5` | PASS | PIO/Arduino build PASS |
| firmware | `firmware\TiTiRelay8-1.1.0\product-template.json` | 7510 | `ABEB6311535B2DA4E920D8B9754A9864D75F4A882C0EADF4BD2F03723EC6E60F` | PASS | PIO/Arduino build PASS |
| firmware | `firmware\TiTiRelay8-1.1.0\README-fa.md` | 2784 | `328DBDD3A316B1B3785E7E535912BD9F480263D0420FFBF9CBE5AACC448C6565` | PASS | PIO/Arduino build PASS |
| firmware | `firmware\TiTiRelay8-1.1.0\SHA256SUMS.txt` | 282 | `F7EE3EADD72175C70D5FDCD66C2C232BAABFE4F0D64DC93E5BE334613BDDDC8C` | PASS | PIO/Arduino build PASS |
| firmware | `firmware\TiTiRelay8-1.1.0\TiTiRelay8-1.1.0-full.bin` | 4128768 | `DE2BE04706A19F624A58CC9F227DAB767B0913739A5D31C1573FA25F4F37FF5F` | PASS | PIO/Arduino build PASS |
| firmware | `firmware\TiTiRelay8-1.1.0\TiTiRelay8-1.1.0-littlefs.bin` | 131072 | `5FCE4E2F5E187183F83741EAB6F60BCC1763FB21386F14580CDC0F1890259A50` | PASS | PIO/Arduino build PASS |
| firmware | `firmware\TiTiRelay8-1.1.0\TiTiRelay8-1.1.0-ota.bin` | 1511056 | `995CA09E0330E201D30674930225625C2F4BB3567971D3C8652ADA3DCF443E21` | PASS | PIO/Arduino build PASS |
| web | `web\customer-web-efa8873.zip` | 244933 | `EF45F2A3C6F78FEEFEF4337B1C25516801485D49C24651D4977B1B49C5339A65` | PASS | — |


## Remaining requirements

- Fresh **release APK** at commit `efa8873`: blocked by Flutter engine Maven **403** (Google) / **522** (CN mirror) — use **GitHub Actions mobile workflow** or VPN.
- **iOS IPA**: macOS/Xcode — see `ios/IOS_BUILD_ON_MAC.md`.
- **FCM / device SAT**: G2–G4 (no `google-services.json`, no device).
- **Production** signing keystore and deploy: operator authorization.
- **Physical** HIL / OTA: hardware deferred register.

