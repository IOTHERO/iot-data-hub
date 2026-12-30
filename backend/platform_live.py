"""Server-sent event payloads for the customer platform stream (additive bus events)."""

from __future__ import annotations

from typing import Any


def publish_telemetry_alarm(
    hub: Any,
    *,
    device_id: str,
    alarm_id: int,
    action: str,
    state: str,
    parameter_key: str | None = None,
    severity: str | None = None,
) -> None:
    hub.bus.publish(
        {
            "type": "telemetry_alarm",
            "device_id": device_id,
            "alarm_id": alarm_id,
            "action": action,
            "state": state,
            "parameter_key": parameter_key,
            "severity": severity,
            "composite_id": f"telemetry:{alarm_id}",
            "source": "telemetry",
        }
    )


def publish_platform_event(
    hub: Any,
    *,
    device_id: str | None,
    event_type: str,
    description: str,
    severity: str = "info",
    metadata: dict | None = None,
) -> None:
    hub.bus.publish(
        {
            "type": "platform_event",
            "device_id": device_id,
            "event_type": event_type,
            "description": description,
            "severity": severity,
            "metadata": metadata or {},
        }
    )
