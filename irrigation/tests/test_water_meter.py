import pytest

from irrigation.calculations import assess_water_meter_accuracy


def test_meter_accuracy_reports_error_and_correction_factor():
    result = assess_water_meter_accuracy(100, 101.02, 1.0, 2.0)
    assert result["meter"]["indicated_volume_m3"] == pytest.approx(1.02)
    assert result["assessment"]["error_percent"] == pytest.approx(2)
    assert result["assessment"]["status"] == "within_tolerance"
    assert result["correction"]["multiplicative_correction_factor"] == pytest.approx(1 / 1.02)
    assert result["correction"]["corrected_volume_estimate_m3"] == pytest.approx(1)


def test_under_and_over_registering_are_distinguished():
    under = assess_water_meter_accuracy(0, 0.95, 1.0, 2)
    over = assess_water_meter_accuracy(0, 1.05, 1.0, 2)
    assert under["assessment"]["status"] == "under_registering"
    assert over["assessment"]["status"] == "over_registering"


def test_exact_tolerance_boundary_is_accepted():
    result = assess_water_meter_accuracy(0, 1.02, 1.0, 2)
    assert result["assessment"]["within_tolerance"] is True


@pytest.mark.parametrize(
    "kwargs, message",
    [
        ({"meter_start_reading_m3": -1}, "Starting meter"),
        ({"meter_end_reading_m3": 0}, "Ending meter"),
        ({"reference_volume_m3": 0}, "Reference volume"),
        ({"acceptable_error_percent": -1}, "Acceptable error"),
    ],
)
def test_invalid_meter_accuracy_inputs_are_rejected(kwargs, message):
    values = {
        "meter_start_reading_m3": 10,
        "meter_end_reading_m3": 11,
        "reference_volume_m3": 1,
        "acceptable_error_percent": 2,
    }
    values.update(kwargs)
    with pytest.raises(ValueError, match=message):
        assess_water_meter_accuracy(**values)


def test_decreasing_meter_reading_is_rejected():
    with pytest.raises(ValueError, match="must exceed"):
        assess_water_meter_accuracy(11, 10, 1)


def test_boolean_and_non_finite_inputs_are_rejected():
    with pytest.raises(ValueError):
        assess_water_meter_accuracy(True, 2, 1)
    with pytest.raises(ValueError):
        assess_water_meter_accuracy(0, float("inf"), 1)
