# TiTi Relay-8: limitations, risks and findings

Severity: **H** = can damage hardware, switch a load wrongly or block a release; **M** = wrong
behaviour or a security weakness in some situations; **L** = clean-up, documentation or a
minor inefficiency. Paths are from the repository root. None of these is fixed in
this commit: the sketch is an unchanged copy of upstream. Fixes belong upstream first.

## High

### H1. The default firmware build drives SPI on the DIP-switch pins of the existing PCB

A build with `HAS_LAN 1` starts the W5500 on GPIO25
(SCK), 33 (MOSI) and 32 (CS). On PCB 14021011 these GPIOs are DIP positions AD7, AD6 and AD5,
which tie the pin straight to +3.3 V when ON (`netlist-14021011-8DO.txt`: `MCU_AD5..7`,
U6 commons on `+3.3V`, no series resistor). The SPI driver makes them outputs: a closed DIP
position shorts a driven-LOW GPIO to 3.3 V. The firmware no longer reads AD1..AD7, so an
installer has no reason to keep them OFF.

**Fix:** release separate images per PCB revision (`HAS_LAN 0` for 14021011) and print the
revision in the banner and `/api/info`. Until then: all DIP positions 1–7 OFF on old boards.
Longer term, detect the W5500 (read its version register) before configuring the pins as
outputs, or fit series resistors in the LAN revision.

### H2. The shipped 1.0.0 release is not the source, and both say "1.0.0"

`release/TiTiRelay8-1.0.0/*` was built on 2026-11-12 15:34. The LAN support (20:49 that day),
the RUN double-blink and `/local/v1/time` (2026-11-15) came later: the release image has no
`W5500` or `local/v1/time` strings. `FW_VERSION` is still `"1.0.0"`. `hubapi.cpp`
(`offerOta`) answers `installed` at once when the offered version equals the running one, so a
platform OTA can never move a 1.0.0 board to the newer 1.0.0 code. Field units and the source
cannot be told apart.

**Fix:** bump `FW_VERSION` / `FW_VER_HEX` with every functional change (1.1.0 for the LAN build).
Make `build_release.ps1` refuse a version that already has a release folder, and record the
git commit in the release (`SHA256SUMS.txt` or a `VERSION` file).

### H3. Logic regulator value: LM2596S-3.3 feeding a 5 V input

The schematic value of U11 is LM2596S-3.3. Its output (`VCC/VDD`) feeds the DevKit's VIN pin and
the AMS1117-3.3 (U13) for the RS-485 transceiver. Both need about 5 V. With a 3.3 V buck, both
3.3 V rails end up around 2.2 V, below the ESP32 brown-out threshold. Working boards therefore
probably carry a 5 V part, which means the schematic is wrong. A board assembled from the
schematic BOM would not run.

**Fix:** measure `VCC/VDD` on a built unit, then correct the value to LM2596S-5.0 in the
schematic and BOM.

### H4. Closed in software: confirm, then log

`firmware/esp32-hub/rs485.cpp` reports `done` only after a coil read matches, otherwise
`failed` / `not_executed`. A refused single-relay write (interlock, relay not fitted, full
queue) is Modbus exception 04. The local API answers `interlock` before queueing that write.
`local_log` is written from the relay loop when the coil matches the local command, not when
the command is queued. Not proven on a board.

## Medium

### M1. RS-485 front end: termination and bias on every board; MAX485 variant unreferenced

R52 (120 Ω) and R50/R51 (1 k bias) are fixed parts, so a bus with N modules has N terminators
and N bias pairs. Above two or three modules the line is overloaded. The bias resistors and the
SM712 TVS are referenced to the ADM2682E's isolated supply (`VISOOUT`, GND2). With the MAX485
variant those nets float, leaving no fail-safe bias and no TVS clamp. The MAX485ESA is specified
for 4.75–5.25 V but sits on +3.3V. There is also no GND/shield terminal for the bus.

**Fix (PCB):** solder jumpers for R52 and R50/R51. 0 Ω options that tie `VISOOUT`/GND2 to
+3.3V/GND when U8 is fitted. MAX3485/SP3485 for the non-isolated variant. A third terminal for
the bus reference.

### M2. Closed in the driver when `pulse_base` is set

`hub/drivers/modbus_tcp.py` writes holding `pulse_base + coil` with value `pulse_s * pulse_scale`
(DEVICE 8DO: base 2, scale 10) when the grant carries `pulse_s` and the connection sets
`pulse_base`. A coil write without `pulse_s` is still FC5. The product template sets both fields.

### M3. NVS partition too small for the documented limits

Minimal SPIFFS gives NVS 20 KB (5 pages, one kept free for garbage collection). The rules blob
may be 12 KB, and is written as a new copy before the old one is erased. Next to it sit the
settings blob (≈ 2.3 KB), the identity copy of a server entry and the Wi-Fi (≈ 0.5 KB), the CA
(≤ 4 KB), the label and the counters. A large rules message, or a CA plus rules, can fail to
save. `rules.cpp` checks `putBytes()` and logs when the stored length is short. The partition is not resized.

**Fix:** a custom `partitions.csv` with a 64 KB NVS, as `firmware/esp32-hub` has. This needs a
full reflash, so plan it with the LAN release. Meanwhile, check the return value and log or
report it.

### M4. Acks lost around (re)connection

`publish()` sends only while `state == UP`. The main loop sets UP after `MQTT_EVENT_CONNECTED`,
but commands arriving in between are handled on the MQTT task: their `received` ack is dropped.
`ackResult` for a command that finishes while the session is down is also dropped. The relay may
switch while the hub records `timeout`. Telemetry later shows the true value, so `confirmed`
can still follow.

**Fix:** send acks with `esp_mqtt_client_enqueue()` (stored until connected), or keep the last N
results and resend them after reconnecting.

### M5. The device secret can travel in clear text

`settings::validate` accepts `http://` for `apiUrl`, and every request carries
`Authorization: Bearer <device secret>`. A provisioning typo (`http://`) exposes the secret on
the network. OTA images are hash-checked, but the hash comes over the same channel.

**Fix, in software:** `http://` is accepted only for a literal private, loopback or link-local
address. A public host or a hostname on clear text is refused at save time. The portal itself
stays plain HTTP on the setup Wi-Fi, which still needs the config switch at power-up.

### M6. Portal defaults and backups

Default AP password `titi1234` and admin password `admin` (the portal warns, but does not
force a change). The admin password is compared with `strcmp` (not constant-time). `/api/backup`
downloads every secret in clear text, including the device secret. The portal is plain HTTP on
the soft-AP. Mitigation: the portal exists only while the config switch was ON at power-up,
which needs physical access.

**Fix, in software:** while either password is still the default, every change except replacing
both passwords is refused (`must_change`). Five wrong portal logins lock the session. The
compare does not stop at the first differing byte. `/api/backup` no longer includes passwords
or the device secret. The portal is still plain HTTP and still needs the config switch. USB
identity commands need `nonce` then `auth <password> <nonce>`; five failures lock that console.

### M7. No boot rollback after an OTA

`Update.end(true)` + restart, without the bootloader's app rollback. A new image that crashes
at start keeps crashing. Safe mode only keeps the outputs OFF. The `failed` report happens
only when the new image runs well enough to connect.

**Fix:** enable `CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE` (needs a custom build or PlatformIO),
and mark the app valid after the first stable minute with a platform connection.

### M8. Local commands and rule actions are logged as done

A refused local command is not logged. `local_log` is written when the coil matches.

### M9. Closed: `hub-provision --wifi`

`hub-provision --mode wifi` requires `--wifi SSID`. It sends `wifi <ssid> [pass]` before `save`.
`--mode lan` sends `net lan` and is refused by a `HAS_LAN 0` image (`refused: no lan`). The
console command `net lan|wifi` is in the relay firmware.

### M10. Offline `interval` rules drift around midnight

`rules.cpp` fires `interval` rules when `minute_of_day % every_min == 0`. An interval that does
not divide 1440 (for example 7 or 25 minutes) has a short step at midnight. The server
(`backend/automations.py`, `minute += every_min` from 00:00 each day) uses the same grid, so
both sides agree. This is a limitation of the rule model, not a mismatch. Document it in the
automation builder.

## Low

- **L1.** Channel 3–8 relays have resistor-style designators (`R134, R4, R6, R8, R10, R12`).
  Rename them `K3..K8` in the schematic so the BOM does not mix relays with resistors.
- **L2.** Channels differ (1–2: G2R SPDT 10 A, 3–8: G6D SPST-NO 5 A), but the product template
  and the portal show them all the same. Add the rating to the template's `description` and to
  the panel label.
- **L3.** `data/index.html` hint texts show a real public server address (`45.143.255.119`) as
  the example for `apiUrl` and the server host. Replace it with `hub.example.com`.
- **L4.** `relays.cpp`: a `forced` bit stays set when the relay is already at its target, so the
  next ordinary command on that relay skips the minimum interval once. Clear `forced` for
  relays whose target equals their state at the end of `apply()`.
- **L5.** Modbus FC16: registers before an invalid one are already written when exception 03 is
  returned (not atomic). Validate the whole block first.
- **L6.** The central hub's RS-485 path supports neither `identify` (holding 1 = 2) nor
  `uptime_s` (input 4..5), and assumes 9600 8N1 and start addresses 0.
- **L7.** Telemetry carries no RSSI, heap, reset reason or safe-mode flag. The hub sees a
  restart only as an `uptime_s` drop. Add them as hidden tags (template + firmware together).
- **L8.** No contact feedback and no +VREL monitoring: a welded contact or a lost 24 V is
  invisible. A divider from +VREL to GPIO36 (free on the relay module) would cover the supply.
  GPIO39 is the config switch.
- **L9.** `GET /local/v1/info` answers without authentication (device id and firmware). This is
  by design for discovery. Document it in the security assessment.
- **L10.** The sketch in this repository is a copy (README, "Upstream"). A change made only here
  or only upstream makes them drift. Compare the commit in `README.md` when touching either.
- **L11.** Closed. The flashing guide names the config switch as GPIO39 and the W5500 reset as
  GPIO26. Relay 8 stays on GPIO12. On rev 14021011 the same switch was DIP position 8 (GPIO26);
  that board is built with `HAS_LAN 0`.

## Verified to be fine

- Modbus CRC, framing by length plus silence, broadcast and exception handling match the hub's
  master (`firmware/esp32-hub/rs485.cpp`) byte for byte (`tests/platform/test_titi_relay8_sim.py`).
- The template's `modbus_rtu` binding matches the default map, word order included
  (`tests/drivers/test_titi_relay8_rtu.py`).
- The hub endpoints the module calls exist: `GET /ingest/v1/devices/{id}/config`
  (`backend/api/local.py`), `/rules` (`backend/api/home.py`), `/firmware/{release_id}`
  (`backend/api/versions.py`). The rules' holidays are Gregorian `YYYY-MM-DD`, as `rules.cpp`
  expects.
- The console protocol matches `hub/provision.py` (answers prefixed `> `, `device id "…"` and
  `secret set` in `show`).
- The reconnect delays match the platform contract (`simulators/native_device.py`).
- `qr.js` equals the hub's `maker/js/qr.js` apart from its header comment.
