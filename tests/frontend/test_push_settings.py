"""Customer Web push settings page uses hub push APIs (no secrets in UI)."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PUSH = (ROOT / "app" / "js" / "push_settings.js").read_text(encoding="utf-8")
MAIN = (ROOT / "app" / "js" / "main.js").read_text(encoding="utf-8")


def test_push_settings_routes_and_apis() -> None:
    assert 'api("GET", "/api/platform/my/notification-preferences")' in PUSH
    assert 'api("PUT", "/api/platform/my/notification-preferences"' in PUSH
    assert 'api("GET", "/api/platform/my/push-tokens")' in PUSH
    assert 'api("GET", "/api/platform/my/push-deliveries")' in PUSH
    assert 'case "push-settings"' in MAIN
