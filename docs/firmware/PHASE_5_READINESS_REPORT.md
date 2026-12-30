# Phase 5 readiness

Recommendation: **READY FOR PHASE 5 WITH DOCUMENTED SOFTWARE LIMITATIONS**

Phase 5 was not started.

## Why this is not a refusal

The three firmware trees build as the real sketches. The host tests for the queue, the Modbus pulse and grant check, FC16, and the hub relay passed after the fixes in this pass. Configuration writes do not replace `cfg` until a staging blob reads back. Waiting commands are stored. OTA from the server rejects a body that has no matching SHA-256. The bootloader package is configured for rollback and the apps confirm a good boot. None of that work is a mock left in place of the firmware.

## Limitations Phase 5 must not treat as done

1. A bad image was not booted. Do not enable flash encryption or secure boot on top of an unproven rollback.
2. MC60 and EC200U command sequences are not a pin-compatible driver. SIM800L remains the default.
3. The journal is 8 KB. Alarms survive ahead of telemetry. It will not hold a long outage of chattering inputs.
4. An MQTT command already published is not replayed after a hub power cut. Commands still waiting are.
5. Input counters can lose up to 5 s. The 40-entry local log drops the oldest past that.
6. Database tests in the full pytest run (237 errors) failed because the embedded Postgres was in recovery. That is not a firmware result. 948 other tests passed; the two real failures (`test_write_needs_grant_and_read_write_tag`, `test_unreachable_is_offline`) were fixed and passed on a second run.

## Tests this conclusion uses

Executed on 2026-12-15:

- `pio run -t clean` then `pio run` for the hub: success, RAM 17.6 %, flash 85.1 %.
- Arduino CLI compile of `firmware/TiTiRelay8`: sketch 1,488,680 bytes (75%), RAM 67,044 bytes (20%).
- Arduino CLI compile of `firmware/TiTiInput8`: sketch 1,478,920 bytes (75%), RAM 66,252 bytes (20%).
- Full `pytest -q`: 948 passed, 2 failed, 237 errors. Errors are `psycopg.OperationalError` (database in recovery).
- Second run: `test_write_needs_grant_and_read_write_tag`, `test_unreachable_is_offline`, `tests/drivers/test_titi_relay8_rtu.py`, `tests/hub/test_spool.py`: 11 passed.
- Earlier the same day: spool, link, hub-relay API, and the OTA partition test passed.

Not executed: boot of a bad OTA image, modem attach, W5500 link, input pulse on a board.
