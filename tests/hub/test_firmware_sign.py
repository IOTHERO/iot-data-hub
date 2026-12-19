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
from hub.firmware_sign import ENV, PUBLIC_ENV, sign_digest, sign_image, verify_digest, verify_image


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


def test_the_digest_signature_is_what_a_device_can_check_without_the_image(monkeypatch) -> None:
    import hashlib

    key = Ed25519PrivateKey.generate()
    private = key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()).decode()
    public = key.public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo).decode()
    monkeypatch.setenv(ENV, private)
    monkeypatch.setenv(PUBLIC_ENV, public)
    digest = hashlib.sha256(b"firmware-bytes").digest()
    signature = sign_digest(digest)
    assert signature and verify_digest(digest, signature)
    assert not verify_digest(digest + b"\x00", signature[:64] + signature[64:])
    assert not verify_digest(b"\x00" * 32, signature)


def test_without_a_key_the_release_stays_unsigned(monkeypatch) -> None:
    monkeypatch.delenv(ENV, raising=False)
    assert sign_image(b"firmware-bytes") is None
    assert sign_digest(b"\x00" * 32) is None


def test_a_module_offer_carries_the_digest_signature_when_a_key_is_set(monkeypatch) -> None:
    import hashlib

    from backend.hub_relay import firmware_via_hub

    key = Ed25519PrivateKey.generate()
    private = key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()).decode()
    public = key.public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo).decode()
    monkeypatch.setenv(ENV, private)
    monkeypatch.setenv(PUBLIC_ENV, public)
    digest = hashlib.sha256(b"image").hexdigest()
    offer = {"job_id": "j", "release_id": 3, "version": "1.2.0", "sha256": digest,
             "size": 10, "url": "/fw"}
    msg = firmware_via_hub(offer, "192.168.1.20", hub_id="h1", module_id="m")
    assert verify_digest(bytes.fromhex(digest), msg["p"]["sig"])


def test_a_wave_takes_the_first_devices_by_id() -> None:
    now, later = stage_devices(["d3", "d1", "d2"], 2)
    assert now == ["d1", "d2"] and later == ["d3"]
    assert stage_devices(["d3", "d1"], None) == (["d1", "d3"], [])
