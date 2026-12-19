"""Where a device secret may travel without TLS.

HTTPS is always accepted. Clear text (HTTP, or MQTT without TLS) is accepted only for a
literal private, loopback or link-local address, or the name ``localhost``. A hostname on
clear text is refused: the device cannot know that it still points at the plant.
"""

from __future__ import annotations

import ipaddress
from urllib.parse import urlparse


def private_host(host: str) -> bool:
    name = host.strip().strip("[]").lower()
    if name == "localhost":
        return True
    try:
        ip = ipaddress.ip_address(name)
    except ValueError:
        return False
    return bool(ip.is_private or ip.is_loopback or ip.is_link_local)


def cleartext_url_ok(url: str) -> bool:
    if url.startswith("https://"):
        return True
    if not url.startswith("http://"):
        return False
    parsed = urlparse(url)
    if parsed.username or parsed.password or not parsed.hostname:
        return False
    return private_host(parsed.hostname)
