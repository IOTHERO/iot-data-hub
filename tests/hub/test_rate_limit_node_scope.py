"""S1-018 / P14: per-process API and login throttles (not shared across HA nodes)."""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import MagicMock

from backend.auth import AuthService
from backend.guards import RateLimiter
from tests.api.conftest import make_settings


def test_rate_limiters_are_independent_per_process_instance() -> None:
    a = RateLimiter(2)
    b = RateLimiter(2)
    assert a.check("1.2.3.4") == 0
    assert a.check("1.2.3.4") == 0
    assert a.check("1.2.3.4") > 0
    assert b.check("1.2.3.4") == 0


def test_login_ip_failure_buckets_are_per_auth_service_instance() -> None:
    """Failed-login IP windows do not sync across processes (HA / horizontal scale)."""
    now = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
    settings = make_settings(login_ip_max_failures=2, login_ip_window_s=300)
    a = AuthService(MagicMock(), settings, clock=lambda: now)
    b = AuthService(MagicMock(), settings, clock=lambda: now)
    a._note_failure("203.0.113.1", now)  # noqa: SLF001 — throttle bucket contract
    a._note_failure("203.0.113.1", now)  # noqa: SLF001
    assert len(a._recent_failures("203.0.113.1", now) or ()) == 2  # noqa: SLF001
    assert len(b._recent_failures("203.0.113.1", now) or ()) == 0  # noqa: SLF001
