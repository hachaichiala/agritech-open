import pytest

from irrigation.calculations import calculate_emitter_flow_from_collected_volume


def test_emitter_flow_from_collected_volume_and_time():
    result = calculate_emitter_flow_from_collected_volume(200, 3)
    measurement = result["measurement"]
    assert measurement["collected_volume_l"] == pytest.approx(0.2)
    assert measurement["calculated_emitter_flow_lph"] == pytest.approx(4)
    assert measurement["calculated_emitter_flow_ml_min"] == pytest.approx(200 / 3)


def test_emitter_flow_changes_with_collection_duration():
    fast = calculate_emitter_flow_from_collected_volume(200, 2)
    slow = calculate_emitter_flow_from_collected_volume(200, 4)
    assert fast["measurement"]["calculated_emitter_flow_lph"] == pytest.approx(6)
    assert slow["measurement"]["calculated_emitter_flow_lph"] == pytest.approx(3)


@pytest.mark.parametrize(
    "volume, duration",
    [
        (0, 3),
        (200, 0),
        (-1, 3),
        (200, -1),
        (True, 3),
        (200, float("inf")),
    ],
)
def test_invalid_emitter_collection_measurements_are_rejected(volume, duration):
    with pytest.raises(ValueError):
        calculate_emitter_flow_from_collected_volume(volume, duration)


def test_non_finite_emitter_flow_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_emitter_flow_from_collected_volume(1e308, 1e-308)


def test_non_finite_ml_per_minute_result_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_emitter_flow_from_collected_volume(1e308, 0.5)
