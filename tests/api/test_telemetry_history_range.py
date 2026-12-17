"""Telemetry history window validation (Phase 8.3)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from backend.settings import Settings
from tests.api.conftest import Backend, make_settings
from tests.api.test_ingest_api import owned_device

pytestmark = [pytest.mark.integration, pytest.mark.postgres]


@pytest.fixture
def settings() -> Settings:
    return make_settings(signup_enabled=True)


async def test_inverted_range_rejected(backend: Backend) -> None:
    b = backend
    _, sara, _, device_id, _ = await owned_device(b, transports=["mqtt"])
    end = datetime.now(timezone.utc)
    start = end + timedelta(hours=1)
    r = await b.client.get(
        f"/api/platform/my/devices/{device_id}/telemetry/history?parameter_key=power"
        f"&start={start.isoformat()}&end={end.isoformat()}",
        headers=sara,
    )
    assert r.status_code in (400, 422)
    if r.status_code == 400:
        assert r.json().get("error") == "invalid_range"