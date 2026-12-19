"""Phase 7 REST: telemetry history, thresholds, alarms, events (platform devices)."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field

from backend.api.platform import OrgQuery, _my_orgs, _my_rows
from backend.deps import ServicesDep, client_addr, require
from backend.errors import Invalid, NotFound
from backend.platform_live import publish_telemetry_alarm
from backend.rbac import Principal
from hub.drivers.base import utcnow
from hub.platform.devices import PLATFORM_SITE, platform_tag_path
from hub.storage.telemetry_hub import DeviceEventRecord, TelemetryAlarmRecord, ThresholdRecord

router = APIRouter(prefix="/api/platform/my", tags=["telemetry"])
Viewer = Annotated[Principal, Depends(require("device.view"))]
Operator = Annotated[Principal, Depends(require("device.operate"))]
AlarmOp = Annotated[Principal, Depends(require("device.operate"))]
MAX_LIMIT = 2000


async def _device_ids(svc: ServicesDep, p: Principal, org: str | None) -> list[str]:
    orgs = await _my_orgs(svc, p, org)
    return [r.device_id for r in await _my_rows(svc, p, orgs, limit=500)] if orgs else []


async def _owns(svc: ServicesDep, p: Principal, device_id: str, org: str | None) -> None:
    if device_id not in await _device_ids(svc, p, org):
        raise NotFound("device not found")


def _window(start: datetime | None, end: datetime | None) -> tuple[datetime, datetime]:
    end = end or utcnow()
    start = start or end - timedelta(hours=24)
    if start >= end:
        raise Invalid("start must be before end", code="invalid_range")
    if end - start > timedelta(days=366):
        raise Invalid("at most one year", code="invalid_range")
    return start, end


class ThresholdIn(BaseModel):
    parameter_key: str = Field(min_length=1, max_length=64, pattern=r"^[a-z][a-z0-9_]+$")
    condition_type: str
    enabled: bool = True
    priority: int = Field(default=100, ge=0, le=999)
    upper_bound: float | None = None
    lower_bound: float | None = None
    digital_equals: bool | None = None
    duration_s: int = Field(default=0, ge=0)
    hysteresis: float = Field(default=0, ge=0)
    severity: str = "warning"
    description: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


def _validate_threshold(body: ThresholdIn) -> None:
    allowed = {"upper", "lower", "equals", "greater", "less", "in_range", "out_range", "digital"}
    if body.condition_type not in allowed:
        raise Invalid("invalid condition_type", code="invalid_threshold")
    if body.condition_type in {"upper", "greater"} and body.upper_bound is None:
        raise Invalid("upper_bound required", code="invalid_threshold")
    if body.condition_type in {"lower", "less"} and body.lower_bound is None:
        raise Invalid("lower_bound required", code="invalid_threshold")
    if body.condition_type in {"equals", "digital"} and body.digital_equals is None:
        raise Invalid("digital_equals required", code="invalid_threshold")
    if body.condition_type in {"in_range", "out_range"} and (
            body.lower_bound is None or body.upper_bound is None):
        raise Invalid("lower and upper bound required", code="invalid_threshold")
    if body.severity not in {"info", "warning", "major", "critical"}:
        raise Invalid("invalid severity", code="invalid_threshold")


@router.get("/devices/{device_id}/telemetry/latest")
async def latest_telemetry(device_id: str, svc: ServicesDep, p: Viewer, org: OrgQuery = None,
                           keys: Annotated[list[str] | None, Query()] = None) -> dict[str, Any]:
    await _owns(svc, p, device_id, org)
    prefix = f"{PLATFORM_SITE}.devices.{device_id}."
    if keys:
        paths = [prefix + k for k in keys]
    else:
        paths = [t for t in svc.hub.tags if t.startswith(prefix)]
    out = {}
    for path in paths:
        s = svc.hub.latest.get(path)
        if s is not None:
            out[path.removeprefix(prefix)] = {
                "value": s.value, "ts": s.timestamp.isoformat(),
                "received_at": s.received_at.isoformat() if s.received_at else None,
                "quality": str(s.quality)}
    return {"device_id": device_id, "values": out}


@router.get("/devices/{device_id}/telemetry/history")
async def telemetry_history(device_id: str, svc: ServicesDep, p: Viewer, org: OrgQuery = None,
                            parameter_key: str = Query(min_length=1),
                            start: datetime | None = None, end: datetime | None = None,
                            limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = 1000
                            ) -> dict[str, Any]:
    await _owns(svc, p, device_id, org)
    path = platform_tag_path(device_id, parameter_key)
    if path not in svc.hub.tags:
        raise NotFound("no such parameter")
    s, e = _window(start, end)
    points = await svc.store.history(path, s, e, limit)
    return {"device_id": device_id, "parameter_key": parameter_key, "points": points}


@router.get("/telemetry/accounting")
async def telemetry_accounting(svc: ServicesDep, p: Viewer, org: OrgQuery = None) -> dict[str, Any]:
    if svc.telemetry_hub is None:
        return {"outcomes": {}}
    return svc.telemetry_hub.accounting.model_dump()


@router.get("/devices/{device_id}/telemetry/config")
async def device_config(device_id: str, svc: ServicesDep, p: Viewer, org: OrgQuery = None) -> Any:
    await _owns(svc, p, device_id, org)
    return await svc.store.telemetry_hub.get_config(device_id) or {}


@router.post("/devices/{device_id}/thresholds", response_model=ThresholdRecord)
async def create_threshold(device_id: str, body: ThresholdIn, svc: ServicesDep, p: Operator,
                           request: Request, org: OrgQuery = None) -> ThresholdRecord:
    await _owns(svc, p, device_id, org)
    _validate_threshold(body)
    row = await svc.store.telemetry_hub.create_threshold(
        body.model_dump() | {"device_id": device_id})
    await svc.store.add_auth_audit(
        "threshold_created", p.username, user_id=p.user_id,
        client_addr=client_addr(request),
        detail={"device_id": device_id, "threshold_id": row.threshold_id},
    )
    return row


@router.get("/devices/{device_id}/thresholds", response_model=list[ThresholdRecord])
async def list_thresholds(device_id: str, svc: ServicesDep, p: Viewer,
                          org: OrgQuery = None) -> list[ThresholdRecord]:
    await _owns(svc, p, device_id, org)
    return await svc.store.telemetry_hub.list_thresholds(device_id)


@router.patch("/devices/{device_id}/thresholds/{threshold_id}", response_model=ThresholdRecord)
async def patch_threshold(device_id: str, threshold_id: int, body: ThresholdIn, svc: ServicesDep,
                          p: Operator, request: Request, org: OrgQuery = None) -> ThresholdRecord:
    await _owns(svc, p, device_id, org)
    _validate_threshold(body)
    row = await svc.store.telemetry_hub.update_threshold(
        threshold_id, device_id, body.model_dump(exclude_unset=True))
    if row is None:
        raise NotFound("threshold not found")
    await svc.store.add_auth_audit("threshold_updated", p.username, user_id=p.user_id,
                                   client_addr=client_addr(request),
                                   detail={"device_id": device_id, "threshold_id": threshold_id})
    return row


@router.delete("/devices/{device_id}/thresholds/{threshold_id}", status_code=204)
async def delete_threshold(device_id: str, threshold_id: int, svc: ServicesDep, p: Operator,
                           request: Request, org: OrgQuery = None) -> None:
    await _owns(svc, p, device_id, org)
    if not await svc.store.telemetry_hub.delete_threshold(threshold_id, device_id):
        raise NotFound("threshold not found")
    await svc.store.add_auth_audit("threshold_deleted", p.username, user_id=p.user_id,
                                   client_addr=client_addr(request),
                                   detail={"device_id": device_id, "threshold_id": threshold_id})


@router.get("/alarms", response_model=list[TelemetryAlarmRecord])
async def list_alarms(svc: ServicesDep, p: Viewer, org: OrgQuery = None, active_only: bool = True,
                      limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = 200,
                      since: datetime | None = None) -> list[TelemetryAlarmRecord]:
    ids = await _device_ids(svc, p, org)
    return await svc.store.telemetry_hub.list_alarms(ids or None, active_only=active_only,
                                                     limit=limit, since=since)


@router.get("/devices/{device_id}/alarms", response_model=list[TelemetryAlarmRecord])
async def device_alarms(device_id: str, svc: ServicesDep, p: Viewer, org: OrgQuery = None,
                        active_only: bool = True,
                        limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = 200
                        ) -> list[TelemetryAlarmRecord]:
    await _owns(svc, p, device_id, org)
    return await svc.store.telemetry_hub.list_alarms([device_id], active_only=active_only,
                                                     limit=limit, since=None)


@router.post(
    "/devices/{device_id}/alarms/{alarm_id}/acknowledge",
    response_model=TelemetryAlarmRecord,
)
async def acknowledge_alarm(device_id: str, alarm_id: int, svc: ServicesDep, p: AlarmOp,
                            request: Request, org: OrgQuery = None) -> TelemetryAlarmRecord:
    await _owns(svc, p, device_id, org)
    row = await svc.store.telemetry_hub.transition_alarm(
        alarm_id, device_id, "ACKNOWLEDGED", user_id=p.user_id, now=utcnow())
    if row is None:
        raise NotFound("alarm not found or not ackable")
    await svc.store.add_auth_audit("telemetry_alarm_acknowledged", p.username, user_id=p.user_id,
                                   client_addr=client_addr(request),
                                   detail={"alarm_id": alarm_id, "device_id": device_id})
    publish_telemetry_alarm(svc.hub, device_id=device_id, alarm_id=alarm_id, action="acknowledged",
                            state=row.state, parameter_key=row.parameter_key, severity=row.severity)
    return row


@router.post("/devices/{device_id}/alarms/{alarm_id}/resolve", response_model=TelemetryAlarmRecord)
async def resolve_alarm(device_id: str, alarm_id: int, svc: ServicesDep, p: Operator,
                        request: Request, org: OrgQuery = None) -> TelemetryAlarmRecord:
    await _owns(svc, p, device_id, org)
    row = await svc.store.telemetry_hub.transition_alarm(
        alarm_id, device_id, "RESOLVED", now=utcnow())
    if row is None:
        raise NotFound("alarm not found")
    await svc.store.add_auth_audit("telemetry_alarm_resolved", p.username, user_id=p.user_id,
                                   client_addr=client_addr(request),
                                   detail={"alarm_id": alarm_id, "device_id": device_id})
    publish_telemetry_alarm(svc.hub, device_id=device_id, alarm_id=alarm_id, action="resolved",
                            state=row.state, parameter_key=row.parameter_key, severity=row.severity)
    return row


@router.post("/devices/{device_id}/alarms/{alarm_id}/close", response_model=TelemetryAlarmRecord)
async def close_alarm(device_id: str, alarm_id: int, svc: ServicesDep, p: AlarmOp,
                      request: Request, org: OrgQuery = None) -> TelemetryAlarmRecord:
    await _owns(svc, p, device_id, org)
    row = await svc.store.telemetry_hub.transition_alarm(
        alarm_id, device_id, "CLOSED", now=utcnow())
    if row is None:
        raise NotFound("alarm not found")
    await svc.store.add_auth_audit("telemetry_alarm_closed", p.username, user_id=p.user_id,
                                   client_addr=client_addr(request),
                                   detail={"alarm_id": alarm_id, "device_id": device_id})
    publish_telemetry_alarm(svc.hub, device_id=device_id, alarm_id=alarm_id, action="closed",
                            state=row.state, parameter_key=row.parameter_key, severity=row.severity)
    return row


@router.get("/alarms/statistics")
async def alarm_statistics(svc: ServicesDep, p: Viewer, org: OrgQuery = None) -> dict[str, int]:
    ids = await _device_ids(svc, p, org)
    return await svc.store.telemetry_hub.alarm_stats(ids) if ids else {}


@router.get("/events", response_model=list[DeviceEventRecord])
async def list_events(svc: ServicesDep, p: Viewer, org: OrgQuery = None,
                      event_type: str | None = None, severity: str | None = None,
                      since: datetime | None = None,
                      limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = 500,
                      ) -> list[DeviceEventRecord]:
    ids = await _device_ids(svc, p, org)
    return await svc.store.telemetry_hub.list_events(ids or None, event_type, severity, since,
                                                     limit)


@router.get("/devices/{device_id}/state-history")
async def state_history(device_id: str, svc: ServicesDep, p: Viewer, org: OrgQuery = None,
                        kind: str | None = None,
                        limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = 200) -> dict[str, Any]:
    await _owns(svc, p, device_id, org)
    rows = await svc.store.telemetry_hub.state_history(device_id, kind, limit)
    return {"device_id": device_id, "history": rows}
