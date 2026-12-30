# TiTi Relay-8: firmware and software analysis

Sketch: `firmware/TiTiRelay8/` (Arduino, ESP32 core 3.x, upstream commit `fc2fc3b`). About 4,200 lines
of C++ in 12 files, plus a single-page web UI (`data/index.html`, 891 lines) served from LittleFS.
Comments are in Persian. Identifiers, log lines and the README are in English.

## 1. Toolchain and footprint

| Item | Value |
|---|---|
| Board | ESP32 Dev Module (`esp32:esp32:esp32`), arduino-esp32 **3.3.10** (`build.options.json`) |
| Partition scheme | **Minimal SPIFFS**: `nvs` 20 KB @0x9000, `otadata` 8 KB, `app0`/`app1` 1.875 MB each @0x10000 / 0x1F0000, `spiffs` (LittleFS) 128 KB @0x3D0000, `coredump` 64 KB @0x3F0000 |
| Image | 1,475,184 bytes (≈ 75 % of an app slot) |
| Libraries | ArduinoJson 7, ESP Async WebServer 3.x, Async TCP 3.x. MQTT is ESP-IDF `esp-mqtt` (`mqtt_client.h`), HTTP is `esp_http_client`, crypto is mbedTLS, Ethernet is the core's `ETH.h` (W5500 over SPI) |
| Flash layout of a release | `full.bin` @0x0 (bootloader 0x1000, partitions 0x8000, boot_app0 0xE000, app 0x10000, LittleFS 0x3D0000), `ota.bin`, `littlefs.bin` |
| Build | Arduino IDE 2 / arduino-cli. `sketch.json` and `sketch.yaml` select `PartitionScheme=min_spiffs`. With the default scheme the sketch does not fit (112 %) |
| Release | `tools/build_release.ps1`: compile, gzip `data/` (`*.html/js/css` → `*.gz`), add `/ca.pem` from `certs/ca.crt` (refuses private keys and files > 3,900 bytes), build LittleFS with `mklittlefs` and **check that every file is in the image** (mklittlefs exits 0 even when the partition is full), `esptool merge-bin`, the flash scripts, `SHA256SUMS.txt` |

## 2. Source map

| File | Lines | Namespace | Responsibility |
|---|---|---|---|
| `config.h` | 362 | – | every pin, timing, limit and default. `struct Settings` (append-only) |
| `core.h` | 278 | – | the interfaces between the parts (light header, only `Arduino.h`) |
| `TiTiRelay8.ino` | 671 | `logx`, `health`, `inputs`, `leds`, `console`, main | serial log ring, watchdog and safe mode, config switch, LEDs, production console, `setup()` / `loop()`, link-loss action, fault reasons |
| `settings.cpp` | 411 | `settings` | defaults, validation, versioned NVS blob, identity backup, factory reset, label, CA |
| `relays.cpp` | 310 | `relays` | the only path to the outputs: queue, interlock, minimum interval, stagger, pulses, persistence, counters, command results |
| `net.cpp` | 245 | `net` | W5500 Ethernet, Wi-Fi station with a backup network and back-off, automatic LAN/Wi-Fi choice, NTP |
| `cloud.cpp` | 577 | `cloud` | MQTT client (platform contract or generic), up to 4 servers with failover, telemetry, commands and acks, duplicate suppression |
| `hubapi.cpp` | 243 | `hubapi` | HTTPS to the hub with the device secret: local key, offline rules, firmware download and install (worker task) |
| `local.cpp` | 367 | `local` | signed local API on port 8080, mDNS `_titiswitch._tcp`, local log |
| `rules.cpp` | 332 | `rules` | offline rules with the Jalali calendar and holidays. Clock from the server / hub / phone |
| `modbus.cpp` | 393 | `modbus` | Modbus RTU slave (own task) with configurable table bases |
| `portal.cpp` | 704 | `portal` | config portal: soft-AP, captive DNS, login, REST + WebSocket, OTA upload, backup / restore |

## 3. Run modes

The mode is fixed at power-up and changes only by restarting:

```
power-up ─► logx, leds, health (watchdog, reset reason, safe-mode counter), inputs (9-vote read)
         ─► settings::load() ─► relays::begin(safeMode, configMode) ─► local::begin, rules::begin
             │
             ├─ config switch ON at boot, or mode = UNSET ──► RUN_PORTAL
             │     soft-AP "TiTi-R8-XXXX" (WPA2, default titi1234), 192.168.1.100, captive DNS,
             │     portal on :80. All outputs OFF, nothing persisted. Wi-Fi station and MQTT only
             │     for the "Test" buttons. Factory gesture: switch toggled 5× in 15 s.
             │
             ├─ mode = WIFI ("network") ──► RUN_WIFI
             │     net (LAN and/or Wi-Fi) + hubapi worker + cloud (MQTT) + local API + offline
             │     rules + link-loss + pairing (switch held ON 3 s) + LEDs
             │
             └─ mode = RS485 ──► RUN_RS485
                   Modbus RTU slave task + link-loss + LEDs. No Wi-Fi at all, so no OTA,
                   local control or offline rules in this mode.
```

## 4. Tasks and concurrency

| Task | Core / priority | Work |
|---|---|---|
| Arduino `loop()` | 1 / 1 | every 2 ms: `health::feed`, `inputs`, `relays::loop` (**the only place that drives the GPIOs**), LEDs, log flush, console, then the mode's loop |
| `modbus` | 1 / 3, 4 KB stack, watched by the task watchdog | polls UART2 every 1 ms tick, frames by expected length or t3.5 silence, answers |
| esp-mqtt task | IDF default, 6 KB stack | MQTT events: parses commands and **posts** them to the relay queue, sends `received` acks, hands `rules` / `config` / `ota` to their parts |
| `hubapi` | 0 / 1, 8 KB | HTTP jobs from a queue: fetch config + rules, OTA download / install |
| AsyncTCP | IDF | portal and local API handlers (post relay commands, read state) |

Shared state is protected by small mechanisms: a FreeRTOS queue for relay commands (24 deep, 16
handled per loop pass), a mutex for the log ring, a critical section for the seen-command table
and the local key, a mutex for the rules document and the OTA offer. `relays::state()` is a
`volatile uint8_t` read without locks (single byte, atomic).

## 5. Relay engine (`relays.cpp`)

Every source (web portal, MQTT, Modbus, local API, offline rule, link-loss, boot) builds a `Cmd`
(`OP_SET` / `OP_MASK` / `OP_ALL_OFF`, relay, value, mask, pulse, source, force, command id) and
calls `post()`. The main loop:

1. **handle** (up to 16 commands): only changes the *target* `want`.
   - `OP_SET` on a relay that is not fitted fails with `not_fitted`. An ON whose interlock partner
     is on, or targeted on, fails with `interlock`. A pending command on the same relay is
     reported `superseded`. A pulse sets `pulseUntil`.
   - `OP_MASK` keeps only fitted relays. If both partners of a pair are asked ON, **both stay
     off**. It cancels pulses.
   - `OP_ALL_OFF` clears everything. `force` (link-loss, boot) skips the minimum interval.
2. **pulse expiry**: a pulsing relay that is on and past its time gets target OFF.
3. **apply**: first every OFF that is due (respecting `minIntervalMs` per relay unless forced),
   then ON transitions **one coil per `staggerMs`** (inrush). An ON waits while its interlock
   partner is still closed. So "break before make" is guaranteed inside the module.
4. **report**: a pending command whose relay reached its target is reported `done` through
   `onResult` (→ `cloud::ackResult`, the MQTT `ack`).
5. **persist**: the relay state is written to NVS (`rt/st`) only after it has held 3 s and at
   most every 10 s. A pulsing relay is saved as OFF. ON counters (`rt/cyc`) are saved every 10
   minutes and before a planned restart.

Power-up: each relay follows its `powerOn` setting (restore / OFF / ON). Safe mode and portal
mode start all OFF. The boot mask is applied through the same stagger.

Defaults: minimum interval 100 ms, stagger 30 ms, no interlocks, all relays "restore".

## 6. Data flow

```
             ┌────────── MQTT cmd (esp-mqtt task) ──────────┐
             │  Modbus FC5/6/15/16 (modbus task)            │
 sources ────┤  local API /local/v1/command (AsyncTCP)      ├──► relays::post() ─► queue
             │  portal /api/relay, walk test (AsyncTCP)     │
             │  offline rule, link-loss (main loop)         │
             └──────────────────────────────────────────────┘
                                                                     │ main loop, 2 ms
                                                                     ▼
                              GPIO ◄── apply() ◄── handle() ◄── queue
                                │
             state() ───────────┼──► telemetry (on change ≥ 250 ms apart, else every telemetryS)
                                ├──► Modbus coils / registers (read by the master)
                                ├──► portal WebSocket (every 400 ms or on change)
                                └──► local API /state, rules conditions
 command results (id) ──► cloud::ackResult ──► d/<id>/ack done | failed
 local switches / rule actions ──► local::log ──► d/<id>/local_log (when connected)
```

## 7. Persistent storage (NVS, 20 KB partition)

| Namespace / key | Content | Written |
|---|---|---|
| `cfg/s` | `Settings` blob, versioned (`version` = 4), ≈ 2.3 KB | on save (portal, console, restore) |
| `cfg/ca` | custom CA PEM (≤ 4,000 bytes) | portal |
| `ident/id, api, srv, mode, net` | backup of the production identity, the platform server entry, the link mode and the main Wi-Fi | with every settings save |
| `rt/st`, `rt/cyc` | relay state byte, 8 × uint32 ON counters | throttled (§5) |
| `hl/boots`, `hl/bad` | boot counter, consecutive abnormal resets | every boot, and once stable |
| `loc/key, ver, port` | local-control key (32 bytes), version, port | when the hub sends a new key |
| `rules/j` | the last rules message (≤ 12 KB JSON) | when a new version arrives |
| `ota/job, ver` | the pending OTA job, reported after the restart | before restarting into new firmware |
| `label/qr, sn` | the product label (QR link ≤ 200, serial ≤ 40) | console / portal |

**Update safety.** New `Settings` fields are only appended. `load()` copies only the fields of the
stored version over defaults (`SIZE_V2`, `SIZE_V3`), so padding never leaks into new fields. A
newer blob than the firmware knows is not read. If the blob is unreadable, the identity, link
mode and Wi-Fi come back from `ident/*`.

**Factory reset** (portal or the switch gesture) clears `cfg` (keeps the CA), `rt`, `loc`,
`rules`, `ota`, and the customer's link and Wi-Fi in `ident`. It **keeps** the production
identity and the label. The console's `factory yes` / `wipe yes` clears everything.

The 20 KB NVS of the Minimal SPIFFS scheme is tight for a 12 KB rules blob plus the rest (issue M3).

## 8. Health and safety behaviour

- **Task watchdog**, 8 s, on the main loop and the Modbus task (panic → reset).
- **Safe mode**: 3 abnormal resets in a row (panic, interrupt/task watchdog, brown-out). Outputs
  start OFF. The counter clears after 60 s of stable running.
- **Low heap**: below 16 KB → fault LED. Below 16 KB for 30 s → a controlled restart, which
  saves the relay state first.
- **Link loss** (`linkTimeoutS`, 0 = off): no MQTT session (network mode) or no valid Modbus
  frame for this slave (RS-485 mode) for N seconds → once: all OFF, or the preset mask (forced,
  skipping the minimum interval). Re-armed when the link returns. In RS-485 mode a module that
  never heard a frame counts from power-up.
- **Expired commands** (`expires_at`, once the clock is valid) are refused. A redelivered
  `command_id` (24 remembered) is answered with its last status, not executed again.
- **Fault reasons** for RUN (~5 Hz): safe mode, low memory, Modbus address 0, no server
  configured. A reachable server that is down shows as healthy with ~1 Hz (no link), not fault.

## 9. Network and time (`net.cpp`)

- Network mode `auto` (default): W5500 if a cable gives an address, else Wi-Fi after an 8 s wait.
  It switches when the cable comes or goes, and turns the Wi-Fi station off while the LAN is up.
  The `wifi` and `lan` modes stay on one interface. Static IP applies to whichever interface
  is active.
- Wi-Fi: main and backup SSID, alternating after each failure. Back-off 5, 10, 20 … up to 60 s,
  plus 0–2 s of jitter. Power save off.
- Clock: SNTP with the configured server plus `pool.ntp.org` and `time.google.com` as
  fallbacks. Otherwise from the rules' `server_time` (only while no clock is set). Otherwise from
  the central hub's `config {"type":"time"}` (sets the clock if it is more than 5 s off). Otherwise
  from the phone's signed `/local/v1/time` (only while no clock is set). "Valid" means
  `time > 2023-11-14`.

## 10. MQTT client (`cloud.cpp`)

- Up to 4 server slots. The cloud address stays on the module. While a hub answers mDNS on this
  LAN (`_titihub._tcp`) and the module has not been told to ignore it, that hub is the only MQTT
  uplink: a failed attempt retries the hub, and a live cloud session is closed so the module can
  use the hub. The cloud server is used when the hub has been unseen for 90 s, when the hub
  refuses the module's login (the hub is tried again after 2 min), or when the portal's advanced
  "ignore hub" preference is on. A cloud session that held for ≥ 60 s retries that same server
  first. Internet loss alone does not move the module off a live hub.
- Retry delays follow the hub contract (`simulators/native_device.py: reconnect_delay`): first
  0–10 s at random, then 10, 20, 40 … s up to 300 s, ±20 %.
- Per server: platform or generic protocol, host, port, TLS, user, password, client id, topic
  prefix, keepalive (5–600 s), QoS 0/1. LWT retained `{"state":"offline"}` (generic: `offline`).
- TLS: a custom CA from NVS or `/ca.pem`, else the ESP32 public CA bundle. The connection waits up
  to 20 s for a valid clock (certificate dates). `esp_crt_bundle` is used for HTTPS too.
- Buffers: 12 KB in, 2 KB out. A message larger than the buffer is dropped ("message too large").
- Messages are rate-limited to 4/s (telemetry ≥ 250 ms apart). The hub drops more than 5/s.

## 11. Hub HTTP, OTA (`hubapi.cpp`)

After each platform connection: `GET <apiUrl>/ingest/v1/devices/<id>/config` (local key) and
`.../rules`, each with `Authorization: Bearer <device secret>` and at most 16 KB. Firmware offer
on `d/<id>/ota` `{job_id, version, sha256, size, url, sig}`:

- refused at once when updates are off on the device, or there is no `apiUrl`. The same version
  answers `installed` immediately. An offer that arrives while busy is ignored (the hub offers it
  again);
- otherwise the worker downloads `<apiUrl><url>` and streams it into the other app slot,
  hashing on the fly. A size mismatch, an interrupted download, a SHA-256 mismatch, a missing
  public key (`no_key`), or an Ed25519 digest signature that does not match (`signature`) aborts,
  and the running firmware continues;
- on success it stores the job in NVS and restarts. The new firmware reports `installed` if its
  `FW_VERSION` equals the offered version, otherwise `failed` ("the new firmware did not start").

There is no bootloader rollback (`CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE` is not used): a new image
that crashes at boot is not reverted automatically (issue M7).

## 12. Local control (`local.cpp`)

Port 8080 (the hub may move it; effective after a restart). Key: 32 bytes from the hub (MQTT
`config`, or HTTP `/config`). `GET /local/v1/nonce` gives a nonce: 16 bytes base64url, single
use, 30 s, at most 16 open. The signed requests are `command`, `state` and `time`, with
HMAC-SHA256 base64url and a constant-time comparison, exactly as in `hub/platform/local_sign.py`.
mDNS `_titiswitch._tcp`, TXT `id=<device_id>`, hostname `titi-r8-xxxx`. `local_addr` is
announced only for private addresses (10/8, 172.16/12, 192.168/16). Up to 40 local events are
kept until the next platform session and sent as `local_log`.

## 13. Offline rules (`rules.cpp`)

Rules run **only after the server has been unreachable for `offline_after_s`** (default 60 s), so
no rule runs twice. Triggers: `time` (HH:MM + calendar), `interval` (`every_min` of the
minute-of-day, optional `between`), `value` (comparison on the module's own tags with `for_s`).
Conditions: comparisons and a `window` (calendar + `between`). Actions: `write` (relay tags) and
`delay` (seconds). Calendar: Jalali conversion (the algorithm of `hub/jalali.py`), weekday
0 = Saturday, months, month days, start / end dates, holidays (`any` / `skip` / `only`) against
the Gregorian `YYYY-MM-DD` list from the server. Limits: 32 rules, 8 running at once,
12 KB per message. Each action is logged to `local_log` as `rule:<id>`. Not supported: `sun`,
`once`, `offline`, `presence` triggers, security scenarios and sirens.

## 14. Modbus RTU slave (`modbus.cpp`)

UART2, 1200–115200 baud, 8N1/8E1/8O1 and 2 stop bits. DE/RE on GPIO4, driven high only while
sending; `port.flush()` waits for the last bit, then the echo is drained. Frames are cut by the
expected length (FC 1–6, 8: 8 bytes; FC 15/16: 9 + byte count) or by line silence. Silence is
t3.5 for ≤ 19200 baud (38.5 / baud s), otherwise 1.75 ms, never below 2 ms because of the 1 ms
task tick. Frames for other slaves are skipped up to the next silence. A CRC error discards the
rest until silence. An address of 0 is broadcast (executed, no reply). Optional response delay
0–500 ms. Functions 1, 2, 3, 4, 5, 6, 8 (sub-function 0), 15, 16. Exceptions 01 / 02 / 03. The map
is in `interfaces.md` §4.

A write is answered **as soon as it is queued**, before the relay loop decides (interlock, not
fitted, minimum interval). The reply means "accepted", not "switched" (issue H4).

## 15. Config portal (`portal.cpp`, `data/index.html`)

A single-page app in Persian (RTL) and English. Persian uses B Yekan and English uses Arial,
both from the computer or phone, with no external resources. Pages: dashboard, connection (mode, LAN/Wi-Fi,
servers, CA, RS-485 with the live register table and start-address presets, link loss), relays
and test (buttons, pulse, all on/off, walk test, identify, live switch and LAN cable; channel
names are read-only). Coil interval, stagger, power-on and interlock pairs are set on the maker
product and applied from the published version. A backup restores names and those coil settings;
system (product label with QR, admin and AP passwords, log level,
firmware / LittleFS upload, backup / restore / factory reset, live log). Authentication: admin
password → 32-hex token (8 h, 4 sessions) in `X-Auth`. Lockout after 5 wrong passwords for 60 s.
WebSocket `/ws` (4 viewers) pushes state every 400 ms. Secrets are never sent to the browser
except in the backup download. An empty password field means "unchanged". Without a LittleFS
image the firmware serves a fallback page that can install one.

## 16. Production console (`TiTiRelay8.ino`, `console`)

115200 baud, one command per line, answers start with `> ` (parsed by `hub/provision.py`).
Changes collect in a draft and are written only by `save`, after validation:
`id`, `secret`, `server <host> [port] [tls]`, `api`, `wifi <ssid> [pass]`, `mode wifi|rs485`,
`qr`, `serial`, `show`, `led`, `save`, `restart`, `factory yes` / `wipe yes`. `id`, `secret` and
`server` act on the first enabled platform server (enabled and set to "platform" if needed). The
device id is also the MQTT user name. Secrets and the claim code are never printed.

## 17. Logging

One line per event (`[  sec.ms] L tag message`), level per setting (error / warn / info /
debug). Repeats of the same tag and format within 5 s fold into "(previous message repeated N
more times)". The last 48 lines are kept in RAM for the portal. The log holds no secrets: the
console and `show` print "set" / "empty" instead.

## 18. What the firmware does not do

HTTP and TCP transports of the device contract (MQTT only); SMS; contact feedback or supply
monitoring; boot rollback; security scenarios in offline rules; signed firmware images (the
SHA-256 comes from the platform over the authenticated session); an RTC.
