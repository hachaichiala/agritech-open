import pytest

from irrigation.calculations import analyze_soil_infiltration_test


def test_infiltration_test_calculates_interval_and_late_rates():
    result = analyze_soil_infiltration_test(
        [
            {"time_hours": 0, "cumulative_infiltration_mm": 0},
            {"time_hours": 1, "cumulative_infiltration_mm": 30},
            {"time_hours": 2, "cumulative_infiltration_mm": 45},
            {"time_hours": 3, "cumulative_infiltration_mm": 55},
        ],
        steady_state_intervals=2,
        irrigation_application_rate_mm_h=12,
    )
    assert result["intervals"][0]["average_infiltration_rate_mm_h"] == pytest.approx(30)
    assert result["summary"]["late_test_average_infiltration_rate_mm_h"] == pytest.approx(12.5)
    assert result["application_assessment"]["status"] == "application_rate_within_late_test_rate"


def test_application_rate_above_late_infiltration_rate_is_flagged():
    result = analyze_soil_infiltration_test(
        [
            {"time_hours": 0, "cumulative_infiltration_mm": 0},
            {"time_hours": 1, "cumulative_infiltration_mm": 20},
            {"time_hours": 2, "cumulative_infiltration_mm": 25},
        ],
        irrigation_application_rate_mm_h=10,
    )
    assert result["application_assessment"]["status"] == "potential_surface_accumulation"


def test_zero_increment_interval_is_valid():
    result = analyze_soil_infiltration_test([
        {"time_hours": 0, "cumulative_infiltration_mm": 0},
        {"time_hours": 1, "cumulative_infiltration_mm": 10},
        {"time_hours": 2, "cumulative_infiltration_mm": 10},
    ])
    assert result["intervals"][1]["average_infiltration_rate_mm_h"] == 0


@pytest.mark.parametrize(
    "measurements",
    [
        [],
        [{"time_hours": 0, "cumulative_infiltration_mm": 0}],
        [
            {"time_hours": 1, "cumulative_infiltration_mm": 0},
            {"time_hours": 2, "cumulative_infiltration_mm": 10},
            {"time_hours": 3, "cumulative_infiltration_mm": 15},
        ],
        [
            {"time_hours": 0, "cumulative_infiltration_mm": 1},
            {"time_hours": 1, "cumulative_infiltration_mm": 10},
            {"time_hours": 2, "cumulative_infiltration_mm": 15},
        ],
        [
            {"time_hours": 0, "cumulative_infiltration_mm": 0},
            {"time_hours": 1, "cumulative_infiltration_mm": 10},
            {"time_hours": 1, "cumulative_infiltration_mm": 15},
        ],
        [
            {"time_hours": 0, "cumulative_infiltration_mm": 0},
            {"time_hours": 1, "cumulative_infiltration_mm": 15},
            {"time_hours": 2, "cumulative_infiltration_mm": 10},
        ],
    ],
)
def test_invalid_infiltration_measurement_series_are_rejected(measurements):
    with pytest.raises(ValueError):
        analyze_soil_infiltration_test(measurements)


def test_invalid_steady_interval_count_is_rejected():
    with pytest.raises(ValueError):
        analyze_soil_infiltration_test(
            [
                {"time_hours": 0, "cumulative_infiltration_mm": 0},
                {"time_hours": 1, "cumulative_infiltration_mm": 10},
                {"time_hours": 2, "cumulative_infiltration_mm": 15},
            ],
            steady_state_intervals=3,
        )


def test_invalid_application_rate_is_rejected():
    with pytest.raises(ValueError):
        analyze_soil_infiltration_test(
            [
                {"time_hours": 0, "cumulative_infiltration_mm": 0},
                {"time_hours": 1, "cumulative_infiltration_mm": 10},
                {"time_hours": 2, "cumulative_infiltration_mm": 15},
            ],
            irrigation_application_rate_mm_h=0,
        )


def test_non_finite_measurements_are_rejected():
    with pytest.raises(ValueError):
        analyze_soil_infiltration_test([
            {"time_hours": 0, "cumulative_infiltration_mm": 0},
            {"time_hours": 1, "cumulative_infiltration_mm": float("inf")},
            {"time_hours": 2, "cumulative_infiltration_mm": 15},
        ])
