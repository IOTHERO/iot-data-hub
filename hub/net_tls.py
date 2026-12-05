"""TLS context for the protocols that can carry it (Modbus/TCP Security, IEC 62351-3).

The CA file path comes from an environment variable, never from the device YAML.
"""

from __future__ import annotations

import os
import ssl


def client_context(ca_file_env: str | None) -> ssl.SSLContext:
    cafile = os.environ.get(ca_file_env) if ca_file_env else None
    if ca_file_env and not cafile:
        raise OSError(f"environment variable {ca_file_env} is not set (CA file for TLS)")
    ctx = ssl.create_default_context(cafile=cafile or None)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    return ctx
