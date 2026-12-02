"""The five clients speak one hub.

1. Engineer dashboard (frontend/)
2. Maker panel (maker/)
3. Customer web app (app/)
4. Flutter, Android and iOS (mobile/)
5. Android WebView shell (android/) — it loads client 3, it does not call /api itself

Every /api path those clients build must exist on the hub, with the method written next to it.
Sign-in is the same POST /api/auth/login. The phone shells look for the same mDNS names the
boards advertise. Persian on the web is B Yekan when installed, otherwise the bundled
Vazirmatn. Latin on the web stays Arial. Flutter ships Vazirmatn so a phone draws it.
"""

from __future__ import annotations

import re
from pathlib import Path

from tests.frontend.test_mobile_api import normalize as dart_normalize
from tests.frontend.test_mobile_api import routes, used

ROOT = Path(__file__).resolve().parents[2]

METHOD = re.compile(r"""method:\s*['"](GET|POST|PUT|PATCH|DELETE)['"]""")


def _js_string(text: str, i: int) -> tuple[str, int] | None:
    """The JS string at i, with ${...} kept as text so a nested template does not end it."""
    quote = text[i]
    if quote not in "'\"`":
        return None
    i += 1
    out: list[str] = []
    while i < len(text):
        c = text[i]
        if c == "\\":
            if i + 1 < len(text):
                out.append(text[i + 1])
            i += 2
            continue
        if quote == "`" and text.startswith("${", i):
            out.append("${")
            i += 2
            depth = 1
            while i < len(text) and depth:
                if text[i] in "'\"`":
                    inner = _js_string(text, i)
                    if inner is None:
                        return None
                    out.append(inner[0])
                    i = inner[1]
                    continue
                if text[i] == "{":
                    depth += 1
                elif text[i] == "}":
                    depth -= 1
                    if depth == 0:
                        out.append("}")
                        i += 1
                        break
                out.append(text[i])
                i += 1
            continue
        if c == quote:
            return "".join(out), i + 1
        out.append(c)
        i += 1
    return None


def _skip(text: str, i: int) -> int:
    while i < len(text) and text[i] in " \t\r\n":
        i += 1
    return i


def _method_after(text: str, i: int) -> str:
    """GET, unless the options object after the path says otherwise."""
    i = _skip(text, i)
    if i >= len(text) or text[i] != ",":
        return "GET"
    i = _skip(text, i + 1)
    if i >= len(text) or text[i] != "{":
        return "GET"
    depth = 0
    end = i
    for j in range(i, min(len(text), i + 4000)):
        if text[j] == "{":
            depth += 1
        elif text[j] == "}":
            depth -= 1
            if depth == 0:
                end = j
                break
    found = METHOD.search(text[i:end])
    return found.group(1) if found else "GET"


def normalize(path: str) -> str:
    out: list[str] = []
    i = 0
    while i < len(path):
        if path.startswith("${", i):
            depth = 0
            j = i + 1
            while j < len(path):
                if path[j] == "{":
                    depth += 1
                elif path[j] == "}":
                    depth -= 1
                    if depth == 0:
                        j += 1
                        break
                j += 1
            if not out or out[-1] == "/":
                out.append("X")
            i = j
            continue
        out.append(path[i])
        i += 1
    path = "".join(out).split("?")[0]
    if not path.startswith("/"):
        path = "/" + path
    return path.rstrip("/") or "/"


def js_calls(folder: str) -> list[tuple[str, str, str]]:
    out = []
    for file in (ROOT / folder).rglob("*.js"):
        text = file.read_text(encoding="utf-8")
        i = 0
        while True:
            j = text.find("api(", i)
            if j < 0:
                break
            i = j + 4
            if j > 0 and (text[j - 1].isalnum() or text[j - 1] in "_.$"):
                continue
            k = _skip(text, i)
            if k >= len(text) or text[k] not in "'\"`":
                continue
            first = _js_string(text, k)
            if first is None:
                continue
            value, k = first
            if folder == "frontend":
                if value.startswith("api/"):
                    out.append((_method_after(text, k), normalize(value), file.name))
                continue
            k = _skip(text, k)
            if k >= len(text) or text[k] != ",":
                continue
            k = _skip(text, k + 1)
            if k >= len(text) or text[k] not in "'\"`":
                continue
            second = _js_string(text, k)
            if second and second[0].startswith("/api/"):
                out.append((value, normalize(second[0]), file.name))
    return out


def missing(table, calls) -> list[str]:
    bad = []
    for method, path, file in calls:
        hits = [methods for methods, pattern, _ in table if pattern.match(path)]
        if not hits:
            if method is None and any(raw.startswith(path + "/") for _, _, raw in table):
                continue
            bad.append(f"{file}: {method or '?'} {path}")
        elif method and not any(method in m for m in hits):
            bad.append(f"{file}: {method} {path} (method)")
    return bad


def test_engineer_maker_and_customer_web_call_only_hub_routes() -> None:
    table = routes()
    assert len(table) > 100
    calls = js_calls("frontend") + js_calls("maker") + js_calls("app")
    assert len(calls) > 80
    bad = missing(table, calls)
    assert not bad, "a web client calls a route the hub does not have:\n" + "\n".join(bad)


def test_flutter_calls_only_hub_routes() -> None:
    bad = missing(routes(), [(m, dart_normalize(p), f) for m, p, f in used()])
    assert not bad, "Flutter calls a route the hub does not have:\n" + "\n".join(bad)


def test_the_four_signed_in_clients_share_login() -> None:
    want = ("POST", "/api/auth/login")
    assert any((m, p) == want for m, p, _ in js_calls("frontend"))
    assert any((m, p) == want for m, p, _ in js_calls("maker"))
    assert any((m, p) == want for m, p, _ in js_calls("app"))
    assert any(m == "POST" and dart_normalize(p) == "/api/auth/login" for m, p, _ in used())


def test_customer_surfaces_share_the_write_and_device_routes() -> None:
    """Engineer, customer web, and Flutter write through the same control route."""
    need = {("POST", "/api/control/write"), ("GET", "/api/platform/my/devices")}
    web = {(m, p) for m, p, _ in js_calls("app")}
    engineer = {(m, p) for m, p, _ in js_calls("frontend")}
    dart = {(m, dart_normalize(p)) for m, p, _ in used()}
    assert ("POST", "/api/control/write") in engineer
    assert need <= web
    assert need <= dart


def test_android_shell_is_the_customer_web_app() -> None:
    main = (ROOT / "android/app/src/main/java/ir/titiswitch/app/MainActivity.java").read_text(
        encoding="utf-8")
    assert "customerApp(" in main
    assert '.path("/app/")' in main
    assert "web.loadUrl(customerApp(server))" in main
    assert "customerApp(input.getText()" in main
    for rel in ("values/strings.xml", "values-en/strings.xml"):
        text = (ROOT / "android/app/src/main/res" / rel).read_text(encoding="utf-8")
        assert "/app/" in text


def test_phones_and_boards_share_mdns_names() -> None:
    hub = (ROOT / "firmware/esp32-hub/net.cpp").read_text(encoding="utf-8")
    relay = (ROOT / "firmware/TiTiRelay8/local.cpp").read_text(encoding="utf-8")
    inputs = (ROOT / "firmware/TiTiInput8/local.cpp").read_text(encoding="utf-8")
    android = (ROOT / "android/app/src/main/java/ir/titiswitch/app/LocalBridge.java").read_text(
        encoding="utf-8")
    flutter = (ROOT / "mobile/lib/core/discover_io.dart").read_text(encoding="utf-8")
    ios = (ROOT / "mobile/ios/Runner/Info.plist").read_text(encoding="utf-8")
    assert 'addService("titihub", "tcp"' in hub
    assert 'addService("titiswitch", "tcp"' in relay
    assert 'addService("titiswitch", "tcp"' in inputs
    assert 'queryService("titihub", "tcp"' in relay
    assert 'queryService("titihub", "tcp"' in inputs
    assert '"_titihub._tcp."' in android
    assert '"_titiswitch._tcp."' in android
    assert "'_titihub._tcp.local'" in flutter
    assert "'_titiswitch._tcp.local'" in flutter
    assert "<string>_titihub._tcp</string>" in ios
    assert "<string>_titiswitch._tcp</string>" in ios


def test_web_and_flutter_share_b_yekan_and_arial() -> None:
    for rel in ("frontend/css/app.css", "app/css/app.css", "maker/css/maker.css"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert 'font-family: "Persian UI"' in text
        assert 'local("B Yekan")' in text
        assert "Vazirmatn-Regular.woff2" in text
        assert '"Persian UI", Arial' in text
    theme = (ROOT / "mobile/lib/ui/theme.dart").read_text(encoding="utf-8")
    assert "fontFamily: 'Vazirmatn'" in theme
    assert "['Arial', 'B Yekan']" in theme


def test_customer_web_and_flutter_share_translations() -> None:
    for lang in ("fa", "en"):
        app = (ROOT / "app" / "i18n" / f"{lang}.json").read_bytes()
        mobile = (ROOT / "mobile" / "assets" / "i18n" / f"{lang}.json").read_bytes()
        assert mobile == app
