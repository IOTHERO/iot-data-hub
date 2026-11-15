"""The TiTi Input-8 (DEVICE 8DI) product template: read-only digital inputs, no commands."""

import json
from pathlib import Path

import pytest

from hub.platform.template import ProductTemplate, TagKind, build_tags

PATH = Path(__file__).parents[2] / "docs" / "platform" / "products" / "titi-input8.json"


@pytest.fixture(scope="module")
def template() -> ProductTemplate:
    return ProductTemplate.model_validate(json.loads(PATH.read_text(encoding="utf-8")))


def test_eight_read_only_digital_inputs(template: ProductTemplate) -> None:
    inputs = [t for t in template.tags if t.kind is TagKind.DIGITAL_INPUT]
    assert [t.key for t in inputs] == [f"input_{i}" for i in range(1, 9)]
    assert all(t.access.value == "read" and t.write_class is None for t in inputs)
    assert not any(t.kind is TagKind.DIGITAL_OUTPUT for t in template.tags)
    assert template.commands == []


def test_modbus_binding_uses_discrete_inputs_fc2(template: ProductTemplate) -> None:
    tags = {t.name: t for t in build_tags(template, "modbus_rtu")}
    for i in range(1, 9):
        assert tags[f"input_{i}"].register_type.value == "discrete_input"
        assert tags[f"input_{i}"].address == i - 1


def test_native_binding_maps_every_tag(template: ProductTemplate) -> None:
    assert {t.name for t in build_tags(template, "native")} == {t.key for t in template.tags}

def test_input8_simulator_reports_changes_and_refuses_commands() -> None:
    import asyncio

    from simulators.native_device import input8

    async def run() -> None:
        sim = input8("d" + "a" * 20, "secret")
        assert sim.telemetry()["values"]["input_1"] is False
        sim.report(input_3=True)
        assert sim.values["input_3"] is True
        assert sim.outbox.get_nowait() == {"type": "telemetry", "values": {"input_3": True}}
        acks = sim.handle({"command_id": "c1", "tag": "input_1", "value": True})
        assert acks == [{"type": "ack", "command_id": "c1", "status": "failed",
                         "error": "unsupported"}]
        assert sim.values["input_1"] is False and sim.executed == []
        done = sim.handle({"command_id": "c2", "tag": "identify", "value": True})
        assert any(m.get("status") == "done" for m in done)

    asyncio.run(run())

