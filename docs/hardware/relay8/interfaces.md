# TiTi Relay-8: interface definitions

Each interface below is described from the firmware sources. "→" means module to the outside,
"←" means outside to the module.

## 1. Physical interfaces

| Interface | Connector | Electrical | Notes |
|---|---|---|---|
| Power | VIN, 3-pole (1 = +, 2 = n.c., 3 = 0 V) | 24 VDC, ≈ 0.3 A with all relays on | reverse-polarity diode, fuse, 36 V Zener clamp, EMI filter (`hardware.md` §3) |
| Relay 1, 2 | J1, J2, 3-pole (1 = NO, 2 = NC, 3 = COM) | potential-free SPDT, G2R-1 class (10 A / 250 VAC resistive) | |
| Relay 3..8 | J3..J8, 2-pole | potential-free SPST-NO, G6D-1A class (5 A / 250 VAC resistive) | J8 pin order reversed (no effect) |
| RS-485 | PORT, 2-pole (1 = A, 2 = B) | half duplex. Isolated with ADM2682E, not with MAX485. 120 Ω + 1 k bias on board | no GND/shield terminal |
| Ethernet (LAN revision) | RJ45 on a W5500 module | 10/100 Mbit | |
| Wi-Fi | ESP32 PCB antenna (DevKit) | 2.4 GHz b/g/n, station + soft-AP in portal mode | keep the antenna out of a metal enclosure, or use a plastic window |
| USB | the DevKit's micro-USB | serial console 115200 8N1, flashing | |
| Config switch | DIP position 8 (rev 14021011) / a single switch | ON = HIGH | |
| LEDs | PWR, RUN, DATA, 8 channel LEDs | | §8 |

## 2. Platform contract over MQTT (`proto` = platform)

User name = device id, password = device secret. Topic base `<prefix>d/<device_id>/`. The prefix
is empty for the TiTiSwitch platform and for the central hub. QoS = the server's setting
(default 1), except where noted.

| Topic | Dir | QoS / retain | Payload |
|---|---|---|---|
| `telemetry` | → | qos, no | `{"ts": <epoch ms, only with a valid clock>, "values": {"relay_1": false, …, "relay_8": false, "uptime_s": 123}}`; on change (≥ 250 ms apart) and every `telemetryS` (default 30 s). A relay that is not fitted is left out |
| `state` | → | 1, **retained** | `{"state": "online", "firmware": "1.0.0", "local_addr": "192.168.1.50"}` after connecting (`local_addr` only if local control is on and the address is private). LWT: `{"state": "offline"}` |
| `cmd` | ← | subscribed at qos | `{"command_id": "<uuid>", "tag": "relay_3", "value": true, "expires_at": "<ISO>", "pulse_s": 1.5}`. `value`: `true/false`, `1/0`, `"on"/"off"`, `"true"/"false"`. `pulse_s` 0 < s ≤ 86400 (ON then OFF after s). `tag: "identify"` blinks the LEDs for 10 s. A message with a `type` field is ignored |
| `ack` | → | qos | `{"command_id", "status": "received"}` at once; then `{"command_id", "status": "done", "value": <bool>}` or `{"command_id", "status": "failed", "value"?, "error": "<reason>"}` |
| `pairing` | → | 1 | `{}`: the config switch held ON for 3 s while running |
| `config` | ← | 1 | `{"type": "config", "local": {"enabled", "key": "<base64url 32 B>", "version", "port"}}`, or from the central hub `{"type": "time", "server_time": "<ISO UTC>", "utc_offset_min": 210}` |
| `rules` | ← | 1 | `{"type": "rules", "version", "rules": [...], "utc_offset_min", "holidays": ["YYYY-MM-DD"], "offline_after_s", "server_time"}` (≤ 12 KB) |
| `ota` | ← | 1 | `{"job_id", "version", "sha256", "size", "url": "/ingest/v1/devices/<id>/firmware/<release>"}` |
| `ota/status` | → | 1 | `{"job_id", "status": "downloading" \| "installed" \| "failed", "version"?, "error"?}` |
| `local_log` | → | 1 | `{"entries": [{"at": "<ISO UTC, if the clock was valid>", "tag": "relay_2", "value": true, "by": "local" \| "rule:<id>"}]}` |

Ack error codes: `not_fitted`, `interlock`, `expired`, `busy` (relay queue full),
`superseded` (a newer command for the same relay), `unknown_tag`, `bad_value`. A redelivered
`command_id` is answered with its stored status (`failed` then carries `"error": "failed"`).

## 3. Generic MQTT (`proto` = generic)

Base topic = the server's prefix (required). There is no device id in the topics and no
config / rules / OTA.

| Topic | Dir | Payload |
|---|---|---|
| `<base>/telemetry` | → | the same JSON as above |
| `<base>/status` | → | `online` (retained); LWT `offline` |
| `<base>/cmd` | ← | `{"relay_1": true, "relay_3": false}` (any number of keys), `{"mask": 5}`, or the platform command form |
| `<base>/ack` | → | only for platform-form commands with a `command_id` |

This matches the hub's `protocol: mqtt` driver: it publishes `{"<tag>": <value>}` on
`command_topic`, reads `status_topic` as online/offline, and reads values by JSON path
(`$.values.relay_1`).

## 4. Modbus RTU slave

Line: 1200 / 2400 / 4800 / **9600** / 19200 / 38400 / 57600 / 115200 baud, 8 data bits, parity
N / E / O, 1 or 2 stop bits, address 1..247 (default 1), response delay 0–500 ms. Wire address =
table start address (default 0, "start at 1" preset, or custom 0..65535) + the number below.
"PLC" is the 1-based number with the table prefix, with all start addresses at 0.

| Table | No. | PLC | Access | Meaning |
|---|---|---|---|---|
| Coil (FC1, FC5, FC15) | 0..7 | 00001..00008 | R/W | relay 1..8. FC15 of exactly 8 coils from the base = one mask command (interlock pairs both ON → both off) |
| Discrete input (FC2) | 0..6 | 10001..10007 | R | reserved, always 0 |
| | 7 | 10008 | R | config switch |
| Holding (FC3, FC6, FC16) | 0 | 40001 | R/W | relay mask, bit 0 = relay 1. Write > 0xFF → exception 03 |
| | 1 | 40002 | W (reads 0) | 1 = all OFF, 2 = identify (10 s); 0 = nothing; other → 03 |
| | 2..9 | 40003..40010 | W (reads 0) | pulse relay 1..8 for value × 0.1 s (0 = OFF) |
| | 10..19 | 40011..40020 | – | reserved → exception 02 (skipped in a lenient FC16 block) |
| | 20..27 | 40021..40028 | R/W | relay 1..8, 0 = OFF, 1 = ON (> 1 → 03) |
| Input (FC4) | 0 | 30001 | R | relay mask now |
| | 1 | 30002 | R | config switch in bit 7 |
| | 2 | 30003 | R | slave address |
| | 3 | 30004 | R | firmware version, major << 8 \| minor (`0x0100` = 1.0) |
| | 4, 5 | 30005, 30006 | R | uptime in seconds, uint32, high word first (low word first with "word swap") |
| | 6, 7 | 30007, 30008 | R | good frames, CRC errors (low 16 bits) |
| | 8, 9 | 30009, 30010 | R | boot count (low 16 bits), safe mode (0/1) |
| | 10..25 | 30011..30026 | R | ON operations of relay 1..8, uint32 each (2 registers, same word order) |

Also: FC8 sub-function 0 (echo). Broadcast (address 0) writes are executed without a reply.
Limits: FC1/2 quantity 1..2000, FC3/4 1..125, FC15 1..1968, FC16 1..123, otherwise exception 03.
A request partly outside a table gets exception 02. With "tolerate block reads" the part outside
reads 0 and is ignored on write. A request entirely outside still gets 02. Any other function
gets exception 01.

**Semantics a master must know:** a write reply means the command was queued. The relay loop then
applies interlock, minimum interval and stagger. Read the coil back to know the result. A
relay-8 write on a build without relay 8 is accepted on the wire and dropped by the engine.

## 5. HTTP(S) client to the hub (`apiUrl`)

All requests carry `Authorization: Bearer <device secret>`, time out after 15 s and use no
keep-alive. HTTPS verifies against the custom CA, or the public bundle when none is set.

| Request | When | Answer used |
|---|---|---|
| `GET /ingest/v1/devices/<id>/config` | after every platform connection | the `local` object (key, version, port) |
| `GET /ingest/v1/devices/<id>/rules` | after every platform connection | the rules message |
| `GET <url of the OTA offer>` (`/ingest/v1/devices/<id>/firmware/<release>`) | OTA job | the image (`application/octet-stream`), streamed |

The server side is `backend/api/local.py`, `backend/api/home.py` and `backend/api/versions.py`.

## 6. Local API (home network, port 8080)

| Request | Body | Answer |
|---|---|---|
| `GET /local/v1/info` | – | `{"device_id", "firmware", "local": <key set>}` (no authentication) |
| `GET /local/v1/nonce` | – | `{"device_id", "nonce", "ttl_s": 30}`. 403 without a key, 429 with 16 open nonces |
| `POST /local/v1/command` | `{"nonce", "tag": "relay_N", "value_json": "true", "sig"}` | `{"ok": true, "tag", "value"}`, or `{"ok": false, "error"}` with 400 / 401 (`nonce`, `signature`) / 403 / 200 (`unknown tag`, `bad value`, `busy`) |
| `POST /local/v1/state` | `{"nonce", "sig"}` | `{"ok": true, "values": {"relay_1": …}}` |
| `POST /local/v1/time` | `{"nonce", "time": "<ISO UTC>", "sig"}` | `{"ok": true, "set": <bool>}`; sets the clock only while it is not valid |

`sig` = base64url(HMAC-SHA256(key, lines)), without padding. The lines are
`<device_id>\n<nonce>\ncommand\n<tag>\n<value_json>`, `…\nstate`, or `…\ntime\n<iso>`.
Bodies are limited to 1 KB. Discovery: mDNS `_titiswitch._tcp`, TXT `id=<device_id>`.
`command` answers `ok` as soon as the command is queued (issue M8).

## 7. Production serial console (USB, 115200 8N1)

| Command | Effect |
|---|---|
| `id <device_id>` | device id, and the user name of the platform server |
| `secret <secret>` | the platform server's password (the device secret) |
| `server <host> [port] [tls]` | the platform server. Port 8883 implies TLS. Default 1883 / 8883 |
| `api <url>` | the hub's HTTP(S) address |
| `wifi <ssid> [password]` | the main Wi-Fi network |
| `mode wifi` \| `mode rs485` | the link mode |
| `qr <https link>`, `serial <sn>` | the product label (stored at once, kept by customer resets) |
| `show` | model, firmware, mode, `device id "…"`, api, Wi-Fi (password set/empty), servers (secret set/empty), label |
| `save` | validate and store the draft (`saved; restart to use` or `refused: <field>`) |
| `restart`, `led` | restart; alternate RUN/DATA for 6 s (LED wiring test) |
| `factory yes`, `wipe yes` | erase everything including the identity, then restart |

Answers start with `> `. `hub-provision` (hub repository) refuses a board whose `show` already
has a device id.

## 8. LEDs and the config switch

| LED | Pattern | Meaning |
|---|---|---|
| RUN | double blink every 2 s | config portal |
| | 1 Hz | healthy |
| | 5 Hz | fault: safe mode, low memory, Modbus address 0, no server configured |
| | steady | only the first moments of start-up (steady for longer = wiring fault, or the program does not run) |
| DATA | steady | MQTT session up / a Modbus master heard in the last 5 s |
| | off | no link |
| | short flicker | a message or frame |
| RUN + DATA | alternate, fast | identify (10 s), pairing (3 s), console `led` (6 s) |

| Switch action | Effect |
|---|---|
| ON at power-up | config portal (Wi-Fi `TiTi-R8-XXXX`, password `titi1234`, `http://192.168.1.100/`, admin `admin`) |
| ON for 3 s while running (network mode) | pairing request (`d/<id>/pairing`) |
| toggled ON 5 times within 15 s in the portal | factory reset, keeping the production identity (forgotten admin password) |

## 9. Config portal REST API (soft-AP only, port 80)

`X-Auth: <token>` on everything except `/`, `/static/*`, `/api/info` and `/api/login`.

| Method and path | Purpose |
|---|---|
| `GET /api/info` | firmware, model, name, MAC |
| `POST /api/login {password}` | `{token, adminDefault}`. 403 for a wrong password, 429 while locked |
| `GET /api/state` | relays, pulsing, fitted, cycles, address, switch, uptime, heap, safe mode, reset reason, boots, walk, Wi-Fi/LAN status, MQTT test result, AP clients, local key, rules |
| `GET / POST /api/settings` | the settings JSON. Passwords appear only as `passSet`; empty means unchanged; `clearPass` clears one |
| `POST /api/restore`, `GET /api/backup` | full settings, **with secrets in clear** in the download |
| `GET / POST /api/label` | QR link and serial number |
| `POST /api/ca {pem}` | custom CA (empty = remove) |
| `POST /api/relay` | `{r, on}`, `{r, pulseMs ≤ 600000}`, `{mask}` or `{all: bool}` |
| `POST /api/action {do}` | `identify`, `walk`, `walkStop`, `wifiTest`, `mqttTest` (+ `server`), `restart`, `factory` (+ `confirm: "RESET"`) |
| `GET /api/scan[?fresh]` | Wi-Fi scan (asynchronous) |
| `POST /api/ota[?fs=1]` | multipart upload of the firmware or the LittleFS image, then a restart |
| `WS /ws` | send `{"auth": token}`, then receive the state every 400 ms with new log lines |
