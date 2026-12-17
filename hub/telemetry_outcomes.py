"""Telemetry processing outcomes (Phase 7 traceability)."""

from __future__ import annotations

from enum import StrEnum


class TelemetryOutcome(StrEnum):
    STORED = "STORED"
    FILTERED_BY_DEADBAND = "FILTERED_BY_DEADBAND"
    FILTERED_BY_HEARTBEAT = "FILTERED_BY_HEARTBEAT"
    FILTERED_NO_HISTORY = "FILTERED_NO_HISTORY"
    DUPLICATE = "DUPLICATE"
    INVALID = "INVALID"
    REJECTED = "REJECTED"
    FAILED_TO_PERSIST = "FAILED_TO_PERSIST"
