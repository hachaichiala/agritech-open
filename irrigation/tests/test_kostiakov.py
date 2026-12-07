import pytest

from irrigation.calculations import fit_kostiakov_infiltration_model


def test_kostiakov_fit_recovers_known_coefficients():
    result = fit_kostiakov_infiltration_model([
        {"time_hours": 1, "cumulative_infiltration_mm": 20},
        {"time_hours": 4, "cumulative_infiltration_mm": 40},
        {"time_hours": 9, "cumulative_infiltration_mm": 60},
    ])
    assert result["model"]["coefficient_k_mm_per_hour_power_a"] == pytest.approx(20)
    assert result["model"]["exponent_a"] == pytest.approx(0.5)
    assert result["fit"]["r_squared_log_space"] == pytest.approx(1)
    assert result["fit"]["measurements"][1]["predicted_infiltration_rate_mm_h"] == pytest.approx(5)


def test_kostiakov_fit_sorts_measurements_by_time():
    result = fit_kostiakov_infiltration_model([
        {"time_hours": 9, "cumulative_infiltration_mm": 60},
        {"time_hours": 1, "cumulative_infiltration_mm": 20},
        {"time_hours": 4, "cumulative_infiltration_mm": 40},
    ])
    assert [item["time_hours"] for item in result["fit"]["measurements"]] == [1, 4, 9]


@pytest.mark.parametrize(
    "measurements",
    [
        [],
        [{"time_hours": 1, "cumulative_infiltration_mm": 20}],
        [
            {"time_hours": 1, "cumulative_infiltration_mm": 20},
            {"time_hours": 1, "cumulative_infiltration_mm": 30},
            {"time_hours": 2, "cumulative_infiltration_mm": 40},
        ],
        [
            {"time_hours": 1, "cumulative_infiltration_mm": 20},
            {"time_hours": 2, "cumulative_infiltration_mm": 10},
            {"time_hours": 3, "cumulative_infiltration_mm": 40},
        ],
        [
            {"time_hours": 1, "cumulative_infiltration_mm": 20},
            {"time_hours": 2, "cumulative_infiltration_mm": 20},
            {"time_hours": 3, "cumulative_infiltration_mm": 20},
        ],
    ],
)
def test_invalid_kostiakov_measurements_are_rejected(measurements):
    with pytest.raises(ValueError):
        fit_kostiakov_infiltration_model(measurements)


def test_non_finite_measurements_are_rejected():
    with pytest.raises(ValueError):
        fit_kostiakov_infiltration_model([
            {"time_hours": 1, "cumulative_infiltration_mm": 20},
            {"time_hours": float("inf"), "cumulative_infiltration_mm": 30},
            {"time_hours": 3, "cumulative_infiltration_mm": 40},
        ])


def test_non_finite_predicted_values_are_rejected():
    with pytest.raises(ValueError):
        fit_kostiakov_infiltration_model([
            {"time_hours": 1e-308, "cumulative_infiltration_mm": 1e308},
            {"time_hours": 1, "cumulative_infiltration_mm": 1e308},
            {"time_hours": 1e308, "cumulative_infiltration_mm": 1e308},
        ])
