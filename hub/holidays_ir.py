"""Official Iranian holidays from time.ir, with timestamp.ir when time.ir does not answer.

The solar holidays are already fixed in hub.jalali. This fetches one Jalali year and keeps every
holiday that is not just the name of a weekday. Fridays are already off in the calendar. A day
the organization has added by hand is left as it is (the caller skips a stored day).

Both sites require a key, and neither key belongs in the repository:

* ``HUB_TIME_IR_API_KEY`` — https://api.time.ir, sent as ``x-api-key``
* ``HUB_TIMESTAMP_IR_API_KEY`` — https://api.timestamp.ir/v1, sent as ``X-API-Key``

time.ir is asked first, one month at a time. timestamp.ir (``/v1/holidays``) is used when the
time.ir key is unset or time.ir fails. A free timestamp.ir plan allows a month, not a whole
year in one call, so the year is twelve month calls there too.
"""

from __future__ import annotations

import asyncio
import os
from datetime import date

import httpx

from hub import jalali

TIME_IR = "https://api.time.ir/v1/event/fa/events/calendar"
TIMESTAMP_IR = "https://api.timestamp.ir/v1"
ENV_TIME = "HUB_TIME_IR_API_KEY"
ENV_STAMP = "HUB_TIMESTAMP_IR_API_KEY"
_WEEKDAYS = set(jalali.WEEKDAYS_FA)


class CalendarError(OSError):
    """Neither calendar returned a usable year."""


def _keep(name: object) -> str | None:
    text = str(name or "").strip()
    if not text or text in _WEEKDAYS:
        return None
    return text


def from_time(payload: dict) -> list[tuple[int, int, str]]:
    """``(jalali month, day, title)`` from one time.ir month (``data.event_list``)."""
    grouped: dict[tuple[int, int], list[str]] = {}
    data = payload.get("data") if isinstance(payload.get("data"), dict) else {}
    for event in data.get("event_list") or []:
        if not event.get("is_holiday"):
            continue
        title = _keep(event.get("title"))
        if title is None:
            continue
        key = (int(event["jalali_month"]), int(event["jalali_day"]))
        bucket = grouped.setdefault(key, [])
        if title not in bucket:
            bucket.append(title)
    return [(month, day, " / ".join(names)) for (month, day), names in sorted(grouped.items())]


def from_timestamp(payload: dict) -> list[tuple[int, int, str]]:
    """``(jalali month, day, title)`` from one timestamp.ir month (``events``)."""
    grouped: dict[tuple[int, int], list[str]] = {}
    for event in payload.get("events") or []:
        if not event.get("is_holiday"):
            continue
        title = _keep(event.get("title"))
        if title is None:
            continue
        parts = str(event.get("jalali_date") or "").split("-")
        if len(parts) != 3:
            continue
        key = (int(parts[1]), int(parts[2]))
        bucket = grouped.setdefault(key, [])
        if title not in bucket:
            bucket.append(title)
    return [(month, day, " / ".join(names)) for (month, day), names in sorted(grouped.items())]


def _gregorian(year: int, rows: list[tuple[int, int, str]]) -> list[tuple[date, str]]:
    out = [(jalali.to_gregorian(year, month, day), title) for month, day, title in rows]
    out.sort(key=lambda item: item[0])
    return out


async def _time_year(year: int, client: httpx.AsyncClient, key: str, base: str
                     ) -> list[tuple[date, str]]:
    limit = asyncio.Semaphore(4)

    async def one(month: int) -> list[tuple[int, int, str]]:
        async with limit:
            response = await client.get(
                base, params={"year": year, "month": month, "day": 0,
                              "base1": 0, "base2": 1, "base3": 2},
                headers={"x-api-key": key, "Accept": "application/json"})
        response.raise_for_status()
        return from_time(response.json())

    parts = await asyncio.gather(*(one(month) for month in range(1, 13)))
    return _gregorian(year, [row for part in parts for row in part])


async def _stamp_year(year: int, client: httpx.AsyncClient, key: str, base: str
                      ) -> list[tuple[date, str]]:
    root = base.rstrip("/")
    rows: list[tuple[int, int, str]] = []
    # The free plan allows 10 calls a minute, so the twelve months are not fired at once.
    for month in range(1, 13):
        response = await client.get(
            f"{root}/holidays", params={"year": year, "month": month},
            headers={"X-API-Key": key, "Accept": "application/json"})
        response.raise_for_status()
        rows.extend(from_timestamp(response.json()))
    return _gregorian(year, rows)


async def fetch_year(year: int, client: httpx.AsyncClient, *,
                     time_key: str | None = None, stamp_key: str | None = None,
                     time_base: str = TIME_IR, stamp_base: str = TIMESTAMP_IR
                     ) -> list[tuple[date, str]]:
    """``(gregorian day, title)`` for the official holidays of one Jalali year.

    time.ir is the source. timestamp.ir is the replacement when time.ir has no key or
    does not answer. ``time_key`` / ``stamp_key`` override the environment (tests).
    """
    if time_key is None:
        time_key = os.environ.get(ENV_TIME, "")
    if stamp_key is None:
        stamp_key = os.environ.get(ENV_STAMP, "")
    time_key = time_key.strip()
    stamp_key = stamp_key.strip()
    reasons: list[str] = []
    if time_key:
        try:
            return await _time_year(year, client, time_key, time_base)
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            reasons.append(f"time.ir: {exc}")
    else:
        reasons.append("time.ir: HUB_TIME_IR_API_KEY is unset")
    if stamp_key:
        try:
            return await _stamp_year(year, client, stamp_key, stamp_base)
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            reasons.append(f"timestamp.ir: {exc}")
    else:
        reasons.append("timestamp.ir: HUB_TIMESTAMP_IR_API_KEY is unset")
    raise CalendarError("; ".join(reasons))
