"""Read-only merge of plant ``alarm_events`` and platform ``telemetry_alarms``."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

from hub.storage.records import AlarmRecord
from hub.storage.telemetry_hub import TelemetryAlarmRecord


class UnifiedAlarmOut(BaseModel):
    model_config = ConfigDict(frozen=True)

    source: Literal["plant", "telemetry"]
    source_alarm_id: int
    composite_id: str
    device_id: str | None
    tag_path: str | None
    parameter_key: str | None
    alarm_type: str
    severity: str
    state: str
    message: str
    value: str | None
    raised_at: datetime
    cleared_at: datetime | None
    acknowledged_at: datetime | None
    shelved: bool = False


def _plant_state(a: AlarmRecord) -> str:
    if a.cleared_at is not None:
        return "CLEARED"
    if a.acked_at is not None:
        return "ACKNOWLEDGED"
    return "ACTIVE"


def _telemetry_state(a: TelemetryAlarmRecord) -> str:
    return a.state


def plant_to_unified(a: AlarmRecord, *, shelved: bool = False) -> UnifiedAlarmOut:
    return UnifiedAlarmOut(
        source="plant",
        source_alarm_id=a.alarm_id,
        composite_id=f"plant:{a.alarm_id}",
        device_id=a.device_id,
        tag_path=a.tag_path,
        parameter_key=None,
        alarm_type=a.kind,
        severity=str(a.severity),
        state=_plant_state(a),
        message=a.message,
        value=a.value,
        raised_at=a.raised_at,
        cleared_at=a.cleared_at,
        acknowledged_at=a.acked_at,
        shelved=shelved,
    )


def telemetry_to_unified(a: TelemetryAlarmRecord) -> UnifiedAlarmOut:
    cleared = a.resolved_at or a.closed_at
    return UnifiedAlarmOut(
        source="telemetry",
        source_alarm_id=a.alarm_id,
        composite_id=f"telemetry:{a.alarm_id}",
        device_id=a.device_id,
        tag_path=None,
        parameter_key=a.parameter_key,
        alarm_type=a.alarm_type,
        severity=a.severity,
        state=_telemetry_state(a),
        message=a.description or a.alarm_type,
        value=a.triggering_value,
        raised_at=a.triggered_at,
        cleared_at=cleared,
        acknowledged_at=a.acknowledged_at,
    )


def merge_sort_alarms(
    plant: list[UnifiedAlarmOut],
    telemetry: list[UnifiedAlarmOut],
    *,
    sort: str = "raised_at_desc",
) -> list[UnifiedAlarmOut]:
    merged = plant + telemetry
    if sort == "raised_at_asc":
        merged.sort(key=lambda x: x.raised_at)
    else:
        merged.sort(key=lambda x: x.raised_at, reverse=True)
    return merged


def paginate(items: list[Any], offset: int, limit: int) -> list[Any]:
    return items[offset : offset + limit]
