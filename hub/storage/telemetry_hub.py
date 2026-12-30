"""Phase 7: thresholds, telemetry alarms, events, state history, persistent dedup."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from hub.telemetry_outcomes import TelemetryOutcome


class ThresholdRecord(BaseModel):
    model_config = ConfigDict(frozen=True)
    threshold_id: int
    device_id: str
    parameter_key: str
    enabled: bool
    priority: int
    condition_type: str
    upper_bound: float | None
    lower_bound: float | None
    digital_equals: bool | None
    duration_s: int
    hysteresis: float
    severity: str
    description: str | None
    metadata: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class TelemetryAlarmRecord(BaseModel):
    model_config = ConfigDict(frozen=True)
    alarm_id: int
    device_id: str
    parameter_key: str
    threshold_id: int | None
    alarm_type: str
    severity: str
    state: str
    triggering_value: str | None
    threshold_value: str | None
    triggered_at: datetime
    acknowledged_at: datetime | None
    acknowledged_by: int | None
    resolved_at: datetime | None
    closed_at: datetime | None
    description: str | None
    metadata: dict[str, Any]


class DeviceEventRecord(BaseModel):
    model_config = ConfigDict(frozen=True)
    event_id: int
    event_type: str
    device_id: str | None
    hub_id: str | None
    ts: datetime
    source: str
    severity: str
    description: str
    metadata: dict[str, Any]
    correlation_id: str | None


class DeviceStateRecord(BaseModel):
    model_config = ConfigDict(frozen=True)
    id: int
    device_id: str
    state_kind: str
    parameter_key: str | None
    old_value: str | None
    new_value: str | None
    ts: datetime
    metadata: dict[str, Any]


class TelemetryHubStore:
    DEDUP_RETENTION_DAYS = 7
    RETENTION_BATCH = 5000

    def __init__(self, parent: Any) -> None:
        self._parent = parent

    def _conn(self) -> Any:
        return self._parent._conn()

    async def remember_msg_id(self, device_id: str, msg_id: str, now: datetime) -> bool:
        """True if new; False if duplicate (already in DB)."""
        async with self._conn() as conn:
            row = await (await conn.execute(
                "INSERT INTO telemetry_msg_dedup (device_id, msg_id, seen_at) "
                "VALUES (%s, %s, %s) ON CONFLICT DO NOTHING RETURNING msg_id",
                (device_id, msg_id, now))).fetchone()
            return row is not None

    async def prune_dedup(self, now: datetime, *, days: int | None = None, dry_run: bool = False
                          ) -> int:
        retain = days if days is not None else self.DEDUP_RETENTION_DAYS
        cutoff = now - timedelta(days=retain)
        async with self._conn() as conn:
            if dry_run:
                row = await (await conn.execute(
                    "SELECT count(*)::int AS n FROM telemetry_msg_dedup WHERE seen_at < %s",
                    (cutoff,))).fetchone()
                return int(row["n"]) if row else 0
            cur = await conn.execute(
                "DELETE FROM telemetry_msg_dedup WHERE ctid IN ("
                "SELECT ctid FROM telemetry_msg_dedup WHERE seen_at < %s LIMIT %s)",
                (cutoff, self.RETENTION_BATCH))
            return cur.rowcount or 0

    async def purge_old_events(self, cutoff: datetime, *, dry_run: bool = False) -> int:
        async with self._conn() as conn:
            if dry_run:
                row = await (await conn.execute(
                    "SELECT count(*)::int AS n FROM device_events WHERE ts < %s", (cutoff,))
                ).fetchone()
                return int(row["n"]) if row else 0
            cur = await conn.execute(
                "DELETE FROM device_events WHERE event_id IN ("
                "SELECT event_id FROM device_events WHERE ts < %s "
                "ORDER BY event_id LIMIT %s)", (cutoff, self.RETENTION_BATCH))
            return cur.rowcount or 0

    async def purge_closed_alarms(self, cutoff: datetime, *, dry_run: bool = False) -> int:
        """Remove RESOLVED/CLOSED rows only; never ACTIVE or ACKNOWLEDGED."""
        async with self._conn() as conn:
            if dry_run:
                row = await (await conn.execute(
                    "SELECT count(*)::int AS n FROM telemetry_alarms WHERE state IN "
                    "('RESOLVED', 'CLOSED') AND "
                    "coalesce(resolved_at, closed_at, triggered_at) < %s",
                    (cutoff,))).fetchone()
                return int(row["n"]) if row else 0
            cur = await conn.execute(
                "DELETE FROM telemetry_alarms WHERE alarm_id IN ("
                "SELECT alarm_id FROM telemetry_alarms WHERE state IN ('RESOLVED', 'CLOSED') "
                "AND coalesce(resolved_at, closed_at, triggered_at) < %s "
                "ORDER BY alarm_id LIMIT %s)", (cutoff, self.RETENTION_BATCH))
            return cur.rowcount or 0

    async def set_report_interval(self, device_id: str, seconds: int | None) -> None:
        async with self._conn() as conn:
            await conn.execute(
                "INSERT INTO device_telemetry_config (device_id, report_interval_s, updated_at) "
                "VALUES (%s, %s, now()) ON CONFLICT (device_id) DO UPDATE SET "
                "report_interval_s = EXCLUDED.report_interval_s, updated_at = now()",
                (device_id, seconds))

    async def set_threshold_legacy(self, device_id: str, data: Any) -> None:
        async with self._conn() as conn:
            await conn.execute(
                "INSERT INTO device_telemetry_config (device_id, threshold_legacy, updated_at) "
                "VALUES (%s, %s::jsonb, now()) ON CONFLICT (device_id) DO UPDATE SET "
                "threshold_legacy = EXCLUDED.threshold_legacy, updated_at = now()",
                (device_id, json.dumps(data)))

    async def get_config(self, device_id: str) -> dict[str, Any] | None:
        async with self._conn() as conn:
            row = await (await conn.execute(
                "SELECT report_interval_s, threshold_legacy FROM device_telemetry_config "
                "WHERE device_id = %s", (device_id,))).fetchone()
        return dict(row) if row else None

    async def create_threshold(self, body: dict[str, Any]) -> ThresholdRecord:
        async with self._conn() as conn:
            row = await (await conn.execute(
                "INSERT INTO telemetry_thresholds (device_id, parameter_key, enabled, priority, "
                "condition_type, upper_bound, lower_bound, digital_equals, duration_s, hysteresis, "
                "severity, description, metadata) VALUES ("
                "%(device_id)s, %(parameter_key)s, %(enabled)s, %(priority)s, %(condition_type)s,"
                " %(upper_bound)s, %(lower_bound)s, %(digital_equals)s, %(duration_s)s,"
                " %(hysteresis)s, %(severity)s, %(description)s, %(metadata)s::jsonb) "
                "RETURNING *",
                body | {"metadata": json.dumps(body.get("metadata") or {})},
            )).fetchone()
        return ThresholdRecord.model_validate(row)

    async def update_threshold(self, threshold_id: int, device_id: str,
                               patch: dict[str, Any]) -> ThresholdRecord | None:
        if not patch:
            return await self.get_threshold(threshold_id, device_id)
        sets = ", ".join(f"{k} = %({k})s" for k in patch)
        patch = dict(patch)
        if "metadata" in patch:
            patch["metadata"] = json.dumps(patch["metadata"])
        patch["threshold_id"] = threshold_id
        patch["device_id"] = device_id
        async with self._conn() as conn:
            row = await (await conn.execute(
                f"UPDATE telemetry_thresholds SET {sets}, updated_at = now() "  # nosec B608
                "WHERE threshold_id = %(threshold_id)s AND device_id = %(device_id)s RETURNING *",
                patch)).fetchone()
        return ThresholdRecord.model_validate(row) if row else None

    async def get_threshold(self, threshold_id: int, device_id: str) -> ThresholdRecord | None:
        async with self._conn() as conn:
            row = await (await conn.execute(
                "SELECT * FROM telemetry_thresholds WHERE threshold_id = %s AND device_id = %s",
                (threshold_id, device_id))).fetchone()
        return ThresholdRecord.model_validate(row) if row else None

    async def list_thresholds(self, device_id: str) -> list[ThresholdRecord]:
        async with self._conn() as conn:
            rows = await (await conn.execute(
                "SELECT * FROM telemetry_thresholds WHERE device_id = %s ORDER BY priority, "
                "parameter_key", (device_id,))).fetchall()
        return [ThresholdRecord.model_validate(r) for r in rows]

    async def delete_threshold(self, threshold_id: int, device_id: str) -> bool:
        async with self._conn() as conn:
            cur = await conn.execute(
                "DELETE FROM telemetry_thresholds WHERE threshold_id = %s AND device_id = %s",
                (threshold_id, device_id))
            return (cur.rowcount or 0) > 0

    async def thresholds_for_device(self, device_id: str) -> list[ThresholdRecord]:
        async with self._conn() as conn:
            rows = await (await conn.execute(
                "SELECT * FROM telemetry_thresholds WHERE device_id = %s AND enabled "
                "ORDER BY priority", (device_id,))).fetchall()
        return [ThresholdRecord.model_validate(r) for r in rows]

    async def open_alarm(self, body: dict[str, Any]) -> TelemetryAlarmRecord | None:
        async with self._conn() as conn:
            row = await (await conn.execute(
                "INSERT INTO telemetry_alarms (device_id, parameter_key, threshold_id, "
                "alarm_type, severity, state, triggering_value, threshold_value, triggered_at, "
                "description, metadata) SELECT %(device_id)s, %(parameter_key)s, "
                "%(threshold_id)s, %(alarm_type)s, %(severity)s, 'ACTIVE', %(triggering_value)s, "
                "%(threshold_value)s, %(triggered_at)s, %(description)s, "
                "%(metadata)s::jsonb WHERE NOT EXISTS (SELECT 1 FROM telemetry_alarms WHERE "
                "device_id = %(device_id)s AND parameter_key = %(parameter_key)s AND "
                "threshold_id IS NOT DISTINCT FROM %(threshold_id)s AND state IN "
                "('ACTIVE', 'ACKNOWLEDGED')) RETURNING *",
                body | {"metadata": json.dumps(body.get("metadata") or {})})).fetchone()
        return TelemetryAlarmRecord.model_validate(row) if row else None

    async def transition_alarm(
        self, alarm_id: int, device_id: str, state: str, *,
        user_id: int | None = None, now: datetime,
    ) -> TelemetryAlarmRecord | None:
        allowed = {
            "ACKNOWLEDGED": ("ACTIVE",),
            "RESOLVED": ("ACTIVE", "ACKNOWLEDGED"),
            "CLOSED": ("RESOLVED", "ACKNOWLEDGED", "ACTIVE"),
        }
        prior = allowed.get(state, ())
        sets = ["state = %(state)s"]
        if state == "ACKNOWLEDGED":
            sets += ["acknowledged_at = %(now)s", "acknowledged_by = %(user_id)s"]
        elif state == "RESOLVED":
            sets += ["resolved_at = %(now)s"]
        elif state == "CLOSED":
            sets += ["closed_at = %(now)s"]
        async with self._conn() as conn:
            row = await (await conn.execute(
                f"UPDATE telemetry_alarms SET {', '.join(sets)} WHERE alarm_id = %(alarm_id)s "  # nosec
                "AND device_id = %(device_id)s AND state = ANY(%(prior)s) RETURNING *",
                {"alarm_id": alarm_id, "device_id": device_id, "state": state, "now": now,
                 "user_id": user_id, "prior": list(prior)})).fetchone()
        return TelemetryAlarmRecord.model_validate(row) if row else None

    async def list_alarms(self, device_ids: list[str] | None, *, active_only: bool,
                          limit: int, since: datetime | None) -> list[TelemetryAlarmRecord]:
        sql = "SELECT * FROM telemetry_alarms WHERE 1=1"
        params: list[Any] = []
        if device_ids is not None:
            sql += " AND device_id = ANY(%s)"
            params.append(device_ids)
        if active_only:
            sql += " AND state IN ('ACTIVE', 'ACKNOWLEDGED')"
        if since is not None:
            sql += " AND triggered_at >= %s"
            params.append(since)
        sql += " ORDER BY triggered_at DESC LIMIT %s"
        params.append(limit)
        async with self._conn() as conn:
            rows = await (await conn.execute(sql, params)).fetchall()
        return [TelemetryAlarmRecord.model_validate(r) for r in rows]

    async def get_alarm(self, alarm_id: int, device_id: str) -> TelemetryAlarmRecord | None:
        async with self._conn() as conn:
            row = await (await conn.execute(
                "SELECT * FROM telemetry_alarms WHERE alarm_id = %s AND device_id = %s",
                (alarm_id, device_id))).fetchone()
        return TelemetryAlarmRecord.model_validate(row) if row else None

    async def alarm_stats(self, device_ids: list[str]) -> dict[str, int]:
        async with self._conn() as conn:
            rows = await (await conn.execute(
                "SELECT state, count(*)::int AS n FROM telemetry_alarms WHERE device_id = ANY(%s) "
                "GROUP BY state", (device_ids,))).fetchall()
        return {r["state"]: r["n"] for r in rows}

    async def add_event(self, body: dict[str, Any]) -> DeviceEventRecord:
        params = dict(body)
        params.setdefault("ts", None)
        params["metadata"] = json.dumps(body.get("metadata") or {})
        async with self._conn() as conn:
            row = await (await conn.execute(
                "INSERT INTO device_events (event_type, device_id, hub_id, ts, source, severity, "
                "description, metadata, correlation_id) VALUES ("
                "%(event_type)s, %(device_id)s, %(hub_id)s, coalesce(%(ts)s, now()), %(source)s, "
                "%(severity)s, %(description)s, %(metadata)s::jsonb, %(correlation_id)s) "
                "RETURNING *", params)).fetchone()
        return DeviceEventRecord.model_validate(row)

    async def list_events(self, device_ids: list[str] | None, event_type: str | None,
                          severity: str | None, since: datetime | None, limit: int
                          ) -> list[DeviceEventRecord]:
        sql = "SELECT * FROM device_events WHERE 1=1"
        params: list[Any] = []
        if device_ids is not None:
            sql += " AND (device_id IS NULL OR device_id = ANY(%s))"
            params.append(device_ids)
        if event_type:
            sql += " AND event_type = %s"
            params.append(event_type)
        if severity:
            sql += " AND severity = %s"
            params.append(severity)
        if since:
            sql += " AND ts >= %s"
            params.append(since)
        sql += " ORDER BY ts DESC LIMIT %s"
        params.append(limit)
        async with self._conn() as conn:
            rows = await (await conn.execute(sql, params)).fetchall()
        return [DeviceEventRecord.model_validate(r) for r in rows]

    async def add_state(self, body: dict[str, Any]) -> None:
        params = dict(body)
        params.setdefault("ts", None)
        params["metadata"] = json.dumps(body.get("metadata") or {})
        async with self._conn() as conn:
            await conn.execute(
                "INSERT INTO device_state_history (device_id, state_kind, parameter_key, "
                "old_value, new_value, ts, metadata) VALUES ("
                "%(device_id)s, %(state_kind)s, %(parameter_key)s, %(old_value)s, %(new_value)s, "
                "coalesce(%(ts)s, now()), %(metadata)s::jsonb)",
                params)

    async def state_history(self, device_id: str, state_kind: str | None, limit: int
                            ) -> list[DeviceStateRecord]:
        sql = "SELECT * FROM device_state_history WHERE device_id = %s"
        params: list[Any] = [device_id]
        if state_kind:
            sql += " AND state_kind = %s"
            params.append(state_kind)
        sql += " ORDER BY ts DESC LIMIT %s"
        params.append(limit)
        async with self._conn() as conn:
            rows = await (await conn.execute(sql, params)).fetchall()
        return [DeviceStateRecord.model_validate(r) for r in rows]


class TelemetryAccounting(BaseModel):
    outcomes: dict[str, int] = Field(default_factory=dict)

    def bump(self, outcome: TelemetryOutcome) -> None:
        key = str(outcome)
        self.outcomes[key] = self.outcomes.get(key, 0) + 1
