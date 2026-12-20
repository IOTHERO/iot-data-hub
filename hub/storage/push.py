"""Push notification tokens, preferences, and delivery log (0026)."""

from __future__ import annotations

import hashlib
from datetime import datetime
from typing import Any

from psycopg.types.json import Jsonb
from pydantic import BaseModel

DEFAULT_PUSH_CATEGORIES = (
    "telemetry_alarm",
    "platform_event",
    "plant_alarm",
    "command",
    "security",
)

DEFAULT_PUSH_PREFERENCES: dict[str, bool] = {
    "telemetry_alarm": True,
    "platform_event": True,
    "plant_alarm": True,
    "command": False,
    "security": True,
}


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class PushTokenRecord(BaseModel):
    token_id: int
    user_id: int
    platform: str
    device_label: str | None = None
    preferences: dict[str, Any] = {}
    created_at: datetime
    updated_at: datetime
    last_seen_at: datetime


class PushStore:
    def __init__(self, store: Any) -> None:
        self._store = store

    def _conn(self) -> Any:
        return self._store._conn()

    async def upsert_token(self, *, user_id: int, platform: str, token_hash_value: str,
                           token_sealed: str, device_label: str | None,
                           preferences: dict[str, Any] | None) -> PushTokenRecord:
        prefs = Jsonb(preferences or {})
        async with self._conn() as conn:
            row = await (await conn.execute(
                "INSERT INTO push_device_tokens "
                "(user_id, platform, token_hash, token_sealed, device_label, preferences, "
                "last_seen_at, updated_at) "
                "VALUES (%s,%s,%s,%s,%s,%s,now(),now()) "
                "ON CONFLICT (user_id, token_hash) WHERE revoked_at IS NULL DO UPDATE SET "
                "platform=EXCLUDED.platform, token_sealed=EXCLUDED.token_sealed, "
                "device_label=COALESCE(EXCLUDED.device_label, push_device_tokens.device_label), "
                "preferences=CASE WHEN EXCLUDED.preferences = '{}'::jsonb "
                "THEN push_device_tokens.preferences ELSE EXCLUDED.preferences END, "
                "last_seen_at=now(), updated_at=now() "
                "RETURNING token_id, user_id, platform, device_label, preferences, "
                "created_at, updated_at, last_seen_at",
                (user_id, platform, token_hash_value, token_sealed, device_label, prefs),
            )).fetchone()
            return PushTokenRecord.model_validate(row)

    async def list_tokens(self, user_id: int) -> list[PushTokenRecord]:
        async with self._conn() as conn:
            rows = await (await conn.execute(
                "SELECT token_id, user_id, platform, device_label, preferences, "
                "created_at, updated_at, last_seen_at "
                "FROM push_device_tokens WHERE user_id=%s AND revoked_at IS NULL "
                "ORDER BY token_id",
                (user_id,))).fetchall()
        return [PushTokenRecord.model_validate(r) for r in rows]

    async def revoke_token(self, user_id: int, token_id: int) -> bool:
        async with self._conn() as conn:
            row = await (await conn.execute(
                "UPDATE push_device_tokens SET revoked_at=now(), updated_at=now() "
                "WHERE token_id=%s AND user_id=%s AND revoked_at IS NULL RETURNING token_id",
                (token_id, user_id))).fetchone()
        return row is not None

    async def active_tokens_for_user(self, user_id: int) -> list[tuple[int, str, str]]:
        """(token_id, platform, token_sealed) for delivery."""
        async with self._conn() as conn:
            rows = await (await conn.execute(
                "SELECT token_id, platform, token_sealed FROM push_device_tokens "
                "WHERE user_id=%s AND revoked_at IS NULL",
                (user_id,))).fetchall()
        return [(int(r["token_id"]), str(r["platform"]), str(r["token_sealed"])) for r in rows]

    async def mark_token_invalid(self, token_id: int) -> None:
        async with self._conn() as conn:
            await conn.execute(
                "UPDATE push_device_tokens SET revoked_at=now(), updated_at=now() "
                "WHERE token_id=%s AND revoked_at IS NULL",
                (token_id,))

    async def get_preferences(self, user_id: int) -> dict[str, bool]:
        async with self._conn() as conn:
            row = await (await conn.execute(
                "SELECT preferences FROM push_user_preferences WHERE user_id=%s",
                (user_id,))).fetchone()
        merged = dict(DEFAULT_PUSH_PREFERENCES)
        if row and isinstance(row["preferences"], dict):
            for key in DEFAULT_PUSH_CATEGORIES:
                if key in row["preferences"]:
                    merged[key] = bool(row["preferences"][key])
        return merged

    async def set_preferences(self, user_id: int, preferences: dict[str, bool]) -> dict[str, bool]:
        clean = {k: bool(preferences[k]) for k in DEFAULT_PUSH_CATEGORIES if k in preferences}
        async with self._conn() as conn:
            await conn.execute(
                "INSERT INTO push_user_preferences (user_id, preferences, updated_at) "
                "VALUES (%s,%s,now()) "
                "ON CONFLICT (user_id) DO UPDATE SET preferences=EXCLUDED.preferences, "
                "updated_at=now()",
                (user_id, Jsonb(clean)))
        return await self.get_preferences(user_id)

    async def category_enabled(self, user_id: int, category: str) -> bool:
        prefs = await self.get_preferences(user_id)
        return prefs.get(category, False)

    async def add_delivery(self, *, user_id: int, token_id: int | None, category: str,
                           status: str, attempt: int = 1, error: str | None = None,
                           payload: dict[str, Any] | None = None,
                           dedupe_key: str | None = None) -> int:
        async with self._conn() as conn:
            row = await (await conn.execute(
                "INSERT INTO push_delivery_log "
                "(user_id, token_id, category, status, attempt, error, payload, dedupe_key) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING delivery_id",
                (user_id, token_id, category, status, attempt, error,
                 Jsonb(payload or {}), dedupe_key))).fetchone()
        return int(row["delivery_id"])

    async def delivery_already_sent(self, dedupe_key: str, user_id: int) -> bool:
        if not dedupe_key:
            return False
        async with self._conn() as conn:
            row = await (await conn.execute(
                "SELECT 1 FROM push_delivery_log WHERE dedupe_key=%s AND user_id=%s "
                "AND status='sent' LIMIT 1",
                (dedupe_key, user_id))).fetchone()
        return row is not None

    async def delivery_log(self, user_id: int, limit: int = 50) -> list[dict[str, Any]]:
        async with self._conn() as conn:
            rows = await (await conn.execute(
                "SELECT delivery_id, category, status, attempt, error, created_at "
                "FROM push_delivery_log WHERE user_id=%s ORDER BY delivery_id DESC LIMIT %s",
                (user_id, limit))).fetchall()
        return [dict(r) for r in rows]
