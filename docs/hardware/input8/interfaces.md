# TiTi Input-8 — interface definitions

All interfaces of firmware 1.0.0. `<id>` = device id (platform: `d` + 20 base32 characters),
`<p>` = server topic prefix (normally empty).

## 1. MQTT, platform contract (`proto = platform`)

Login: username `<id>`, password = device secret, client id `<id>` (or the configured one),
keep-alive 30 s, QoS 1 (configurable 0/1), clean session. Last will: `<p>d/<id>/state`
`{"state":"offline"}`, QoS 1, retained.

| Topic | Dir | Payload | When |
|---|---|---|---|
| `<p>d/<id>/telemetry` | → | `{"ts": <epoch ms, omitted until the clock is valid>, "values": {"input_1": bool, … "input_8": bool, "uptime_s": int}}` | connect, every change (≥ 250 ms apart), every `telemetryS` |
| `<p>d/<id>/state` | → | `{"state":"online","firmware":"1.0.0","module":"input","local_addr":"192.168.x.y"}` retained | connect |
| `<p>d/<id>/ack` | → | `{"command_id", "status": "done"\|"failed", "error": "unsupported"}` | each command |
| `<p>d/<id>/pairing` | → | `{}` | config switch held 3 s |
| `<p>d/<id>/local_log` | → | `{"entries": [{"at": "ISO Z", "tag": "input_3", "value": true, "by": "input"\|"rule:<id>"}]}` | after reconnect |
| `<p>d/<id>/ota/status` | → | `{"job_id", "status": "downloading"\|"installed"\|"failed", "version", "error"}` | OTA |
| `<p>d/<id>/cmd` | ← | `{"command_id", "tag", "value"}`; only `tag: "identify"` is executed (LEDs 10 s), everything else → `failed/unsupported` | |
| `<p>d/<id>/config` | ← | `{"type":"config","local":{"enabled","key"(b64url 32 B),"version","port"}}` or `{"type":"time","server_time":"ISO","utc_offset_min":210}` | |
| `<p>d/<id>/rules` | ← | `{"type":"rules","version","rules":[…],"utc_offset_min","holidays":[…],"offline_after_s","server_time"}` (≤ 12 KB, ≤ 32 rules) | |
| `<p>d/<id>/ota` | ← | `{"job_id","version","sha256","size","url":"/…"}` | |

Rate: at most 4 messages/s (the server drops above 5/s per device).

## 2. MQTT, generic broker (`proto = generic`, base topic `<b>`)

| Topic | Dir | Payload |
|---|---|---|
| `<b>/telemetry` | → | same JSON as the platform telemetry |
| `<b>/status` | → | `online` / `offline` (plain text, retained, LWT) |
| `<b>/ack` | → | as above |
| `<b>/cmd` | ← | as above (`identify` only) |

This is what the hub's `mqtt` (mqtt_json) driver consumes; see `integration.md` §4.

## 3. Hub HTTP(S) API used by the module

`Authorization: Bearer <secret>` against `apiUrl`:

| Request | Use |
|---|---|
| `GET /ingest/v1/devices/<id>/config` | local-control key (after each connect) |
| `GET /ingest/v1/devices/<id>/rules` | offline rules (after each connect) |
| `GET <url from the OTA offer>` | firmware image (streamed, SHA-256 checked) |

## 4. Local API (home network, port 8080, mDNS `_titiswitch._tcp`, TXT `id=<id>`)

| Request | Body | Signature message | Answer |
|---|---|---|---|
| `GET /local/v1/info` | | none | `{"device_id","firmware","local": bool}` |
| `GET /local/v1/nonce` | | none | `{"device_id","nonce","ttl_s":30}` (≤ 16 open) |
| `POST /local/v1/state` | `{"nonce","sig"}` | `<id>\n<nonce>\nstate` | `{"ok":true,"values":{"input_1"…}}` |
| `POST /local/v1/time` | `{"nonce","time","sig"}` | `<id>\n<nonce>\ntime\n<ISO>` | `{"ok":true,"set":bool}` |
| `POST /local/v1/command` | any | | **405** read only |

`sig = base64url(HMAC-SHA256(key, message))`, no padding.

## 5. Modbus RTU slave (RS-485)

Line: 1200–115200 baud (default 9600), 8 data bits, N/E/O, 1 or 2 stop; address 1–247 from the
portal (default 1); optional reply delay 0–500 ms; broadcast (address 0) accepted for writes.
Wire address = table start (`mb.base`, default 0) + index below.

| Table | FC | Index | Content | Type |
|---|---|---|---|---|
| Discrete inputs | 2 | 0–7 | input 1–8, 1 = active | bit |
| Input registers | 4 | 0 | input bits (bit n = input n+1) | uint16 |
| | | 1 | config switch (bit 7 → value 0 or 128) | uint16 |
| | | 2 | slave address | uint16 |
| | | 3 | firmware version, major << 8 \| minor (0x0100) | uint16 |
| | | 4–5 | uptime, s | uint32 |
| | | 6 / 7 | good frames / CRC errors (low 16 bits) | uint16 |
| | | 8 / 9 | boot count (low 16 bits) / safe mode (0/1) | uint16 |
| | | 10–25 | activations of input 1–8, two registers each | uint32 |
| Holding registers | 3, 6, 16 | 0 | command: write 2 = identify; 0 = nothing; others → exception 03; reads 0 | uint16 |
| Coils | 1, 5, 15 | — | none; FC5/FC15 → exception 02 | |
| Diagnostics | 8 | sub 0 | echo | |

32-bit values: high word first; "low word first" (`mb.wordSwap`) reverses it. "Lenient" mode answers
the out-of-map part of a partly valid block read with zeros instead of exception 02. Maximum per
request: 2000 bits (FC2), 125 registers (FC3/FC4). Frame end: t3.5 (≥ 2 ms).

## 6. Config portal (config mode only, `http://192.168.1.100/`)

`POST /api/login {password}` → `{token}`; then header `X-Auth: <token>` (WebSocket `/ws`: first frame
`{"auth": token}`).

| Route | Purpose |
|---|---|
| `GET /api/info` | model, firmware, name, MAC (no login) |
| `GET /api/state` | inputs, activations, health, network (also pushed on `/ws` with the log) |
| `GET/POST /api/settings` | settings JSON (secrets never returned; empty secret = unchanged) |
| `GET /api/backup`, `POST /api/restore` | full settings including secrets |
| `GET/POST /api/label` | QR link and serial |
| `POST /api/ca` | device CA PEM |
| `POST /api/action {do}` | `identify`, `wifiTest`, `mqttTest` + `server`, `restart`, `factory` + `confirm:"RESET"` |
| `GET /api/scan` | Wi-Fi scan |
| `POST /api/ota[?fs=1]` | firmware or LittleFS image upload |

## 7. Production serial console (USB, 115 200 baud, one command per line, replies start with `> `)

`id`, `secret`, `server <host> [port] [tls]`, `api <url>`, `wifi <ssid> [pass]`, `mode wifi|rs485`,
`qr <url>`, `serial <sn>`, `show`, `led`, `save`, `restart`, `factory yes` / `wipe yes`.
Same protocol as the hub's `hub-provision` (`hub/provision.py`). Secrets are never printed.

## 8. LEDs

| LED | Pattern | Meaning |
|---|---|---|
| PWR | on | `+INPUT` present |
| RUN | double blink every 2 s | config mode |
| | 1 Hz | healthy |
| | 5 Hz | fault: safe mode, low heap, Modbus address 0, no server |
| DATA | on / off | server connected (network) or a frame within 5 s (RS-485) |
| | short flicker | each message or frame |
| RUN + DATA | alternate fast | identify (10 s) |
