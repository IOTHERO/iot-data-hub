# Offline queue validation

The hub journal is `firmware/esp32-hub/broker.cpp`. The host contract is `hub/spool.py`.

## What is stored

| Record | When it is journaled | Removed when |
|---|---|---|
| Alarm, scene log, ack, local_log | Always, including while the link looks up | `spool_ack` for that `eid` |
| Telemetry, state | Only while the server link is down | `spool_ack`, or dropped if a more important record needs the space |
| Command waiting for an offline module | NVS key `cmds` on every real change of `cmdBox` | The module accepts the send, the command expires, or the queue of 64 drops the oldest |

Online telemetry is not written to flash. One sample from each of 32 modules would rewrite NVS often enough to wear a page out in days.

## Dual slot and checksum

Slots `spool1` and `spool2`. The pointer `spoolp` is written after the slot. The slot carries `gen`, `seq`, and a CRC-32 of the row text. Load uses the pointer, then the other slot. A torn slot fails the CRC and the previous generation remains. `Journal` in `hub/spool.py` is the same rule, and `tests/hub/test_spool.py` tears a slot without moving the pointer.

`eid` is an 8-digit hex counter stored in the slot. After restart the counter continues past every restored id. A repeated id is one record.

## Full queue

Budget is 8 KB and at most 48 records. A strictly lower-priority record is dropped. An alarm is not deleted to store another alarm. The Python test checks that 32 quiet samples fit and that ten edges on eight inputs of 32 modules do not. This is an outage buffer, not a history.

## Retry

Eight attempts, delay 1 s, 2 s, 4 s, capped at 300 s. After the cap the record waits for the next link (`on_link` clears the try count). It is not deleted.

## Commands after a hub restart

Commands still waiting in `cmdBox` are restored from `cmds`. A command already handed to MQTT is not in that box: the module was given the `command_id`, and a second send is not implied. RS-485 `done` is sent only after the coil read matches, and that path removes the command only when `rtuSend` returns. Expired waiting commands are acked `failed` / `expired`.

## Tests executed

`tests/hub/test_spool.py` and `tests/platform/test_link_and_outbox.py` passed on 2026-12-15. They cover priority, duplicate `eid`, restart via dump/load, a torn slot, missing ack, and capacity. They do not run on an ESP32.
