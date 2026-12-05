"""Ed25519 signature of a firmware image.

The private key is the PEM in ``HUB_FIRMWARE_SIGNING_KEY`` or the file that variable points
at. When it is unset, a release is stored unsigned and a device that has no pinned public key
still checks the SHA-256. A device that has the public key refuses an image without a
matching signature.
"""

from __future__ import annotations

import os
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import (
    load_pem_private_key,
    load_pem_public_key,
)

ENV = "HUB_FIRMWARE_SIGNING_KEY"
PUBLIC_ENV = "HUB_FIRMWARE_PUBLIC_KEY"


def _pem(value: str) -> bytes:
    text = value.strip()
    if "BEGIN" in text:
        return text.encode()
    path = Path(text)
    if path.is_file():
        return path.read_bytes()
    raise OSError(f"{ENV} is neither a PEM nor a path to a key file")


def signing_key() -> Ed25519PrivateKey | None:
    raw = os.environ.get(ENV, "").strip()
    if not raw:
        return None
    key = load_pem_private_key(_pem(raw), password=None)
    if not isinstance(key, Ed25519PrivateKey):
        raise OSError(f"{ENV} must be an Ed25519 private key")
    return key


def sign_image(image: bytes) -> str | None:
    """Hex signature, or None when the hub has no signing key."""
    key = signing_key()
    if key is None:
        return None
    return key.sign(image).hex()


def public_key() -> Ed25519PublicKey | None:
    raw = os.environ.get(PUBLIC_ENV, "").strip()
    if not raw:
        return None
    text = raw if "BEGIN" in raw else Path(raw).read_text(encoding="utf-8")
    key = load_pem_public_key(text.encode())
    if not isinstance(key, Ed25519PublicKey):
        raise OSError(f"{PUBLIC_ENV} must be an Ed25519 public key")
    return key


def verify_image(image: bytes, signature_hex: str, key: Ed25519PublicKey | None = None) -> bool:
    key = public_key() if key is None else key
    if key is None:
        return False
    try:
        key.verify(bytes.fromhex(signature_hex), image)
    except (InvalidSignature, ValueError):
        return False
    return True
