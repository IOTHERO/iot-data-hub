from hub.hero_params import map_attribute_keys


def test_digital_sensor_keys_map_to_input_tags() -> None:
    device = "d1abcdefghijklmnopqr"
    values = {f"{device}_sensors_digital_3": True, f"{device}_sensors_analog_1": 4.2}
    assert map_attribute_keys(device, values) == {"input_3": True, "analog_1": 4.2}


def test_report_interval_and_threshold_keys() -> None:
    device = "d1abcdefghijklmnopqr"
    assert map_attribute_keys(device, {f"{device}_reportInterval": 60}) == {
        "__report_interval__": 60}


def test_relay_keys_map() -> None:
    device = "d1abcdefghijklmnopqr"
    assert map_attribute_keys(device, {f"{device}_relay_4": True}) == {"relay_4": True}


def test_unknown_keys_are_unchanged() -> None:
    assert map_attribute_keys("d1", {"relay_2": False}) == {"relay_2": False}
