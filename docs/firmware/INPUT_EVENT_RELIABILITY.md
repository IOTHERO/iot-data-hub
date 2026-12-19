# Input event reliability

Path: DEVICE 8DI → (MQTT or RS-485) → hub → `h/<hub>/up` → `HubRelay` → tag history and the apps.

## Capture is not the telemetry rate

`MQTT_TELEMETRY_MIN_GAP_MS` is 250 because the server drops more than about five messages a second. That gap applies to the telemetry snapshot (`input_1..8`, `count_1..8`, `uptime_s`).

Each debounced edge is appended to `local_log` whether or not MQTT is up (`TiTiInput8.ino`, `logOfflineInputs`). The log is flushed as one batch at the same 250 ms pace, or sooner when 20 entries are waiting. The ring holds 40 entries. A burst past 40 drops the oldest. That limit is explicit. The current level is not used as a substitute for the edge.

A pulse shorter than `diDebounceMs` is rejected as bounce. A pulse longer than debounce increments `count_N` even if the level is already back before the next telemetry. The snapshot ORs `seenSinceReport` so the bool is true in the next message, then the latch clears.

## Counters

Activations live in RAM and in NVS namespace `di`, key `cnt` (eight uint32 values). The blob is written at most every 5 s while dirty. A power cut can lose counts inside that window. It does not zero the counter. This was not run on a board.

## Hub RS-485

The hub polls discrete inputs and, for an input module, the 16 counter registers. If any counter changed, it reports telemetry even when the discrete byte is unchanged. A pulse that starts and ends between polls is visible as a counter step, not as a stuck bool.

## Server

`local_log` entries are passed to `report_log`. Telemetry values, including `count_N`, go through `ingest.telemetry`. Duplicate hub envelopes with the same `eid` are acked and not applied twice. There is no separate event-id on a digital input beyond the log timestamp and the counter.

## Not proven on a board

Short pulses, consecutive edges, dashboard and mobile display, and counter survival across power loss. The firmware that contains this behaviour compiled on 2026-12-15: sketch 1,478,920 bytes (75%), RAM 66,252 bytes (20%).
