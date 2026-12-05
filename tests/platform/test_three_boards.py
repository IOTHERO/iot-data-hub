"""Hub, 8-output and 8-input together on one broker, with no hardware.

The output takes a command and reports the new value. The input only reports; a command to it
comes back failed and its value stays as it was. With the server gone the phone still reaches
the output through the hub.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any

import aiomqtt
import pytest

from hub.platform.local_sign import sign
from simulators.esp_hub import EspHubSim
from simulators.mqtt_sim import EmbeddedBroker
from simulators.native_device import NativeDeviceSim, input8

HUB = "hub_three_01"
RELAY = "d_out_aaaaaaaaaaaaaaa"
INPUT = "d_in_bbbbbbbbbbbbbbbb"


def relays() -> dict[str, bool]:
    return {f"relay_{i}": False for i in range(1, 9)}


@pytest.fixture
async def broker() -> AsyncIterator[EmbeddedBroker]:
    async with EmbeddedBroker() as running:
        yield running


@pytest.fixture
def hub() -> EspHubSim:
    board = EspHubSim(HUB, "s3cret")
    board.add_module(NativeDeviceSim(RELAY, "out-secret", relays()), "out")
    board.add_module(input8(INPUT, "in-secret"), "inp")
    return board


async def next_up(client: aiomqtt.Client, timeout: float = 5) -> dict[str, Any]:
    async def wait() -> dict[str, Any]:
        async for message in client.messages:
            if str(message.topic).endswith("/up"):
                return json.loads(message.payload)
        raise AssertionError("broker closed")

    return await asyncio.wait_for(wait(), timeout)


async def local_command(board: EspHubSim, tag: str, value_json: str) -> tuple[int, dict[str, Any]]:
    _, nonce = await board.local_request("GET", "/local/v1/nonce", None)
    signature = sign(board.local_key, HUB, nonce["nonce"], "command", tag, value_json)
    return await board.local_request(
        "POST",
        "/local/v1/command",
        {"nonce": nonce["nonce"], "tag": tag, "value_json": value_json, "sig": signature},
    )


async def test_output_and_input_share_the_hub(broker: EmbeddedBroker, hub: EspHubSim) -> None:
    async with aiomqtt.Client(broker.host, broker.port) as server:
        await server.subscribe(f"h/{HUB}/#", qos=1)
        await hub.connect_cloud(broker.host, broker.port)
        try:
            seen: set[str] = set()
            while seen != {RELAY, INPUT}:
                seen.add((await next_up(server))["d"])

            await server.publish(
                f"h/{HUB}/down",
                json.dumps(
                    {
                        "type": "cmd",
                        "d": RELAY,
                        "p": {"command_id": "on", "tag": "relay_1", "value": True},
                    }
                ),
                qos=1,
            )
            while True:
                up = await next_up(server)
                if (
                    up["k"] == "ack"
                    and up["p"].get("command_id") == "on"
                    and up["p"].get("status") == "done"
                ):
                    assert up["d"] == RELAY
                    break
            assert hub.modules[RELAY].values["relay_1"] is True
            assert hub.modules[INPUT].values["input_1"] is False

            await server.publish(
                f"h/{HUB}/down",
                json.dumps(
                    {
                        "type": "cmd",
                        "d": INPUT,
                        "p": {"command_id": "nope", "tag": "input_1", "value": True},
                    }
                ),
                qos=1,
            )
            while True:
                up = await next_up(server)
                if up["k"] == "ack" and up["p"].get("command_id") == "nope":
                    assert up["d"] == INPUT and up["p"]["status"] == "failed"
                    break
            assert hub.modules[INPUT].values["input_1"] is False

            await hub.module_message(INPUT, "telemetry", {"values": {"input_3": True}})
            while True:
                up = await next_up(server)
                values = up.get("p", {}).get("values", {})
                if up["k"] == "telemetry" and values.get("input_3") is True:
                    assert up["d"] == INPUT
                    break
        finally:
            await hub.disconnect_cloud()

    assert not hub.cloud_up
    code, body = await local_command(hub, "out:relay_2", "true")
    assert (code, body) == (200, {"ok": True})
    assert hub.modules[RELAY].values["relay_2"] is True
    code, body = await local_command(hub, "inp:input_4", "true")
    assert code == 200 and hub.modules[INPUT].values["input_4"] is False
