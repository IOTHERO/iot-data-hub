from backend.mqtt_ingest import _hero_topic, acl_allows


def test_a_device_may_use_hero_attributes_and_rpc_topics() -> None:
    device = "d1abcdefghijklmnopqr"
    assert acl_allows(device, f"v1/device/{device}/attributes", "publish")
    assert acl_allows(device, f"v1/device/{device}/rpc/response/1", "publish")
    assert acl_allows(device, f"v1/device/{device}/rpc/request/9", "subscribe")
    assert not acl_allows(device, "v1/device/other/rpc/request/1", "subscribe")
    assert not acl_allows(device, f"v1/device/{device}/attributes", "subscribe")


def test_hero_topic_parsing() -> None:
    assert _hero_topic("", "v1/device/abc/attributes") == ("abc", "attributes")
    assert _hero_topic("pre/", "pre/v1/device/x/rpc/response/id") == ("x", "rpc_response")


def test_a_device_cannot_cross_publish_or_subscribe_on_titi_topics() -> None:
    mine = "d1abcdefghijklmnopqr"
    other = "d2bbbbbbbbbbbbbbbbbb"
    assert acl_allows(mine, f"d/{mine}/telemetry", "publish")
    assert not acl_allows(mine, f"d/{other}/telemetry", "publish")
    assert not acl_allows(mine, f"d/{other}/cmd", "publish")
    assert acl_allows(mine, f"d/{mine}/cmd", "subscribe")
    assert not acl_allows(mine, f"d/{other}/cmd", "subscribe")
    assert not acl_allows(mine, f"d/{other}/ack", "publish")
