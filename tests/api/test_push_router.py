"""Production push routing from hub bus events to FCM delivery (Phase 10.4)."""

from __future__ import annotations

import asyncio

import pytest

from backend.push_delivery import (
    FlakyPushProvider,
    InvalidTokenPushProvider,
    PushDelivery,
    RecordingPushProvider,
)
from backend.security import hash_password
from hub.storage.push import token_hash
from tests.api.conftest import PASSWORD, Backend, make_settings
from tests.api.test_accounts_api import _owned_device, account, personal_org
from tests.api.test_push_tokens import TOKEN_A

pytestmark = [pytest.mark.integration, pytest.mark.postgres]


@pytest.fixture
def settings():
    return make_settings(data_key="k" * 32, signup_enabled=True, public_url="https://hub.test")


async def _delivery_with_provider(backend: Backend, provider) -> PushDelivery:
    await backend.services.push.close()
    delivery = PushDelivery(
        backend.store,
        data_key="k" * 32,
        provider_factory=lambda: provider,
    )
    delivery.start()
    backend.services.push = delivery
    return delivery


async def test_bus_telemetry_alarm_dispatches_to_device_users(backend: Backend) -> None:
    provider = RecordingPushProvider()
    await _delivery_with_provider(backend, provider)
    headers = await account(backend, "push-route@example.com")
    user_id = (await backend.client.get("/api/auth/me", headers=headers)).json()["user_id"]
    org = await personal_org(backend, headers)
    device_id = await _owned_device(backend, org)
    await backend.client.put(
        "/api/platform/my/push-tokens",
        headers=headers,
        json={"platform": "android", "token": TOKEN_A},
    )
    backend.services.hub.bus.publish(
        {
            "type": "telemetry_alarm",
            "device_id": device_id,
            "alarm_id": 501,
            "action": "created",
            "state": "ACTIVE",
            "parameter_key": "temperature",
        }
    )
    await asyncio.sleep(0.4)
    assert len(provider.sent) == 1
    assert provider.sent[0]["data"].get("route") == "/hero/alarms"
    log = await backend.store.push.delivery_log(user_id, limit=5)
    assert any(row["status"] == "sent" for row in log)


async def test_bus_security_alert_respects_other_tenant(backend: Backend) -> None:
    provider = RecordingPushProvider()
    await _delivery_with_provider(backend, provider)
    owner_h = await account(backend, "push-owner@example.com")
    other_h = await account(backend, "push-other@example.com")
    org = await personal_org(backend, owner_h)
    device_id = await _owned_device(backend, org)
    await backend.client.put(
        "/api/platform/my/push-tokens",
        headers=owner_h,
        json={"platform": "android", "token": TOKEN_A},
    )
    await backend.client.put(
        "/api/platform/my/push-tokens",
        headers=other_h,
        json={"platform": "android", "token": "a" * 64},
    )
    backend.services.hub.bus.publish(
        {
            "type": "alert",
            "device_id": device_id,
            "alert": {
                "alert_id": 12,
                "org_id": org,
                "device_id": device_id,
                "tag_key": "input_1",
                "kind": "motion",
                "trips": 1,
            },
        }
    )
    await asyncio.sleep(0.4)
    assert len(provider.sent) == 1
    other_id = (await backend.client.get("/api/auth/me", headers=other_h)).json()["user_id"]
    other_log = await backend.store.push.delivery_log(other_id, limit=3)
    assert not any(row["status"] == "sent" for row in other_log)


async def test_router_honours_disabled_preferences(backend: Backend) -> None:
    provider = RecordingPushProvider()
    await _delivery_with_provider(backend, provider)
    headers = await account(backend, "push-pref@example.com")
    org = await personal_org(backend, headers)
    device_id = await _owned_device(backend, org)
    await backend.client.put(
        "/api/platform/my/notification-preferences",
        headers=headers,
        json={"preferences": {"telemetry_alarm": False}},
    )
    backend.services.hub.bus.publish(
        {
            "type": "telemetry_alarm",
            "device_id": device_id,
            "alarm_id": 77,
            "action": "created",
            "state": "ACTIVE",
        }
    )
    await asyncio.sleep(0.4)
    assert not provider.sent
    user_id = (await backend.client.get("/api/auth/me", headers=headers)).json()["user_id"]
    log = await backend.store.push.delivery_log(user_id, limit=3)
    assert log and log[0]["status"] == "skipped"


async def test_invalid_token_marks_revoked(store) -> None:
    from hub.storage.push import token_hash as th

    user = await store.accounts.create_user(
        username="push_inv",
        display_name="Inv",
        password_hash=hash_password(PASSWORD),
        email="push-inv@example.com",
        language="en",
        verified_at=None,
    )
    provider = InvalidTokenPushProvider()
    delivery = PushDelivery(store, data_key="k" * 32, provider_factory=lambda: provider)
    delivery.start()
    sealed = delivery.seal_token(TOKEN_A)
    await store.push.upsert_token(
        user_id=user.user_id,
        platform="android",
        token_hash_value=th(TOKEN_A),
        token_sealed=sealed,
        device_label=None,
        preferences=None,
    )
    await delivery.enqueue(
        user_id=user.user_id,
        category="security",
        title="T",
        body="B",
    )
    await asyncio.sleep(0.3)
    await delivery.close()
    tokens = await store.push.list_tokens(user.user_id)
    assert not tokens
    log = await store.push.delivery_log(user.user_id, limit=3)
    assert log[0]["status"] == "invalid_token"


async def test_transient_failure_retries_then_sends(store, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("backend.push_delivery.RETRY_DELAYS_S", (0.05, 0.05))
    user = await store.accounts.create_user(
        username="push_retry",
        display_name="Retry",
        password_hash=hash_password(PASSWORD),
        email="push-retry@example.com",
        language="en",
        verified_at=None,
    )
    provider = FlakyPushProvider(fails=1)
    delivery = PushDelivery(store, data_key="k" * 32, provider_factory=lambda: provider)
    delivery.start()
    sealed = delivery.seal_token(TOKEN_A)
    await store.push.upsert_token(
        user_id=user.user_id,
        platform="android",
        token_hash_value=token_hash(TOKEN_A),
        token_sealed=sealed,
        device_label=None,
        preferences=None,
    )
    await delivery.enqueue(
        user_id=user.user_id,
        category="telemetry_alarm",
        title="A",
        body="B",
        dedupe_key="retry-once",
    )
    await asyncio.sleep(0.5)
    await delivery.close()
    assert len(provider.sent) == 1
    log = await store.push.delivery_log(user.user_id, limit=10)
    assert any(row["status"] == "failed" for row in log)
    assert any(row["status"] == "sent" for row in log)
