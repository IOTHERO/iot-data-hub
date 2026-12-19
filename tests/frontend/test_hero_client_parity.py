"""Web (app/js/hero.js) and Flutter (mobile/lib/hero/) must call the same industrial hub routes."""

from __future__ import annotations

import re
from pathlib import Path

from tests.frontend.test_clients_agree import normalize
from tests.frontend.test_mobile_api import normalize as dart_normalize

ROOT = Path(__file__).resolve().parents[2]
HERO_JS = ROOT / "app" / "js" / "hero.js"
HERO_DART_DIR = ROOT / "mobile" / "lib" / "hero"

# Normalized path prefixes each hero client is expected to use (method checked where fixed).
EXPECTED = {
    ("GET", "/api/alarms/unified"),
    ("POST", "/api/alarms/X/ack"),
    ("GET", "/api/platform/my/summary"),
    ("GET", "/api/platform/my/events"),
    ("GET", "/api/platform/my/views"),
    ("GET", "/api/platform/my/devices/X/commands"),
    ("POST", "/api/platform/my/devices/X/alarms/X/acknowledge"),
}


def _js_api_paths() -> set[tuple[str, str]]:
    text = HERO_JS.read_text(encoding="utf-8")
    out: set[tuple[str, str]] = set()
    for method, path in re.findall(
        r'api\("(GET|POST|PUT|PATCH|DELETE)",\s*`(/api/[^`]+)`', text
    ):
        out.add((method, normalize(path)))
    return out


def _dart_hero_paths() -> set[tuple[str, str]]:
    out: set[tuple[str, str]] = set()
    for dart_file in HERO_DART_DIR.glob("*.dart"):
        text = dart_file.read_text(encoding="utf-8")
        for method, raw in re.findall(r"\.call\(\s*'(GET|POST)',\s*([^)]+)\)", text):
            chunk = raw.strip()
            m = re.search(r"'(/api/[^']*)'", chunk)
            if not m:
                continue
            path = dart_normalize(m.group(1))
            if "devices/$" in chunk or r"/devices/$" in chunk or "deviceId" in chunk:
                path = re.sub(r"/devices/[^/]+", "/devices/X", path)
            if "alarmId" in chunk or r"/alarms/$" in chunk:
                path = re.sub(r"/alarms/[^/]+", "/alarms/X", path)
            out.add((method, path))
        if "unified" in text and "api/alarms" in text:
            out.add(("GET", "/api/alarms/unified"))
        if "platformEvents" in text or "/events" in text:
            out.add(("GET", "/api/platform/my/events"))
        if "/api/platform/my/summary" in text:
            out.add(("GET", "/api/platform/my/summary"))
        if "/api/platform/my/views" in text:
            out.add(("GET", "/api/platform/my/views"))
    return out


def test_hero_web_and_flutter_share_core_routes() -> None:
    js = _js_api_paths()
    dart = _dart_hero_paths()
    assert js, "app/js/hero.js API calls not parsed"
    assert dart, "mobile/lib/hero/api.dart API calls not parsed"
    for pair in EXPECTED:
        assert pair in js, f"web hero missing {pair[0]} {pair[1]}"
        assert pair in dart, f"flutter hero missing {pair[0]} {pair[1]}"


def test_hero_clients_agree_on_unified_alarms_query() -> None:
    js_text = HERO_JS.read_text(encoding="utf-8")
    dart_text = (HERO_DART_DIR / "api.dart").read_text(encoding="utf-8")
    assert "active_only=true" in js_text
    assert "active_only" in dart_text
    assert "hero.active_only" in js_text


def test_hero_ack_routes_by_alarm_source() -> None:
    """Customer hero uses unified list; ack goes to platform or plant API by source."""
    text = HERO_JS.read_text(encoding="utf-8")
    assert "/api/alarms/unified" in text
    assert "/api/platform/my/devices/${a.device_id}/alarms/" in text or (
        "/api/platform/my/devices/" in text and "/alarms/" in text and "acknowledge" in text
    )
    assert 'a.source === "telemetry"' in text
    assert 'a.source === "plant"' in text and "/api/alarms/" in text


def test_hero_alarms_page_fetches_on_mount() -> None:
    """heroAlarms must call draw() once; SSE onHeroLive only refreshes after events."""
    text = HERO_JS.read_text(encoding="utf-8")
    start = text.index("export function heroAlarms")
    end = text.index("export function heroEvents", start)
    section = text[start:end]
    assert "onHeroLive(() => draw())" in section
    assert section.index("draw();") < section.index("onHeroLive(() => draw())")


def test_hero_commands_page_subscribes_to_stream_and_unsubscribes() -> None:
    """heroCommands must mount with draw(), refresh on hero SSE, and drop listener on leave."""
    text = HERO_JS.read_text(encoding="utf-8")
    start = text.index("export function heroCommands")
    end = text.index("export function heroRoute", start)
    section = text[start:end]
    assert "onHeroLive(() => draw())" in section
    assert section.index("draw();") < section.index("onHeroLive(() => draw())")
    assert "page.cleanup" in section and "offLive" in section


def test_handle_hero_stream_includes_command_hint() -> None:
    text = HERO_JS.read_text(encoding="utf-8")
    assert '"command"' in text.split("handleHeroStream")[1].split("export function")[0]
