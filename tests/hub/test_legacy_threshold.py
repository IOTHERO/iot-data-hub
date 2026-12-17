from hub.legacy_threshold import ORIGIN_LEGACY, parse_legacy_rules


def test_parse_scalar_upper() -> None:
    rules = parse_legacy_rules({"power": 10.0})
    assert rules
    assert rules["power"]["condition_type"] == "upper"
    assert rules["power"]["upper_bound"] == 10.0


def test_parse_dict_bounds() -> None:
    rules = parse_legacy_rules({"temp": {"min": 1.0, "max": 9.0}})
    assert rules and rules["temp"]["condition_type"] == "in_range"


def test_invalid_top_level() -> None:
    assert parse_legacy_rules([]) is None


def test_origin_constant() -> None:
    assert ORIGIN_LEGACY == "legacy_mqtt"
