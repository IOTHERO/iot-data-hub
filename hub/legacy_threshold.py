"""Interpret Hero ``{deviceId}_threshold`` MQTT JSON and sync to ``telemetry_thresholds``.

Evaluation always uses ``telemetry_thresholds``. Legacy attributes are stored in
``device_telemetry_config.threshold_legacy`` and may create rows tagged with
``metadata.origin = legacy_mqtt`` when no API-defined row exists for that parameter.
"""

from __future__ import annotations

import logging
from typing import Any

log = logging.getLogger(__name__)

ORIGIN_LEGACY = "legacy_mqtt"


def parse_legacy_rules(raw: Any) -> dict[str, dict[str, Any]] | None:
    """Return parameter_key -> threshold fields, or None if invalid."""
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        log.warning("legacy threshold: expected object, got %s", type(raw).__name__)
        return None
    rules: dict[str, dict[str, Any]] = {}
    for key, spec in raw.items():
        if not isinstance(key, str) or not key.replace("_", "").isalnum():
            log.warning("legacy threshold: bad parameter key %r", key)
            continue
        body = _rule_body(spec)
        if body is None:
            log.warning("legacy threshold: invalid rule for %s", key)
            continue
        rules[key] = body
    return rules


def _rule_body(spec: Any) -> dict[str, Any] | None:
    if isinstance(spec, (int, float)):
        return {"condition_type": "upper", "upper_bound": float(spec), "severity": "warning"}
    if not isinstance(spec, dict):
        return None
    if "digital" in spec:
        return {
            "condition_type": "digital",
            "digital_equals": bool(spec["digital"]),
            "severity": str(spec.get("severity", "warning")),
        }
    upper = spec.get("upper", spec.get("max", spec.get("high")))
    lower = spec.get("lower", spec.get("min", spec.get("low")))
    if upper is not None and lower is not None:
        return {
            "condition_type": "in_range",
            "lower_bound": float(lower),
            "upper_bound": float(upper),
            "severity": str(spec.get("severity", "warning")),
        }
    if upper is not None:
        return {
            "condition_type": "upper",
            "upper_bound": float(upper),
            "severity": str(spec.get("severity", "warning")),
        }
    if lower is not None:
        return {
            "condition_type": "lower",
            "lower_bound": float(lower),
            "severity": str(spec.get("severity", "warning")),
        }
    return None
