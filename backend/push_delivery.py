"""Push notification delivery (FCM HTTP when configured, otherwise logged skips).

Provider credentials come from environment variables only (never from mobile or web clients).
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import os
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

import httpx

from backend.crypto import CryptoError, seal, unseal
from hub.storage.push import DEFAULT_PUSH_CATEGORIES

log = logging.getLogger(__name__)

RETRY_DELAYS_S = (2.0, 8.0)


class PushProvider(Protocol):
    async def send(self, *, platform: str, device_token: str, title: str, body: str,
                   data: dict[str, str]) -> tuple[bool, str | None, bool]:
        """Returns (ok, error_message, invalid_token)."""


@dataclass
class _Job:
    user_id: int
    category: str
    title: str
    body: str
    data: dict[str, str]
    dedupe_key: str | None
    attempt: int = 1


class NullPushProvider:
    async def send(self, *, platform: str, device_token: str, title: str, body: str,
                   data: dict[str, str]) -> tuple[bool, str | None, bool]:
        return False, "no_provider", False


class RecordingPushProvider:
    """Test double: records sends and always succeeds."""

    def __init__(self) -> None:
        self.sent: list[dict[str, Any]] = []

    async def send(self, *, platform: str, device_token: str, title: str, body: str,
                   data: dict[str, str]) -> tuple[bool, str | None, bool]:
        self.sent.append({"platform": platform, "token": device_token, "title": title,
                          "body": body, "data": dict(data)})
        return True, None, False


class InvalidTokenPushProvider:
    """Test double: always reports an unregistered device token."""

    async def send(self, *, platform: str, device_token: str, title: str, body: str,
                   data: dict[str, str]) -> tuple[bool, str | None, bool]:
        return False, "NotRegistered", True


class FlakyPushProvider:
    """Test double: fails transiently then succeeds (per token attempt counter)."""

    def __init__(self, *, fails: int = 1) -> None:
        self._fails = fails
        self._counts: dict[str, int] = {}
        self.sent: list[dict[str, Any]] = []

    async def send(self, *, platform: str, device_token: str, title: str, body: str,
                   data: dict[str, str]) -> tuple[bool, str | None, bool]:
        n = self._counts.get(device_token, 0) + 1
        self._counts[device_token] = n
        if n <= self._fails:
            return False, "transient_error", False
        self.sent.append({"platform": platform, "token": device_token, "title": title,
                          "body": body, "data": dict(data)})
        return True, None, False


class FcmLegacyPushProvider:
    """Google FCM legacy HTTP API (server key in HUB_FCM_SERVER_KEY)."""

    def __init__(self, server_key: str, http: httpx.AsyncClient) -> None:
        self._key = server_key
        self._http = http

    async def send(self, *, platform: str, device_token: str, title: str, body: str,
                   data: dict[str, str]) -> tuple[bool, str | None, bool]:
        payload: dict[str, Any] = {
            "to": device_token,
            "notification": {"title": title, "body": body},
            "data": data,
            "priority": "high",
        }
        if platform == "ios":
            payload["content_available"] = True
        try:
            r = await self._http.post(
                "https://fcm.googleapis.com/fcm/send",
                headers={"Authorization": f"key={self._key}", "Content-Type": "application/json"},
                json=payload,
                timeout=20.0,
            )
        except httpx.HTTPError as exc:
            return False, str(exc), False
        if r.status_code == 200:
            body_json = r.json()
            if body_json.get("failure", 0):
                results = body_json.get("results") or [{}]
                err = str(results[0].get("error") or "fcm_failure")
                invalid = err in {"InvalidRegistration", "NotRegistered"}
                return False, err, invalid
            return True, None, False
        return False, f"http_{r.status_code}", False


def build_push_provider(http: httpx.AsyncClient | None = None) -> PushProvider:
    key = os.environ.get("HUB_FCM_SERVER_KEY")
    if key:
        return FcmLegacyPushProvider(key, http or httpx.AsyncClient())
    return NullPushProvider()


class PushDelivery:
    def __init__(self, store: Any, *, data_key: str | None,
                 provider_factory: Callable[[], PushProvider] | None = None) -> None:
        self.store = store
        self._data_key = data_key
        self._provider_factory = provider_factory or build_push_provider
        self._provider: PushProvider | None = None
        self._queue: asyncio.Queue[_Job | None] = asyncio.Queue()
        self._task: asyncio.Task[None] | None = None

    def seal_token(self, token: str) -> str:
        if not self._data_key:
            raise CryptoError("HUB_DATA_KEY is required to store push tokens")
        return seal(self._data_key, token, "push_token")

    def unseal_token(self, sealed: str) -> str:
        if not self._data_key:
            raise CryptoError("HUB_DATA_KEY is required to read push tokens")
        return unseal(self._data_key, sealed, "push_token")

    def start(self) -> None:
        if self._task is None:
            self._task = asyncio.create_task(self._worker(), name="push-delivery")

    async def close(self) -> None:
        if self._task is None:
            return
        await self._queue.put(None)
        await self._task
        self._task = None
        if self._provider is not None and hasattr(self._provider, "_http"):
            with contextlib.suppress(Exception):
                await self._provider._http.aclose()

    async def _worker(self) -> None:
        self._provider = self._provider_factory()
        while True:
            job = await self._queue.get()
            if job is None:
                break
            try:
                await self._deliver(job)
            except Exception:  # noqa: BLE001 - one job must not stop the worker
                log.exception("push job failed user=%s category=%s", job.user_id, job.category)

    async def enqueue(self, *, user_id: int, category: str, title: str, body: str,
                      data: dict[str, str] | None = None, dedupe_key: str | None = None) -> None:
        if category not in DEFAULT_PUSH_CATEGORIES:
            log.warning("unknown push category %s", category)
            return
        if not await self.store.push.category_enabled(user_id, category):
            await self.store.push.add_delivery(user_id=user_id, token_id=None, category=category,
                                               status="skipped", payload={"reason": "preferences"})
            return
        if dedupe_key and await self.store.push.delivery_already_sent(dedupe_key, user_id):
            return
        await self._queue.put(_Job(user_id, category, title, body, dict(data or {}), dedupe_key))

    async def _deliver(self, job: _Job) -> None:
        if job.dedupe_key and await self.store.push.delivery_already_sent(
                job.dedupe_key, job.user_id):
            return
        tokens = await self.store.push.active_tokens_for_user(job.user_id)
        if not tokens:
            await self.store.push.add_delivery(user_id=job.user_id, token_id=None,
                                               category=job.category, status="skipped",
                                               payload={"reason": "no_tokens"})
            return
        provider = self._provider or NullPushProvider()
        any_sent = False
        for token_id, platform, sealed in tokens:
            try:
                device_token = self.unseal_token(sealed)
            except CryptoError:
                await self.store.push.mark_token_invalid(token_id)
                await self.store.push.add_delivery(
                    user_id=job.user_id, token_id=token_id, category=job.category,
                    status="invalid_token", error="cannot_decrypt")
                continue
            ok, err, invalid = await provider.send(
                platform=platform, device_token=device_token, title=job.title,
                body=job.body, data=job.data)
            status = "sent" if ok else ("invalid_token" if invalid else "failed")
            await self.store.push.add_delivery(
                user_id=job.user_id, token_id=token_id, category=job.category,
                status=status if status != "failed" or err != "no_provider" else "no_provider",
                attempt=job.attempt, error=err,
                payload={"title": job.title}, dedupe_key=job.dedupe_key if ok else None)
            if invalid:
                await self.store.push.mark_token_invalid(token_id)
            elif ok:
                any_sent = True
            elif err == "no_provider":
                return
            elif job.attempt < len(RETRY_DELAYS_S) + 1:
                await asyncio.sleep(RETRY_DELAYS_S[job.attempt - 1])
                await self._queue.put(_Job(job.user_id, job.category, job.title, job.body,
                                           job.data, job.dedupe_key, job.attempt + 1))
                return
        if not any_sent and job.dedupe_key:
            pass
