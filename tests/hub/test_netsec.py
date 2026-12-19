"""Clear-text device secrets stay on private addresses."""

from hub.netsec import cleartext_url_ok, private_host


def test_https_and_private_http_are_allowed() -> None:
    assert cleartext_url_ok("https://cloud.example/ingest")
    assert cleartext_url_ok("http://192.168.1.20")
    assert cleartext_url_ok("http://10.0.0.5:8080/api")
    assert cleartext_url_ok("http://127.0.0.1")
    assert private_host("localhost")
    assert private_host("172.16.0.1")
    assert private_host("169.254.1.1")


def test_a_public_cleartext_address_is_refused() -> None:
    assert not cleartext_url_ok("http://1.2.3.4/ingest")
    assert not cleartext_url_ok("http://cloud.example/ingest")
    assert not private_host("8.8.8.8")
    assert not cleartext_url_ok("ftp://192.168.1.1")
