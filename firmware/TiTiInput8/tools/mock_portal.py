"""Development stand-in for the Input-8 portal: serves data/ and fakes the /api the firmware offers,
so the web UI can be looked at and clicked through without a board.

    python tools/mock_portal.py [port]      (admin password: admin)

The inputs change by themselves every few seconds (input 1 and 5 first); open
/api/mock/toggle?i=3 to flip input 3 by hand. There is no WebSocket here: the page falls back to
polling /api/state, as it does on a board when the socket is down.
"""

from __future__ import annotations

import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

DATA = Path(__file__).resolve().parent.parent / "data"
T0 = time.time()
TOKEN = "0123456789abcdef0123456789abcdef"

SETTINGS = {
    "deviceName": "TiTi Input-8",
    "mode": 1,
    "wifi": {
        "nets": [{"ssid": "Office-WiFi", "passSet": True}, {"ssid": "", "passSet": False}],
        "dhcp": True, "netMode": 0, "ip": "0.0.0.0", "gateway": "0.0.0.0",
        "subnet": "255.255.255.0", "dns1": "0.0.0.0", "dns2": "0.0.0.0",
        "hostname": "titi-i8-a1b2", "ntp": "pool.ntp.org",
    },
    "servers": [
        {"enabled": i == 0, "proto": 0, "name": f"Server {i + 1}", "host": "mqtt.example.com" if i == 0 else "",
         "port": 8883 if i == 0 else 1883, "tls": i == 0, "user": "d4k2m9q7x3p5r8t1v6w0" if i == 0 else "",
         "passSet": i == 0, "clientId": "", "prefix": "", "keepalive": 30, "qos": 1}
        for i in range(4)
    ],
    "deviceId": "d4k2m9q7x3p5r8t1v6w0",
    "telemetryS": 30,
    "apiUrl": "https://mqtt.example.com",
    "localEnabled": True,
    "otaEnabled": True,
    "link": {"ignoreHub": False},
    "mb": {"addr": 1, "baud": 9600, "parity": 0, "stopBits": 1, "respDelayMs": 0, "swap": False,
           "wordSwap": False, "base": [0, 0, 0, 0], "lenient": False},
    "inputs": {
        "debounceMs": 20, "activeHigh": 0, "pull": 1,
        "items": [{"name": n, "fitted": True} for n in
                  ["Door", "Window", "Motion", "Smoke", "Pump fault", "Tank low", "Flow pulse", "Spare"]],
    },
    "system": {"logLevel": 2, "apPassSet": True, "adminDefault": True},
    "caSet": False,
}

bits = 0b00010001           # input 1 and 5 active
activations = [3, 0, 12, 0, 1, 0, 4096, 0]
LOG: list[list] = []
log_seq = 0


def add_log(level: int, text: str) -> None:
    global log_seq
    log_seq += 1
    LOG.append([int(time.time() - T0), level, text])
    del LOG[:-30]


def flip(i: int) -> None:
    global bits
    bits ^= 1 << i
    if bits >> i & 1:
        activations[i] += 1
    on = bits >> i & 1
    add_log(2, f"input: {SETTINGS['inputs']['items'][i]['name']} {'ON' if on else 'OFF'}")


def state(with_log: bool) -> dict:
    d = {
        "t": "state", "inputs": bits, "activations": list(activations), "addr": 1, "cfg": False,
        "up": int(time.time() - T0), "heap": 148000, "minHeap": 121000, "safe": False,
        "reset": "power-on", "boots": 7,
        "wifi": {"st": "connected", "ip": "192.168.1.60", "ssid": "Office-WiFi", "rssi": -58,
                 "lan": False, "cable": False, "lanFitted": True},
        "mqttTest": "", "clients": 1, "localKey": True, "rules": 0, "rulesVer": "",
    }
    if with_log:
        d["log"] = LOG[-8:]
    return d


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_a) -> None:        # quiet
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
            return self._json({"fw": "1.0.0", "model": "TI8-CPU", "name": SETTINGS["deviceName"],
                               "mac": "AA:BB:CC:DD:A1:B2"})
        if p == "/api/mock/toggle":
            flip(int(parse_qs(url.query).get("i", ["0"])[0]) % 8)
            return self._json({"ok": True, "inputs": bits})
        if p.startswith("/api/"):
            if not self._authed():
                return self._json({"error": "login"}, 401)
            if p == "/api/settings":
                return self._json(SETTINGS)
            if p == "/api/state":
                return self._json(state(True))
            if p == "/api/label":
                return self._json({"qr": "https://example.com/claim/ABC123/xyz", "serial": "TI8-0001"})
            if p == "/api/scan":
                return self._json({"nets": [{"ssid": "Office-WiFi", "rssi": -58, "secure": True}]})
            return self._json({"error": "not found"}, 404)
        rel = "index.html" if p in ("/", "") else p.lstrip("/")
        f = (DATA / rel).resolve()
        if DATA not in f.parents and f != DATA / "index.html" or not f.is_file():
            return self._send(404, b"not found", "text/plain")
        ctype = {".html": "text/html; charset=utf-8", ".js": "text/javascript",
                 ".woff2": "font/woff2"}.get(f.suffix, "application/octet-stream")
        self._send(200, f.read_bytes(), ctype)

    def do_POST(self) -> None:
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b"{}"
        try:
            body = json.loads(raw or b"{}")
        except ValueError:
            body = {}
        p = urlparse(self.path).path
        if p == "/api/login":
            if body.get("password") == "admin":
                return self._json({"token": TOKEN})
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
        if p == "/api/action":
            add_log(2, f"portal: action {body.get('do')}")
            return self._json({"ok": True})
        if p == "/api/relay":                 # the Input-8 firmware has no such route
            return self._json({"error": "not found"}, 404)
        return self._json({"ok": True})


def drift() -> None:
    """Flip a quiet input now and then so the live view shows something."""
    import threading

    def run() -> None:
        i = 0
        while True:
            time.sleep(4)
            flip((i * 3 + 1) % 8)
            i += 1

    threading.Thread(target=run, daemon=True).start()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8081
    drift()
    print(f"Input-8 mock portal on http://127.0.0.1:{port}/  (password: admin)")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
