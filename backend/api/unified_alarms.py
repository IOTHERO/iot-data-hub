"""Unified read-only alarm list (plant YAML engine + platform telemetry thresholds)."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from backend.api.data import _alarm_visible
from backend.api.platform import _my_orgs, _my_rows
from backend.deps import ServicesDep, require
from backend.errors import Invalid
from backend.rbac import Principal
from backend.unified_alarms import (
    merge_sort_alarms,
    paginate,
    plant_to_unified,
    telemetry_to_unified,
)
from hub.drivers.base import utcnow

router = APIRouter(tags=["alarms"])
Viewer = Annotated[Principal, Depends(require("device.view"))]


async def _platform_device_ids(svc: ServicesDep, p: Principal) -> list[str]:
    orgs = await _my_orgs(svc, p, None)
    if not orgs:
        return []
    return [r.device_id for r in await _my_rows(svc, p, orgs, limit=2000)]


@router.get("/api/alarms/unified")
async def list_unified_alarms(
    svc: ServicesDep,
    p: Viewer,
    device_id: str | None = None,
    since: datetime | None = None,
    until: datetime | None = None,
    active_only: bool = False,
    source: str | None = Query(None, pattern="^(plant|telemetry)$"),
    sort: str = Query("raised_at_desc", pattern="^(raised_at_desc|raised_at_asc)$"),
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=2000)] = 200,
) -> dict:
    if until is not None and since is not None and since >= until:
        raise Invalid("since must be before until", code="invalid_range")
    shelves = await svc.store.shelves(utcnow())
    plant_rows: list = []
    if source in (None, "plant"):
        history = await svc.store.alarm_history(since, limit=5000)
        for a in history:
            if not _alarm_visible(svc, p, a):
                continue
            if device_id and a.device_id != device_id:
                continue
            if until and a.raised_at >= until:
                continue
            if active_only and a.cleared_at is not None and a.acked_at is not None:
                continue
            if active_only and a.cleared_at is not None:
                continue
            shelf = shelves.get(a.source)
            plant_rows.append(
                plant_to_unified(a, shelved=shelf is not None),
            )
    telemetry_rows: list = []
    if source in (None, "telemetry"):
        platform_ids = await _platform_device_ids(svc, p)
        if device_id:
            if device_id not in platform_ids:
                platform_ids = []
            else:
                platform_ids = [device_id]
        if platform_ids:
            rows = await svc.store.telemetry_hub.list_alarms(
                platform_ids, active_only=active_only, limit=5000, since=since,
            )
            for a in rows:
                if until and a.triggered_at >= until:
                    continue
                telemetry_rows.append(telemetry_to_unified(a))
    merged = merge_sort_alarms(plant_rows, telemetry_rows, sort=sort)
    page = paginate(merged, offset, limit)
    return {
        "total": len(merged),
        "offset": offset,
        "limit": limit,
        "alarms": page,
    }
