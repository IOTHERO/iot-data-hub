"""0014_versions_firmware: up/down/up, and rollback refused while firmware releases exist."""

from __future__ import annotations

import hashlib
from typing import Any

import pytest

from hub.storage.migrate import migrate, rollback
from tests.db.test_platform_store import _orgs, _published

psycopg = pytest.importorskip("psycopg")
pytestmark = pytest.mark.postgres


def test_up_down_up(database_url: str) -> None:
    rollback(database_url, "0026_push_notifications")
    rollback(database_url, "0025_telemetry_alarms_events")
    rollback(database_url, "0024_holiday_delete")
    rollback(database_url, "0023_firmware_signature")
    rollback(database_url, "0022_security_modes")
    rollback(database_url, "0021_alerts_remotes")
    rollback(database_url, "0020_local_control")
    rollback(database_url, "0019_claim_pairing")
    rollback(database_url, "0018_home_levels")
    rollback(database_url, "0017_switches_sms")
    rollback(database_url, "0016_home_maker_plus")
    rollback(database_url, "0015_maker_home")
    rollback(database_url, "0014_versions_firmware")
    with psycopg.connect(database_url) as conn:
        assert conn.execute("SELECT to_regclass('firmware_releases')").fetchone()[0] is None
    assert migrate(database_url) == ["0014_versions_firmware",
                                     "0015_maker_home",
                                     "0016_home_maker_plus",
                                     "0017_switches_sms",
                                     "0018_home_levels",
                                     "0019_claim_pairing",
                                     "0020_local_control",
                                     "0021_alerts_remotes",
                                     "0022_security_modes",
                                     "0023_firmware_signature",
                                     "0024_holiday_delete",
                                     "0025_telemetry_alarms_events",
                                     "0026_push_notifications"]


async def test_rollback_refused_with_releases(store: Any, database_url: str) -> None:
    await _orgs(store)
    product = await _published(store)
    image = b"firmware"
    await store.versions.add_release(product_id=product.product_id, version="1.0.0",
                                     notes=None, sha256=hashlib.sha256(image).hexdigest(),
                                     signature=None, image=image, min_template_version=None,
                                     user_id=None)
    with pytest.raises(psycopg.Error, match="firmware releases exist"):
        rollback(database_url, "0026_push_notifications")
        rollback(database_url, "0025_telemetry_alarms_events")
        rollback(database_url, "0024_holiday_delete")
        rollback(database_url, "0023_firmware_signature")
        rollback(database_url, "0022_security_modes")
        rollback(database_url, "0021_alerts_remotes")
        rollback(database_url, "0020_local_control")
        rollback(database_url, "0019_claim_pairing")
        rollback(database_url, "0018_home_levels")
        rollback(database_url, "0017_switches_sms")
        rollback(database_url, "0016_home_maker_plus")
        rollback(database_url, "0015_maker_home")
        rollback(database_url, "0014_versions_firmware")
