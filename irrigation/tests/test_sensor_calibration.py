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


from irrigation.calculations import apply_soil_moisture_sensor_calibration


def test_apply_sensor_calibration_converts_raw_reading_without_clipping():
    calibration = calibrate_soil_moisture_sensor([
        {"sensor_reading": 100, "reference_vwc": 0.1},
        {"sensor_reading": 200, "reference_vwc": 0.2},
        {"sensor_reading": 300, "reference_vwc": 0.3},
    ])
    assert apply_soil_moisture_sensor_calibration(250, calibration) == pytest.approx(0.25)


@pytest.mark.parametrize("reading", [-100, 2000])
def test_apply_sensor_calibration_rejects_predictions_outside_physical_range(reading):
    calibration = calibrate_soil_moisture_sensor([
        {"sensor_reading": 100, "reference_vwc": 0.1},
        {"sensor_reading": 200, "reference_vwc": 0.2},
        {"sensor_reading": 300, "reference_vwc": 0.3},
    ])
    with pytest.raises(ValueError, match="outside the physical 0..1 range"):
        apply_soil_moisture_sensor_calibration(reading, calibration)


def test_apply_sensor_calibration_rejects_non_finite_raw_reading():
    calibration = calibrate_soil_moisture_sensor([
        {"sensor_reading": 100, "reference_vwc": 0.1},
        {"sensor_reading": 200, "reference_vwc": 0.2},
        {"sensor_reading": 300, "reference_vwc": 0.3},
    ])
    with pytest.raises(ValueError, match="finite number"):
        apply_soil_moisture_sensor_calibration(float("nan"), calibration)


def test_sensor_calibration_accepts_readings_at_calibration_range_boundaries():
    calibration = calibrate_soil_moisture_sensor([
        {"sensor_reading": 100, "reference_vwc": 0.1},
        {"sensor_reading": 200, "reference_vwc": 0.2},
        {"sensor_reading": 300, "reference_vwc": 0.3},
    ])
    assert apply_soil_moisture_sensor_calibration(100, calibration) == pytest.approx(0.1)
    assert apply_soil_moisture_sensor_calibration(300, calibration) == pytest.approx(0.3)


@pytest.mark.parametrize("reading", [99, 301])
def test_sensor_calibration_rejects_extrapolation_outside_measured_range(reading):
    calibration = calibrate_soil_moisture_sensor([
        {"sensor_reading": 100, "reference_vwc": 0.1},
        {"sensor_reading": 200, "reference_vwc": 0.2},
        {"sensor_reading": 300, "reference_vwc": 0.3},
    ])
    with pytest.raises(ValueError, match="outside the calibrated measurement range"):
        apply_soil_moisture_sensor_calibration(reading, calibration)
