# TiTi firmware MQTT V1 adapter

Date: 2026-12-25

This note records the contract difference between the OPC Server Hero MQTT path and the TiTi Relay-8 / Input-8 firmware contract. Production broker settings were not changed.

## Firmware contract (authoritative for Relay-8 and Input-8 V1 mode)

```text
v1/device/{deviceId}/attributes
v1/device/{deviceId}/rpc
```

RPC body uses `method`, `params`, optional `commandId`. Attributes ACK does not echo `commandId`.

Relay-8 keys: `{deviceId}_relays_21` … `_28`, `{deviceId}_sensors_digital_11`.

Input-8 keys: `{deviceId}_sensors_digital_1` … `_8`, `{deviceId}_count_1` … `_8`.

## Existing OPC Server Hero contract

```text
v1/device/{deviceId}/rpc/request/{command_id}
v1/device/{deviceId}/rpc/response/{command_id}
```

Hero `setValues` params use native tag keys such as `relay_1`. `getValues` over device MQTT is not used; HTTP cache read is the Hero path.

## Adapter

`hub/v1_device_contract.py` and `NativeConnection.mqtt_v1_device_rpc` add a backward-compatible path:

- Existing `hero_mqtt_rpc` behaviour is unchanged.
- When `mqtt_v1_device_rpc` is true, commands publish to `v1/device/{id}/rpc` with firmware keys.
- Device ACL now also allows subscribe to its own `v1/device/{id}/rpc`.
- Attributes ACK is correlated without a `commandId` echo. One in-flight V1 command per device.

The two flags cannot both be true.

## Evidence

- `tests/hub/test_v1_device_rpc_adapter.py`
- Isolated Mosquitto round-trip in the firmware trees: `tools/test_mosquitto_closure.py`

Live production Raspberry Pi / OPC deployment remains unverified. Do not enable the new flag on a production device until that deployment is tested in isolation.
