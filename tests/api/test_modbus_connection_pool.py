"""Regression: Modbus client pool must not leak across API backend fixtures.

After many hub starts (each on a fresh ModbusSimServer port), a new backend fixture must still
poll both configured devices within the normal startup wait.
"""

from __future__ import annotations

import pytest

from tests.api.conftest import GATE_METER, PUMP_DRIVE, Backend

pytestmark = [pytest.mark.postgres, pytest.mark.integration]

_ITERATIONS = 48  # full suite reaches test_idle_session_expires around the 253rd collected test


@pytest.mark.parametrize("iteration", range(_ITERATIONS))
async def test_backend_modbus_pool_survives_repeated_hub_starts(
    iteration: int, backend: Backend,
) -> None:
    assert f"{GATE_METER}.demand_limit" in backend.services.hub.latest
    assert f"{PUMP_DRIVE}.speed_setpoint" in backend.services.hub.latest
