"""Phase 6: hub registry must not silently drop modules without reporting it."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from backend.hub_relay import HUB_MAX_MODULES, HubRelay


def _row(n: int) -> dict[str, Any]:
    device_id = f"d{n:032x}"[:22]  # d + 20 hex chars (valid platform id shape)
    return {"device_id": device_id, "secret_hash": "ab" * 32,
            "identifier": f"R8-{n:04d}", "options": {}}


@pytest.mark.asyncio
async def test_registry_bundle_reports_omitted_modules() -> None:
    ingest = MagicMock()
    ingest.svc.store.accounts.owner_orgs = AsyncMock(return_value={"hub1": "home1"})
    rows = [_row(i) for i in range(HUB_MAX_MODULES + 3)]
    ingest.svc.store.claims.hub_registry = AsyncMock(return_value=rows)
    ingest.driver = MagicMock(return_value=object())
    relay = HubRelay(ingest)
    bundle = await relay.registry_bundle("hub1")
    assert bundle["module_registered"] == HUB_MAX_MODULES + 3
    assert bundle["module_active"] == HUB_MAX_MODULES + 3
    assert bundle["module_total"] == bundle["module_active"]
    assert bundle["module_limit"] == HUB_MAX_MODULES
    assert bundle["module_omitted"] == 3
    assert len(bundle["modules"]) == HUB_MAX_MODULES
    assert len(bundle["module_ids_omitted"]) == 3
