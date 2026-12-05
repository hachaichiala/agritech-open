import pytest

from irrigation.calculations import calibrate_soil_moisture_sensor


def test_sensor_calibration_recovers_linear_reference_relation():
    result = calibrate_soil_moisture_sensor([
        {"sensor_reading": 100, "reference_vwc": 0.1},
        {"sensor_reading": 200, "reference_vwc": 0.2},
        {"sensor_reading": 300, "reference_vwc": 0.3},
    ])
    assert result["equation"]["slope"] == pytest.approx(0.001)
    assert result["equation"]["intercept"] == pytest.approx(0)
    assert result["fit"]["r_squared"] == pytest.approx(1)
    assert result["fit"]["root_mean_square_error_vwc"] == pytest.approx(0)


def test_sensor_calibration_supports_negative_slope():
    result = calibrate_soil_moisture_sensor([
        {"sensor_reading": 1, "reference_vwc": 0.3},
        {"sensor_reading": 2, "reference_vwc": 0.2},
        {"sensor_reading": 3, "reference_vwc": 0.1},
    ])
    assert result["equation"]["slope"] == pytest.approx(-0.1)
    assert result["fit"]["r_squared"] == pytest.approx(1)


def test_predictions_outside_physical_range_are_reported_not_clipped():
    result = calibrate_soil_moisture_sensor([
        {"sensor_reading": 0, "reference_vwc": 0.0},
        {"sensor_reading": 1, "reference_vwc": 0.0},
        {"sensor_reading": 2, "reference_vwc": 1.0},
    ])
    assert result["fit"]["predictions_outside_physical_vwc_range_count"] == 1


def test_constant_reference_vwc_has_no_r_squared_value():
    result = calibrate_soil_moisture_sensor([
        {"sensor_reading": 1, "reference_vwc": 0.2},
        {"sensor_reading": 2, "reference_vwc": 0.2},
        {"sensor_reading": 3, "reference_vwc": 0.2},
    ])
    assert result["fit"]["r_squared"] is None


@pytest.mark.parametrize(
    "pairs",
    [
        [],
        [{"sensor_reading": 1, "reference_vwc": 0.1}],
        [
            {"sensor_reading": 1, "reference_vwc": 0.1},
            {"sensor_reading": 1, "reference_vwc": 0.2},
            {"sensor_reading": 1, "reference_vwc": 0.3},
        ],
        [
            {"sensor_reading": 1, "reference_vwc": -0.1},
            {"sensor_reading": 2, "reference_vwc": 0.2},
            {"sensor_reading": 3, "reference_vwc": 0.3},
        ],
        [
            {"sensor_reading": 1, "reference_vwc": 0.1},
            {"sensor_reading": 2, "reference_vwc": 1.1},
            {"sensor_reading": 3, "reference_vwc": 0.3},
        ],
    ],
)
def test_invalid_sensor_calibration_pairs_are_rejected(pairs):
    with pytest.raises(ValueError):
        calibrate_soil_moisture_sensor(pairs)


def test_boolean_and_non_finite_sensor_readings_are_rejected():
    with pytest.raises(ValueError):
        calibrate_soil_moisture_sensor([
            {"sensor_reading": True, "reference_vwc": 0.1},
            {"sensor_reading": 2, "reference_vwc": 0.2},
            {"sensor_reading": 3, "reference_vwc": 0.3},
        ])
    with pytest.raises(ValueError):
        calibrate_soil_moisture_sensor([
            {"sensor_reading": 1, "reference_vwc": 0.1},
            {"sensor_reading": float("inf"), "reference_vwc": 0.2},
            {"sensor_reading": 3, "reference_vwc": 0.3},
        ])
