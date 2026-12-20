"""Phase 5.1 signature policy, USB authorization, and the firmware text that enforces it."""

from __future__ import annotations

from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
    PublicFormat,
)

from hub.firmware_sign import ENV, PUBLIC_ENV, ota_decision, public_key_hex, sign_digest
from simulators.factory_board import FactoryBoard

ROOT = Path(__file__).resolve().parents[2]


def _pinned(monkeypatch) -> tuple[str, bytes]:
    key = Ed25519PrivateKey.generate()
    private = key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()).decode()
    public = key.public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo).decode()
    monkeypatch.setenv(ENV, private)
    monkeypatch.setenv(PUBLIC_ENV, public)
    digest = b"\x02" * 32
    pub = public_key_hex()
    assert pub and len(pub) == 64
    return pub, digest


def test_unsigned_firmware_is_refused_when_no_key_is_registered() -> None:
    assert ota_decision("", b"\x00" * 32, None) == "no_key"
    assert ota_decision("ab" * 31, b"\x00" * 32, None) == "no_key"
    assert ota_decision("zz" * 32, b"\x00" * 32, "00" * 64) == "signature"


def test_a_missing_or_wrong_signature_is_refused(monkeypatch) -> None:
    pub, digest = _pinned(monkeypatch)
    assert ota_decision(pub, digest, None) == "signature"
    assert ota_decision(pub, digest, "00" * 64) == "signature"
    assert ota_decision(pub, digest, sign_digest(b"\x11" * 32) or "") == "signature"
    assert ota_decision("zz" + "ab" * 31, digest, "00" * 64) == "signature"


def test_a_matching_signature_is_accepted_and_a_changed_digest_is_not(monkeypatch) -> None:
    pub, digest = _pinned(monkeypatch)
    signature = sign_digest(digest)
    assert signature and ota_decision(pub, digest, signature) == "ok"
    changed = bytes([digest[0] ^ 0x01]) + digest[1:]
    assert ota_decision(pub, changed, signature) == "signature"


def test_the_three_firmwares_fail_closed_on_a_missing_key() -> None:
    paths = [
        ROOT / "firmware" / "esp32-hub" / "broker.cpp",
        ROOT / "firmware" / "TiTiRelay8" / "hubapi.cpp",
        ROOT / "firmware" / "TiTiInput8" / "hubapi.cpp",
    ]
    for path in paths:
        text = path.read_text(encoding="utf-8")
        assert "no_key" in text
        assert "if (!pubHex || strlen(pubHex) != 64) return \"no_key\";" in text or \
            "if (!pub || strlen(pub) != 64) return \"no_key\";" in text


def test_portal_backups_omit_secrets_and_login_locks() -> None:
    for name in ("TiTiRelay8", "TiTiInput8"):
        portal = (ROOT / "firmware" / name / "portal.cpp").read_text(encoding="utf-8")
        assert "toJson(settings::cur, d.to<JsonObject>(), false)" in portal
        assert "PORTAL_MAX_FAILS" in portal and "must_change" in portal
        assert "no_key" in portal
    hub = (ROOT / "firmware" / "esp32-hub" / "portal.cpp").read_text(encoding="utf-8")
    assert "settingsJson(false)" in hub and "registryJson(false)" in hub
    assert "must_change" in hub and "failures >= 5" in hub
    assert "no_key" in hub


def test_public_cleartext_is_refused_in_the_firmware_sources() -> None:
    hub = (ROOT / "firmware" / "esp32-hub" / "settings.cpp").read_text(encoding="utf-8")
    assert 'return "cloud.tls"' in hub
    gsm = (ROOT / "firmware" / "esp32-hub" / "gsm.cpp").read_text(encoding="utf-8")
    assert "hostIsPrivate" in gsm and "!S.cloudTls" in gsm
    for name in ("TiTiRelay8", "TiTiInput8"):
        text = (ROOT / "firmware" / name / "settings.cpp").read_text(encoding="utf-8")
        assert "privateHost" in text and "cleartextUrlOk" in text
        console = (ROOT / "firmware" / name / f"{name}.ino").read_text(encoding="utf-8")
        assert "authNonce[0] = 0" in console and "refused: locked" in console


def test_usb_identity_commands_need_a_fresh_nonce() -> None:
    board = FactoryBoard()
    assert "auth" in board.run("secret planted")[0]
    assert board.saved.secret == ""
    nonce = board.run("nonce")[0].split()[1]
    assert board.run(f"auth wrong {nonce}") == ["refused: password"]
    assert "auth" in board.run("id d1")[0]
    nonce = board.run("nonce")[0].split()[1]
    assert board.run(f"auth admin {nonce}") == ["unlocked"]
    assert board.run("secret planted") == ["secret set"]
    assert board.run(f"auth admin {nonce}") == ["refused: password"]
    assert "auth" in board.run("id d1")[0]


def test_five_wrong_usb_passwords_lock_the_console() -> None:
    board = FactoryBoard()
    last = ""
    for _ in range(5):
        nonce = board.run("nonce")[0].split()[1]
        last = board.run(f"auth wrong {nonce}")[0]
    assert last == "refused: locked"
    nonce = board.run("nonce")[0].split()[1]
    assert board.run(f"auth admin {nonce}") == ["refused: locked"]
    assert "auth" in board.run("factory yes")[0]
