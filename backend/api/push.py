"""Consumer push token registration and notification preferences (Phase 8.4)."""

from __future__ import annotations

import logging
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, field_validator

from backend.crypto import CryptoError
from backend.deps import ServicesDep, require
from backend.errors import Invalid, NotFound
from backend.rbac import Principal
from hub.storage.push import DEFAULT_PUSH_CATEGORIES, token_hash

log = logging.getLogger(__name__)
router = APIRouter(tags=["push"])
Signed = Annotated[Principal, Depends(require("self"))]

Platform = Literal["android", "ios", "web"]


class PushTokenIn(BaseModel):
    platform: Platform
    token: str = Field(min_length=32, max_length=4096)
    device_label: str | None = Field(default=None, max_length=80)
    preferences: dict[str, bool] | None = None

    @field_validator("token")
    @classmethod
    def _strip_token(cls, value: str) -> str:
        t = value.strip()
        if len(t) < 32:
            raise ValueError("token too short")
        return t


class PushPreferencesIn(BaseModel):
    preferences: dict[str, bool]

    @field_validator("preferences")
    @classmethod
    def _known_keys(cls, value: dict[str, bool]) -> dict[str, bool]:
        unknown = set(value) - set(DEFAULT_PUSH_CATEGORIES)
        if unknown:
            raise ValueError(f"unknown categories: {sorted(unknown)}")
        return value


@router.get("/api/platform/my/push-tokens")
async def list_push_tokens(svc: ServicesDep, p: Signed) -> list[dict[str, Any]]:
    rows = await svc.store.push.list_tokens(p.user_id)
    return [{"token_id": r.token_id, "platform": r.platform, "device_label": r.device_label,
             "preferences": r.preferences, "last_seen_at": r.last_seen_at.isoformat()}
            for r in rows]


@router.put("/api/platform/my/push-tokens")
async def register_push_token(body: PushTokenIn, svc: ServicesDep, p: Signed) -> dict[str, Any]:
    try:
        sealed = svc.push.seal_token(body.token)
    except CryptoError as exc:
        raise Invalid(str(exc), code="push_not_configured") from exc
    rec = await svc.store.push.upsert_token(
        user_id=p.user_id, platform=body.platform,
        token_hash_value=token_hash(body.token), token_sealed=sealed,
        device_label=body.device_label.strip() if body.device_label else None,
        preferences=body.preferences)
    return {"token_id": rec.token_id, "platform": rec.platform,
            "device_label": rec.device_label, "last_seen_at": rec.last_seen_at.isoformat()}


@router.delete("/api/platform/my/push-tokens/{token_id}", status_code=204)
async def revoke_push_token(token_id: int, svc: ServicesDep, p: Signed) -> None:
    if not await svc.store.push.revoke_token(p.user_id, token_id):
        raise NotFound("push token not found")


@router.get("/api/platform/my/notification-preferences")
async def get_notification_preferences(svc: ServicesDep, p: Signed) -> dict[str, bool]:
    return await svc.store.push.get_preferences(p.user_id)


@router.put("/api/platform/my/notification-preferences")
async def set_notification_preferences(body: PushPreferencesIn, svc: ServicesDep,
                                       p: Signed) -> dict[str, bool]:
    return await svc.store.push.set_preferences(p.user_id, body.preferences)


@router.get("/api/platform/my/push-deliveries")
async def push_delivery_log(svc: ServicesDep, p: Signed) -> list[dict[str, Any]]:
    """Recent delivery attempts for the signed-in user (no provider secrets)."""
    return await svc.store.push.delivery_log(p.user_id, limit=50)
