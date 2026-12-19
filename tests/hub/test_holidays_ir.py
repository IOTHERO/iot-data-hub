"""time.ir is the holiday source; timestamp.ir answers when time.ir does not."""

from __future__ import annotations

import httpx
import pytest

from hub.holidays_ir import CalendarError, fetch_year, from_time, from_timestamp
from hub.runtime import run

_FRIDAY = {"title": "جمعه", "is_holiday": True, "jalali_year": 1404,
           "jalali_month": 1, "jalali_day": 3}
_NOWRUZ = {"title": "جشن نوروز", "is_holiday": True, "jalali_year": 1404,
           "jalali_month": 1, "jalali_day": 1}


def test_a_friday_alone_is_not_kept() -> None:
    assert from_time({"data": {"event_list": [_FRIDAY]}}) == []


def test_a_named_holiday_is_kept() -> None:
    found = from_time({"data": {"event_list": [_FRIDAY, _NOWRUZ]}})
    assert found == [(1, 1, "جشن نوروز")]


def test_timestamp_uses_the_jalali_date() -> None:
    payload = {"success": True, "events": [
        {"title": "جمعه", "is_holiday": True, "jalali_date": "1404-01-03"},
        {"title": "عید فطر", "is_holiday": True, "jalali_date": "1404-01-11"},
        {"title": "یادبود", "is_holiday": False, "jalali_date": "1404-01-12"},
    ]}
    assert from_timestamp(payload) == [(1, 11, "عید فطر")]


def test_fetch_year_asks_time_ir_and_skips_the_fallback() -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.host)
        assert request.headers["x-api-key"] == "time-key"
        if request.url.host == "api.time.ir" and request.url.params.get("month") == "1":
            return httpx.Response(200, json={"data": {"event_list": [_NOWRUZ]}})
        return httpx.Response(200, json={"data": {"event_list": []}})

    async def go() -> list:
        transport = httpx.MockTransport(handler)
        async with httpx.AsyncClient(transport=transport) as client:
            return await fetch_year(1404, client, time_key="time-key", stamp_key="stamp-key")

    found = run(go())
    assert len(found) == 1
    assert found[0][1] == "جشن نوروز"
    assert all("timestamp.ir" not in url for url in seen)
    assert len(seen) == 12


def test_fetch_year_uses_timestamp_when_time_ir_refuses() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        host = request.url.host
        if host == "api.time.ir":
            return httpx.Response(401, text="API key is not valid.")
        assert request.headers["x-api-key"] == "stamp-key"
        if request.url.params.get("month") == "1":
            return httpx.Response(200, json={"events": [
                {"title": "جشن نوروز", "is_holiday": True, "jalali_date": "1404-01-01"}]})
        return httpx.Response(200, json={"events": []})

    async def go() -> list:
        transport = httpx.MockTransport(handler)
        async with httpx.AsyncClient(transport=transport) as client:
            return await fetch_year(
                1404, client, time_key="time-key", stamp_key="stamp-key",
                time_base="https://api.time.ir/v1/event/fa/events/calendar",
                stamp_base="https://api.timestamp.ir/v1")

    found = run(go())
    assert len(found) == 1
    assert found[0][1] == "جشن نوروز"


def test_fetch_year_fails_clearly_when_both_keys_are_missing() -> None:
    async def go() -> None:
        transport = httpx.MockTransport(lambda request: httpx.Response(500))
        async with httpx.AsyncClient(transport=transport) as client:
            await fetch_year(1404, client, time_key="", stamp_key="")

    with pytest.raises(CalendarError, match="HUB_TIME_IR_API_KEY"):
        run(go())
