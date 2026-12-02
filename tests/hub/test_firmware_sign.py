"""Ed25519 firmware signature, and a rollout wave that does not take every device at once."""

from __future__ import annotations

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
    PublicFormat,
)

from backend.versions import stage_devices
from hub.firmware_sign import ENV, PUBLIC_ENV, sign_image, verify_image


def test_a_signed_image_verifies_and_a_tampered_one_does_not(monkeypatch) -> None:
    key = Ed25519PrivateKey.generate()
    private = key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()).decode()
    public = key.public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo).decode()
    monkeypatch.setenv(ENV, private)
    monkeypatch.setenv(PUBLIC_ENV, public)
    image = b"firmware-bytes"
    signature = sign_image(image)
    assert signature and verify_image(image, signature)
    assert not verify_image(image + b"x", signature)


def test_without_a_key_the_release_stays_unsigned(monkeypatch) -> None:
    monkeypatch.delenv(ENV, raising=False)
    assert sign_image(b"firmware-bytes") is None


def test_a_wave_takes_the_first_devices_by_id() -> None:
    now, later = stage_devices(["d3", "d1", "d2"], 2)
    assert now == ["d1", "d2"] and later == ["d3"]
    assert stage_devices(["d3", "d1"], None) == (["d1", "d3"], [])
