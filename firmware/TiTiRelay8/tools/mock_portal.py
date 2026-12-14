"""Development stand-in for the Relay-8 portal: serves data/ and fakes the /api the firmware offers,
so the web UI can be looked at and clicked through without a board.

    python tools/mock_portal.py [port]      (admin password: admin)

There is no WebSocket here: the page falls back to polling /api/state, as it does on a board
when the socket is down.
"""

from __future__ import annotations

import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

DATA = Path(__file__).resolve().parent.parent / "data"
T0 = time.time()
TOKEN = "0123456789abcdef0123456789abcdef"

SETTINGS = {
    "deviceName": "TiTi Relay-8",
    "mode": 1,
    "wifi": {
        "nets": [{"ssid": "Office-WiFi", "passSet": True}, {"ssid": "", "passSet": False}],
        "dhcp": True, "netMode": 0, "ip": "0.0.0.0", "gateway": "0.0.0.0",
        "subnet": "255.255.255.0", "dns1": "0.0.0.0", "dns2": "0.0.0.0",
        "hostname": "titi-r8-a1b2", "ntp": "pool.ntp.org",
    },
    "servers": [
        {"enabled": i == 0, "proto": 0, "name": f"Server {i + 1}",
         "host": "mqtt.example.com" if i == 0 else "",
         "port": 8883 if i == 0 else 1883, "tls": i == 0,
         "user": "d4k2m9q7x3p5r8t1v6w0" if i == 0 else "",
         "passSet": i == 0, "clientId": "", "prefix": "", "keepalive": 30, "qos": 1}
        for i in range(4)
    ],
    "deviceId": "d4k2m9q7x3p5r8t1v6w0",
    "telemetryS": 30,
    "apiUrl": "https://mqtt.example.com",
    "localEnabled": True,
    "otaEnabled": True,
    "link": {"timeoutS": 30, "action": 0, "mask": 0, "ignoreHub": False},
    "mb": {"addr": 1, "baud": 9600, "parity": 0, "stopBits": 1, "respDelayMs": 0, "swap": False,
           "wordSwap": False, "base": [0, 0, 0, 0], "lenient": False},
    "relays": {
        "minIntervalMs": 100, "staggerMs": 30,
        "items": [{"name": f"Relay {i + 1}", "powerOn": 0, "interlock": 0, "fitted": True}
                  for i in range(8)],
    },
    "system": {"logLevel": 2, "apPassSet": True, "adminDefault": True},
    "caSet": False,
}

relays = 0
pulsing = 0
walk = -1
LOG: list[list] = []


def add_log(level: int, text: str) -> None:
    LOG.append([int(time.time() - T0), level, text])
    del LOG[:-30]


def state() -> dict:
    return {
        "t": "state", "relays": relays, "pulsing": pulsing, "fitted": 0xFF,
        "cycles": [0] * 8, "addr": 1, "cfg": False, "up": int(time.time() - T0),
        "heap": 148000, "minHeap": 121000, "safe": False, "reset": "power-on", "boots": 7,
        "walk": walk,
        "wifi": {"st": "connected", "ip": "192.168.1.50", "ssid": "Office-WiFi", "rssi": -58,
                 "lan": False, "cable": False, "lanFitted": True},
        "mqttTest": "", "clients": 1, "localKey": True, "rules": 0, "rulesVer": "",
        "log": LOG[-8:],
    }


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_a) -> None:
        pass

    def _send(self, code: int, body: bytes, ctype: str = "application/json") -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj: dict, code: int = 200) -> None:
        self._send(code, json.dumps(obj).encode())

    def _authed(self) -> bool:
        return self.headers.get("X-Auth") == TOKEN

    def do_GET(self) -> None:
        url = urlparse(self.path)
        p = url.path
        if p == "/api/info":
            return self._json({"fw": "1.0.0", "model": "TR8-CPU", "name": SETTINGS["deviceName"],
                               "mac": "AA:BB:CC:DD:A1:B2"})
        if p.startswith("/api/"):
            if not self._authed():
                return self._json({"error": "login"}, 401)
            if p == "/api/settings":
                return self._json(SETTINGS)
            if p == "/api/state":
                return self._json(state())
            if p == "/api/label":
                return self._json({"qr": "https://example.com/claim/ABC123/xyz",
                                   "serial": "TR8-0001"})
            if p == "/api/backup":
                body = json.dumps(
                    {**SETTINGS, "model": "TR8-CPU", "fw": "1.0.0"}, indent=2).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Disposition",
                                 "attachment; filename=titi-relay8-backup.json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if p == "/api/scan":
                if "fresh" in url.query:
                    return self._json({"running": True})
                return self._json({"nets": [
                    {"ssid": "Office-WiFi", "rssi": -58, "ch": 6, "lock": True},
                    {"ssid": "Home", "rssi": -72, "ch": 11, "lock": True},
                ]})
            return self._json({"error": "not found"}, 404)
        rel = "index.html" if p in ("/", "") else p.lstrip("/")
        f = (DATA / rel).resolve()
        if DATA not in f.parents and f != DATA / "index.html" or not f.is_file():
            return self._send(404, b"not found", "text/plain")
        ctype = {".html": "text/html; charset=utf-8", ".js": "text/javascript",
                 ".woff2": "font/woff2"}.get(f.suffix, "application/octet-stream")
        self._send(200, f.read_bytes(), ctype)

    def do_POST(self) -> None:
        global relays, pulsing, walk
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b"{}"
        try:
            body = json.loads(raw or b"{}")
        except ValueError:
            body = {}
        p = urlparse(self.path).path
        if p == "/api/login":
            if body.get("password") == "admin":
                return self._json({"token": TOKEN, "adminDefault": True})
            return self._json({"error": "password"}, 403)
        if not self._authed():
            return self._json({"error": "login"}, 401)
        if p == "/api/settings":
            for k, v in body.items():
                if isinstance(v, dict) and isinstance(SETTINGS.get(k), dict):
                    SETTINGS[k].update(v)
                else:
                    SETTINGS[k] = v
            add_log(2, "cfg: settings saved")
            return self._json({"ok": True})
        if p == "/api/restore":
            for k, v in body.items():
                if k in ("deviceName", "model", "fw"):
                    continue
                if isinstance(v, dict) and isinstance(SETTINGS.get(k), dict):
                    SETTINGS[k].update(v)
                else:
                    SETTINGS[k] = v
            add_log(2, "cfg: restored")
            return self._json({"ok": True})
        if p == "/api/relay":
            if "all" in body:
                relays = 0xFF if body["all"] else 0
            elif "mask" in body:
                relays = int(body["mask"]) & 0xFF
            else:
                i = int(body.get("r", -1))
                if not 0 <= i < 8:
                    return self._json({"error": "invalid"}, 400)
                if body.get("pulseMs"):
                    pulsing |= 1 << i
                    relays |= 1 << i
                elif body.get("on"):
                    relays |= 1 << i
                else:
                    relays &= ~(1 << i)
                    pulsing &= ~(1 << i)
            walk = -1
            add_log(2, f"relay: mask {relays:08b}")
            return self._json({"ok": True})
        if p == "/api/action":
            action = body.get("do")
            if action == "walk":
                walk = 0
            elif action == "walkStop":
                walk = -1
                relays = 0
            elif action == "factory" and body.get("confirm") != "RESET":
                return self._json({"error": "confirm"}, 400)
            add_log(2, f"portal: action {action}")
            return self._json({"ok": True})
        return self._json({"ok": True})


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8082
    print(f"Relay-8 mock portal on http://127.0.0.1:{port}/  (password: admin)")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
