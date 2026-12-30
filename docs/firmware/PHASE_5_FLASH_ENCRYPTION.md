# Flash encryption and secure boot

Date: 2026-12-15. No eFuse was burned. No board was flashed.

## What the chips can do

The classic ESP32 can encrypt flash and can require a signed boot image. Both are permanent once
the matching eFuses are burned. USB provisioning of a fresh board would then need the encryption
key, and a bad OTA image that the bootloader rejects cannot be recovered by the tools this
repository uses today.

The bootloader package already has `CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE`. A deliberately bad
image was not booted, so rollback is not a demonstrated recovery path. Burning flash encryption
or secure boot on top of that is not done.

## What the software does instead

| Protection | Where | Limit |
|---|---|---|
| Device secret is not sent to a public host without TLS | `settings::validate` on both modules, `cloud.tls` on the hub, `hub-provision` | A private IP on clear text is still allowed, because the building hub is on the LAN. GSM data is plain MQTT, so a public broker cannot be saved for that path. |
| Portal passwords | Constant-time compare. While `admin` or `titi1234` is still set, other portal changes return `must_change`. | The portal is still HTTP on the setup Wi-Fi. Opening it needs the config switch at power-up. |
| Backup | Module and hub backups omit passwords and device secrets | A backup cannot recreate a secret that was never exported. Production still holds the credential. |
| USB identity | `id`, `secret`, `qr`, `serial`, `fwkey`, `factory`, `wipe` need `nonce` then `auth <admin password> <nonce>` | The nonce is single use. Five failures lock the console (60 s on the device; the factory simulator stays locked for that object). `show` and `led` stay open. Someone with the flash chip can still read NVS. esptool can still overwrite flash because secure boot is not burned. |
| Firmware signature | Ed25519 over the SHA-256 digest (`sig` on the offer). A missing or short `fwPub` returns `no_key` and the image is refused | Portal upload of an application image is refused (`signature` when a key is pinned, otherwise `no_key`). A `?fs=1` filesystem image is still accepted. The previous permissive firmware can install this image once; after that, OTA needs a stored key. The full-image signature on the server is unchanged. |

## How to pin a key later

1. Keep `HUB_FIRMWARE_SIGNING_KEY` (Ed25519 private key) on the server. Releases then carry `sig`.
2. Put the matching 32-byte public key, as 64 hex characters, on the device: hub field `fwPub`, or
   module `POST /api/fwkey` / console `fwkey` after `auth`. `hub-provision` sends `fwkey` when
   `HUB_FIRMWARE_PUBLIC_KEY` is set. Without that key the line still finishes, and the board
   refuses every later OTA until a key is stored.
3. Do not enable `CONFIG_SECURE_FLASH_ENC_ENABLED` or secure-boot eFuses in a build that will be
   flashed, until a separate approval and a proven rollback.
