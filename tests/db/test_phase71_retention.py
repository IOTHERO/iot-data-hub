"""Phase 7.1 telemetry table retention (batch, dry-run, active alarm protection)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from tests.db.test_platform_store import _orgs, _published, _register

pytestmark = pytest.mark.postgres


async def _device_id(store: Any) -> str:
    await _orgs(store)
    product = await _published(store)
    devices = await _register(store, product, 900, 1)
    return devices[0].device_id


async def test_purge_events_and_closed_alarms(store) -> None:
    device_id = await _device_id(store)
    th = store.telemetry_hub
    old = datetime.now(UTC) - timedelta(days=90)
    await th.add_event({
        "event_type": "TEST", "device_id": device_id, "hub_id": None, "ts": old,
        "source": "test", "severity": "info", "description": "old", "metadata": {},
        "correlation_id": None,
    })
    active = await th.open_alarm({
        "device_id": device_id, "parameter_key": "p", "threshold_id": None,
        "alarm_type": "upper", "severity": "warning", "triggering_value": "1",
        "threshold_value": "0", "triggered_at": old, "description": "active old",
        "metadata": {},
    })
    assert active is not None
    resolved_row = await th.open_alarm({
        "device_id": device_id, "parameter_key": "q", "threshold_id": None,
        "alarm_type": "upper", "severity": "warning", "triggering_value": "1",
        "threshold_value": "0", "triggered_at": old, "description": "to close",
        "metadata": {},
    })
    assert resolved_row is not None
    await th.transition_alarm(resolved_row.alarm_id, device_id, "RESOLVED", now=old)
    cutoff = datetime.now(UTC) - timedelta(days=30)
    assert await th.purge_old_events(cutoff, dry_run=True) >= 1
    assert await th.purge_closed_alarms(cutoff, dry_run=True) >= 1
    deleted_events = await th.purge_old_events(cutoff, dry_run=False)
    deleted_alarms = await th.purge_closed_alarms(cutoff, dry_run=False)
    assert deleted_events >= 1
    assert deleted_alarms >= 1
    still = await th.list_alarms([device_id], active_only=True, limit=10, since=None)
    assert any(a.alarm_id == active.alarm_id for a in still)


async def test_dedup_remember_and_prune(store) -> None:
    device_id = await _device_id(store)
    th = store.telemetry_hub
    now = datetime.now(UTC)
    assert await th.remember_msg_id(device_id, "m-1", now)
    assert not await th.remember_msg_id(device_id, "m-1", now)
    old = now - timedelta(days=30)
    await th.remember_msg_id(device_id, "m-old", old)
    n = await th.prune_dedup(now, days=7, dry_run=False)
    assert n >= 1
    assert await th.remember_msg_id(device_id, "m-old", now)
