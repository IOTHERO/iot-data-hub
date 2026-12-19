"""Push token registration, preferences, authorization, and delivery (Phase 8.4)."""

from __future__ import annotations

import asyncio

import pytest

from backend.push_delivery import PushDelivery, RecordingPushProvider
from backend.security import hash_password
from tests.api.conftest import PASSWORD, Backend, make_settings
from tests.api.test_accounts_api import account

pytestmark = [pytest.mark.integration, pytest.mark.postgres]

TOKEN_A = "f" * 64
TOKEN_B = "a" * 64


@pytest.fixture
def settings():
    return make_settings(data_key="k" * 32, signup_enabled=True, public_url="https://hub.test")


async def _headers(b: Backend) -> dict[str, str]:
    return await account(b, email="push@example.com")


async def test_push_register_refresh_revoke(backend: Backend) -> None:
    h = await _headers(backend)
    r = await backend.client.put("/api/platform/my/push-tokens", headers=h,
                                 json={"platform": "android", "token": TOKEN_A,
                                       "device_label": "Pixel"})
    assert r.status_code == 200, r.text
    tid = r.json()["token_id"]
    listed = (await backend.client.get("/api/platform/my/push-tokens", headers=h)).json()
    assert len(listed) == 1 and listed[0]["token_id"] == tid

    r2 = await backend.client.put("/api/platform/my/push-tokens", headers=h,
                                  json={"platform": "android", "token": TOKEN_B})
    assert r2.status_code == 200
    listed2 = (await backend.client.get("/api/platform/my/push-tokens", headers=h)).json()
    assert len(listed2) == 2

    r3 = await backend.client.put("/api/platform/my/push-tokens", headers=h,
                                  json={"platform": "android", "token": TOKEN_A,
                                        "device_label": "Pixel 2"})
    assert r3.status_code == 200
    assert r3.json()["token_id"] == tid
    listed3 = (await backend.client.get("/api/platform/my/push-tokens", headers=h)).json()
    assert len(listed3) == 2
    assert next(x for x in listed3 if x["token_id"] == tid)["device_label"] == "Pixel 2"

    assert (await backend.client.delete(f"/api/platform/my/push-tokens/{tid}",
                                        headers=h)).status_code == 204
    assert len((await backend.client.get("/api/platform/my/push-tokens", headers=h)).json()) == 1


async def test_push_preferences_and_cross_user(backend: Backend) -> None:
    h1 = await _headers(backend)
    h2 = await account(backend, email="other@example.com")
    r = await backend.client.put("/api/platform/my/push-tokens", headers=h1,
                                 json={"platform": "ios", "token": TOKEN_A})
    tid = r.json()["token_id"]
    assert (await backend.client.delete(f"/api/platform/my/push-tokens/{tid}",
                                        headers=h2)).status_code == 404

    prefs = (await backend.client.get("/api/platform/my/notification-preferences",
                                      headers=h1)).json()
    assert prefs["telemetry_alarm"] is True
    prefs = (await backend.client.put("/api/platform/my/notification-preferences", headers=h1,
                                       json={"preferences": {"telemetry_alarm": False,
                                                               "command": True}})).json()
    assert prefs["telemetry_alarm"] is False and prefs["command"] is True


async def test_push_delivery_with_mock_provider(store) -> None:
    from hub.storage.push import token_hash

    user = await store.accounts.create_user(username="push_u", display_name="Push",
                                            password_hash=hash_password(PASSWORD),
                                            email="push-d@example.com", language="en",
                                            verified_at=None)
    provider = RecordingPushProvider()
    delivery = PushDelivery(store, data_key="k" * 32, provider_factory=lambda: provider)
    delivery.start()
    sealed = delivery.seal_token(TOKEN_A)
    await store.push.upsert_token(user_id=user.user_id, platform="android",
                                  token_hash_value=token_hash(TOKEN_A),
                                  token_sealed=sealed, device_label=None, preferences=None)
    await delivery.enqueue(user_id=user.user_id, category="telemetry_alarm", title="Alarm",
                           body="Test", data={"route": "/hero/alarms"}, dedupe_key="d1")
    await asyncio.sleep(0.2)
    await delivery.close()
    assert provider.sent
    log = await store.push.delivery_log(user.user_id, limit=5)
    assert any(row["status"] == "sent" for row in log)


async def test_null_provider_logs_no_provider_not_sent(store) -> None:
    from hub.storage.push import token_hash

    user = await store.accounts.create_user(username="push_np", display_name="NP",
                                            password_hash=hash_password(PASSWORD),
                                            email="push-np@example.com", language="en",
                                            verified_at=None)
    delivery = PushDelivery(store, data_key="k" * 32)
    delivery.start()
    sealed = delivery.seal_token(TOKEN_A)
    await store.push.upsert_token(user_id=user.user_id, platform="android",
                                  token_hash_value=token_hash(TOKEN_A),
                                  token_sealed=sealed, device_label=None, preferences=None)
    await delivery.enqueue(user_id=user.user_id, category="security", title="T", body="B")
    await asyncio.sleep(0.2)
    await delivery.close()
    log = await store.push.delivery_log(user.user_id, limit=5)
    assert log and log[0]["status"] == "no_provider"
    assert not any(row["status"] == "sent" for row in log)


async def test_delivery_dedupe_skips_second_send(store) -> None:
    from hub.storage.push import token_hash

    user = await store.accounts.create_user(username="push_dd", display_name="DD",
                                            password_hash=hash_password(PASSWORD),
                                            email="push-dd@example.com", language="en",
                                            verified_at=None)
    provider = RecordingPushProvider()
    delivery = PushDelivery(store, data_key="k" * 32, provider_factory=lambda: provider)
    delivery.start()
    sealed = delivery.seal_token(TOKEN_A)
    await store.push.upsert_token(user_id=user.user_id, platform="android",
                                  token_hash_value=token_hash(TOKEN_A),
                                  token_sealed=sealed, device_label=None, preferences=None)
    await delivery.enqueue(user_id=user.user_id, category="telemetry_alarm", title="A", body="B",
                           dedupe_key="same-key")
    await delivery.enqueue(user_id=user.user_id, category="telemetry_alarm", title="A", body="B",
                           dedupe_key="same-key")
    await asyncio.sleep(0.3)
    await delivery.close()
    assert len(provider.sent) == 1


async def test_delivery_log_api_omits_sealed_payload(backend: Backend) -> None:
  h = await _headers(backend)
  await backend.client.put("/api/platform/my/push-tokens", headers=h,
                           json={"platform": "android", "token": TOKEN_A})
  await backend.client.put("/api/platform/my/notification-preferences", headers=h,
                           json={"preferences": {"telemetry_alarm": True}})
  delivery = PushDelivery(backend.store, data_key="k" * 32)
  delivery.start()
  user_id = (await backend.client.get("/api/auth/me", headers=h)).json()["user_id"]
  await delivery.enqueue(user_id=user_id, category="telemetry_alarm", title="T", body="B")
  await asyncio.sleep(0.2)
  await delivery.close()
  rows = (await backend.client.get("/api/platform/my/push-deliveries", headers=h)).json()
  assert rows
  assert "payload" not in rows[0]
  assert "token" not in str(rows[0]).lower()


async def test_register_requires_data_key(backend: Backend) -> None:
    backend.services.settings = backend.services.settings.model_copy(update={"data_key": None})
    backend.services.push = PushDelivery(backend.store, data_key=None)
    h = await _headers(backend)
    r = await backend.client.put("/api/platform/my/push-tokens", headers=h,
                                 json={"platform": "android", "token": TOKEN_A})
    assert r.status_code == 422 or r.status_code == 400
    body = r.json()
    assert body.get("error") in {"invalid", "push_not_configured"}
