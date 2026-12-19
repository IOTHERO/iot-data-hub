"""S1-018 / S2: API rate limits are in-memory per hub-api process (not shared across nodes)."""

from __future__ import annotations

from backend.guards import RateLimiter


def test_rate_limiters_are_independent_per_process_instance() -> None:
    a = RateLimiter(2)
    b = RateLimiter(2)
    assert a.check("1.2.3.4") == 0
    assert a.check("1.2.3.4") == 0
    assert a.check("1.2.3.4") > 0
    assert b.check("1.2.3.4") == 0
