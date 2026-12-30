"""Platform MQTT broker for native devices (HUB_PLATFORM_BROKER = a broker in brokers.yaml).

One subscription for all devices (not a connection per device):

    <prefix>d/+/telemetry   device -> hub   {"ts": ..., "values": {...}}
    <prefix>d/+/state       device -> hub   {"state": "online" | "offline"}  (use it as LWT)
    <prefix>d/+/ack         device -> hub   {"command_id": ..., "status": ...}
    <prefix>d/+/ota/status  device -> hub   {"job_id": ..., "status": ...}  (firmware)
    <prefix>d/+/pairing     device -> hub   {}  the owner holds the pairing button (also before
                                            the device is claimed)
    <prefix>d/+/local_log   device -> hub   {"entries": [...]}  done over the home network
    <prefix>d/<id>/ota      hub -> device   a firmware offer
    <prefix>d/<id>/cmd      hub -> device   {"command_id": ..., "tag": ..., "value": ...}

    IOT HERO (optional, same auth and ACL hooks)::

    <prefix>v1/device/<id>/attributes       device -> hub   flat JSON (mapped to telemetry)
    <prefix>v1/device/<id>/rpc/request/+    hub -> device   RPC offers (subscribe)
    <prefix>v1/device/<id>/rpc/response/+   device -> hub   RPC results
    <prefix>v1/device/<id>/rpc              hub -> device   TiTi firmware V1 RPC (optional)

With HUB_PLATFORM_SHARED_GROUP the hub subscribes as ``$share/<group>/...`` so several hub
nodes share the load. The device id in the topic is trusted because the broker only lets a
device use its own topics: configure the broker's HTTP authentication and ACL hooks to
``/ingest/v1/broker/auth`` and ``/ingest/v1/broker/acl`` (backend.api.ingest). Without them
this transport is not authenticated; use HTTP or TCP instead.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import os
from typing import Any

import aiomqtt

from backend.ingest import Ingest
from hub.drivers.mqtt_json import broker_tls_context
from hub.models import Broker

log = logging.getLogger(__name__)
MAX_PAYLOAD = 64 * 1024


class MqttIngest:
    def __init__(self, ingest: Ingest, broker: Broker, *, prefix: str = "",
                 shared_group: str | None = None, node_id: str = "hub") -> None:
        self.ingest = ingest
        self.broker = broker
        self.prefix = prefix
        self.shared = f"$share/{shared_group}/" if shared_group else ""
        self.node_id = node_id
        self.client: aiomqtt.Client | None = None
        self.connected = False
        self._task: asyncio.Task[None] | None = None
        self.counters = {"messages": 0, "dropped": 0, "reconnects": 0}
        self.v1_pending: dict[str, dict[str, Any]] = {}

    def _client(self) -> aiomqtt.Client:
        b = self.broker
        return aiomqtt.Client(
            b.host, b.port, keepalive=b.keepalive_s,
            username=os.environ.get(b.username_env) if b.username_env else None,
            password=os.environ.get(b.password_env) if b.password_env else None,
            identifier=f"hub-platform-{self.node_id}",
            tls_context=broker_tls_context(b) if b.tls else None, timeout=10)

    async def start(self) -> None:
        self._task = asyncio.create_task(self._run(), name="ingest:mqtt")

    async def stop(self) -> None:
        if self._task is not None:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await self._task
            self._task = None
        self.connected = False

    async def _run(self) -> None:
        delay = 1.0
        while True:
            try:
                async with self._client() as client:
                    self.client = client
                    for kind in ("telemetry", "state", "ack", "ota/status", "pairing", "local_log"):
                        await client.subscribe(f"{self.shared}{self.prefix}d/+/{kind}", qos=1)
                    await client.subscribe(f"{self.shared}{self.prefix}v1/device/+/attributes",
                                           qos=1)
                    await client.subscribe(f"{self.shared}{self.prefix}v1/device/+/rpc/response/+",
                                           qos=1)
                    for kind in ("state", "up", "alarm", "scene_log", "ack"):    # central hubs
                        await client.subscribe(f"{self.shared}{self.prefix}h/+/{kind}", qos=1)
                    self.connected = True
                    delay = 1.0
                    log.info("platform MQTT ingest connected to %s:%d", self.broker.host,
                             self.broker.port)
                    async for message in client.messages:
                        await self._message(str(message.topic), message.payload)
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001 - reconnect with backoff
                log.warning("platform MQTT ingest: %s; retrying in %.0f s", exc, delay)
                self.counters["reconnects"] += 1
            finally:
                self.connected = False
                self.client = None
            await asyncio.sleep(delay)
            delay = min(delay * 2, 60.0)

    async def _message(self, topic: str, payload: Any) -> None:
        self.counters["messages"] += 1
        rest = topic.removeprefix(self.prefix)
        parts = rest.split("/")
        if len(parts) == 3 and parts[0] == "h":            # a central hub (backend.hub_relay)
            try:
                if not isinstance(payload, bytes | bytearray) or len(payload) > MAX_PAYLOAD:
                    raise ValueError("payload too large")
                await self.ingest.relay.message(parts[1], parts[2], json.loads(payload))
            except (ValueError, TypeError) as exc:
                self.counters["dropped"] += 1
                log.info("platform MQTT: hub message from %s refused: %s", parts[1], exc)
            except Exception:                    # one bad message must not stop the ingest
                self.counters["dropped"] += 1
                log.exception("platform MQTT: hub message from %s failed", parts[1])
            return
        hero = _hero_topic(self.prefix, topic)
        if hero is not None:
            device_id, kind = hero
            driver = self.ingest.driver(device_id)
            if driver is None or "mqtt" not in driver.device.connection.transports:
                self.counters["dropped"] += 1
                return
            self.ingest.seen_via[device_id] = "mqtt"
            try:
                if not isinstance(payload, bytes | bytearray) or len(payload) > MAX_PAYLOAD:
                    raise ValueError("payload too large")
                data = json.loads(payload)
                if kind == "attributes":
                    from hub.hero_params import map_attribute_keys
                    values = data if isinstance(data, dict) else data.get("values", data)
                    if not isinstance(values, dict):
                        raise ValueError("attributes must be a JSON object")
                    await self.ingest.telemetry(driver, {
                        "values": map_attribute_keys(device_id, values), **{
                            k: data[k] for k in ("ts", "msg_id") if isinstance(data, dict)
                            and k in data}})
                    pending = self.v1_pending.get(device_id)
                    if pending and getattr(driver.device.connection, "mqtt_v1_device_rpc", False):
                        from hub.v1_device_contract import correlate_attributes_ack
                        result = correlate_attributes_ack(
                            device_id, values, pending["keys"])
                        if result is not None:
                            self.v1_pending.pop(device_id, None)
                            await self.ingest.ack(driver, {
                                "command_id": pending["command_id"],
                                "status": result["status"],
                                "error": result.get("error"),
                                "value": result.get("value"),
                            }, "mqtt")
                elif kind == "rpc_response":
                    await self.ingest.hero_rpc_ack(driver, data, "mqtt")
            except (ValueError, TypeError) as exc:
                self.counters["dropped"] += 1
                log.info("platform MQTT: hero message from %s refused: %s", device_id, exc)
            except Exception:
                self.counters["dropped"] += 1
                log.exception("platform MQTT: hero message from %s failed", device_id)
            return
        if len(parts) not in (3, 4) or parts[0] != "d":
            return
        device_id, kind = parts[1], "/".join(parts[2:])
        if kind == "pairing":
            # the broker's ACL lets only the device itself publish under d/<its id>/, so the
            # topic is its proof; it may not run yet (not claimed, not enabled)
            self.ingest.svc.claims.pairing_started(device_id)
            return
        driver = self.ingest.driver(device_id)
        if driver is None or "mqtt" not in driver.device.connection.transports:
            self.counters["dropped"] += 1
            return
        self.ingest.seen_via[device_id] = "mqtt"
        try:
            if not isinstance(payload, bytes | bytearray) or len(payload) > MAX_PAYLOAD:
                raise ValueError("payload too large")
            data = json.loads(payload)
            if kind == "telemetry":
                await self.ingest.telemetry(driver, data)
            elif kind == "state":
                await self.ingest.state(driver, data)
            elif kind == "ack":
                await self.ingest.ack(driver, data, "mqtt")
            elif kind == "ota/status":               # a firmware job report
                await self.ingest.ota(driver, data)
            elif kind == "local_log":                # carried out while cut off
                await self.ingest.svc.local.report_log(device_id, data.get("entries"))
        except (ValueError, TypeError) as exc:
            self.counters["dropped"] += 1
            log.info("platform MQTT: message from %s refused: %s", device_id, exc)

    async def publish_command(self, device_id: str, message: dict[str, Any], *,
                              hero_rpc: bool = False, v1_device_rpc: bool = False) -> None:
        if hero_rpc and v1_device_rpc:
            raise ValueError("hero_mqtt_rpc and mqtt_v1_device_rpc cannot both be enabled")
        if v1_device_rpc:
            from hub.v1_device_contract import encode_set_values, rpc_topic
            tag = str(message.get("tag") or "")
            cid = str(message.get("command_id") or "")
            if not tag or not cid:
                raise ValueError("v1 device RPC command needs tag and command_id")
            if device_id in self.v1_pending:
                raise ValueError("v1 device RPC already has an in-flight command")
            body = encode_set_values(device_id, tag, message.get("value"), cid,
                                     message.get("expires_at"))
            from hub.v1_device_contract import firmware_key_for_tag
            self.v1_pending[device_id] = {
                "command_id": cid,
                "keys": [firmware_key_for_tag(device_id, tag)],
            }
            try:
                await self.publish(rpc_topic(device_id), body)
            except Exception:
                self.v1_pending.pop(device_id, None)
                raise
            return
        if hero_rpc:
            tag = str(message.get("tag") or "")
            cid = str(message.get("command_id") or "")
            if not tag or not cid:
                raise ValueError("hero RPC command needs tag and command_id")
            key = tag.rsplit(".", 1)[-1]
            body = {"method": "setValues", "params": {key: message.get("value")},
                    "command_id": cid, "expires_at": message.get("expires_at")}
            await self.publish(f"v1/device/{device_id}/rpc/request/{cid}", body)
            return
        await self.publish(f"d/{device_id}/cmd", message)

    async def publish(self, topic: str, message: dict[str, Any]) -> None:
        if self.client is None:
            raise ConnectionError("platform broker not connected")
        await self.client.publish(f"{self.prefix}{topic}",
                                  json.dumps(message, separators=(",", ":")), qos=1)


def acl_allows(device_id: str, topic: str, action: str, prefix: str = "") -> bool:
    """A device may publish its telemetry / state / ack / pairing and subscribe to its commands,
    firmware offers, local rules and settings only; a central hub also its own h/<id>/ topics.

    The optional ``v1/device/<id>/…`` namespace mirrors ThingsBoard-style attributes and RPC;
    it is translated into the native contract in :func:`_hero_topic`.
    """
    own = f"{prefix}d/{device_id}/"
    hero = f"{prefix}v1/device/{device_id}/"
    hub = f"{prefix}h/{device_id}/"                 # the same device as a central hub
    if action == "publish" and topic in (hub + "state", hub + "up", hub + "alarm",
                                         hub + "scene_log", hub + "ack"):
        return True
    if action == "subscribe" and topic == hub + "down":
        return True
    if action == "publish":
        if topic in (own + "telemetry", own + "state", own + "ack", own + "ota/status",
                     own + "pairing", own + "local_log"):
            return True
        if topic == hero + "attributes":
            return True
        return topic.startswith(hero + "rpc/response/")
    if action == "subscribe":
        if topic in (own + "cmd", own + "ota", own + "rules", own + "config"):
            return True
        if topic == hero + "rpc":
            return True
        return topic.startswith(hero + "rpc/request/")
    return False


def _hero_topic(prefix: str, topic: str) -> tuple[str, str] | None:
    """If ``topic`` is ``v1/device/<id>/attributes`` or rpc response, return device id and kind."""
    rest = topic.removeprefix(prefix)
    parts = rest.split("/")
    if len(parts) < 3 or parts[0] != "v1" or parts[1] != "device":
        return None
    device_id = parts[2]
    kind = "/".join(parts[3:])
    if kind == "attributes":
        return device_id, "attributes"
    if kind.startswith("rpc/response/"):
        return device_id, "rpc_response"
    return None
