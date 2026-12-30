# Command execution validation

The bytes on the wire are `received`, `done`, and `failed`. A second lifecycle with the names CREATED … CANCELLED was not added. The names in the review map onto the code that already exists.

| Review name | Where it actually is |
|---|---|
| CREATED | Server accepts the write in `backend/control.py` and records `requested` before any driver runs |
| QUEUED | Hub `cmdBox`, now also NVS key `cmds`, while the module is offline |
| SENT | Hub `lastCmdStatus = "sent"` after MQTT publish or a finished RS-485 attempt |
| RECEIVED | Module or hub ack `status: received` before the coil is trusted |
| EXECUTING | RS-485 hub waits up to 400 ms and reads the coil back. The module relay loop moves the coil |
| EXECUTED | Ack `done` only after that read matches. A pulse is `done` when the coil is ON |
| FAILED | Ack `failed` with `error` (`unsupported`, `bad_value`, `no_reply`, `not_executed`, `queue_full`, `expired`, `interlock`) |
| TIMEOUT | `not_executed` / `no_reply` when the coil does not match within 400 ms |
| EXPIRED | `expires_at` in the past: ack `failed` / `expired`, command dropped |
| CANCELLED | Not a wire status. A newer command for the same relay supersedes the previous one (`superseded`) |

Duplicate `command_id` values already in `cmdBox` or in the 64-deep `cmdOnce` list are not sent again in the same boot. `cmdOnce` is RAM, so after a restart a command that was only remembered as sent can be delivered again if it is still in `cmds`. Waiting commands are the ones `cmds` keeps. Already-published MQTT commands are not in `cmds`.

## Modbus

- `pulse_s` on a coil, when the connection has `pulse_base`, writes holding `pulse_base + coil` with value `pulse_s * pulse_scale` (DEVICE 8DO: base 2, scale 10). A write without `pulse_s` is still FC5.
- FC16 validates every register before it changes any. The host test is `test_fc16_changes_no_register_when_a_later_value_is_invalid`.
- FC4 copies uptime and counters once per request so a 32-bit value is not torn mid-read.
- `write_tag` reads `pulse_s` only on a real `WriteGrant`. An integer argument still raises `WriteNotPermitted`. That regression was found by `tests/drivers/test_modbus_tcp.py` and fixed on 2026-12-15. The test passed afterwards.

## Local log

On the output board, `local_log` is written when the coil matches the local command, not when the command is queued. On the input board, every debounced edge is a `local_log` entry.
