import pytest

from irrigation.calculations import analyze_filter_pressure_drop_trend


def test_increasing_filter_pressure_trend_projects_threshold_time():
    result = analyze_filter_pressure_drop_trend([
        {"date": "2025-01-01", "differential_pressure_bar": 0.2, "flow_m3_h": 10},
        {"date": "2025-01-11", "differential_pressure_bar": 0.3, "flow_m3_h": 10},
        {"date": "2025-01-21", "differential_pressure_bar": 0.4, "flow_m3_h": 10},
    ], cleaning_threshold_bar=0.6)
    trend = result["trend"]
    assert trend["slope_bar_per_day"] == pytest.approx(0.01)
    assert trend["projected_days_to_cleaning_threshold"] == pytest.approx(20)
    assert trend["status"] == "increasing_pressure_drop"


def test_threshold_already_reached_reports_immediate_cleaning():
    result = analyze_filter_pressure_drop_trend([
        {"date": "2025-01-01", "differential_pressure_bar": 0.4, "flow_m3_h": 10},
        {"date": "2025-01-11", "differential_pressure_bar": 0.5, "flow_m3_h": 10},
        {"date": "2025-01-21", "differential_pressure_bar": 0.6, "flow_m3_h": 10},
    ], cleaning_threshold_bar=0.6)
    assert result["trend"]["projected_days_to_cleaning_threshold"] == 0
    assert result["trend"]["status"] == "cleaning_threshold_reached"


def test_non_increasing_filter_pressure_has_no_threshold_projection():
    result = analyze_filter_pressure_drop_trend([
        {"date": "2025-01-01", "differential_pressure_bar": 0.4, "flow_m3_h": 10},
        {"date": "2025-01-11", "differential_pressure_bar": 0.3, "flow_m3_h": 10},
        {"date": "2025-01-21", "differential_pressure_bar": 0.2, "flow_m3_h": 10},
    ], cleaning_threshold_bar=0.6)
    assert result["trend"]["projected_days_to_cleaning_threshold"] is None
    assert result["trend"]["status"] == "not_increasing"


@pytest.mark.parametrize(
    "measurements",
    [
        [],
        [{"date": "2025-01-01", "differential_pressure_bar": 0.2, "flow_m3_h": 10}],
        [
            {"date": "2025-01-01", "differential_pressure_bar": 0.2, "flow_m3_h": 10},
            {"date": "2025-01-01", "differential_pressure_bar": 0.3, "flow_m3_h": 10},
            {"date": "2025-01-21", "differential_pressure_bar": 0.4, "flow_m3_h": 10},
        ],
        [
            {"date": "2025-01-01", "differential_pressure_bar": 0.2, "flow_m3_h": 10},
            {"date": "2025-01-11", "differential_pressure_bar": 0.3, "flow_m3_h": 10},
            {"date": "2025-01-21", "differential_pressure_bar": 0.4, "flow_m3_h": 20},
        ],
    ],
)
def test_invalid_filter_pressure_history_is_rejected(measurements):
    with pytest.raises(ValueError):
        analyze_filter_pressure_drop_trend(measurements, 0.6)


def test_invalid_cleaning_threshold_is_rejected():
    with pytest.raises(ValueError):
        analyze_filter_pressure_drop_trend([
            {"date": "2025-01-01", "differential_pressure_bar": 0.2, "flow_m3_h": 10},
            {"date": "2025-01-11", "differential_pressure_bar": 0.3, "flow_m3_h": 10},
            {"date": "2025-01-21", "differential_pressure_bar": 0.4, "flow_m3_h": 10},
        ], cleaning_threshold_bar=0)


def test_non_finite_filter_trend_is_rejected():
    with pytest.raises(ValueError):
        analyze_filter_pressure_drop_trend([
            {"date": "2025-01-01", "differential_pressure_bar": 1e308, "flow_m3_h": 10},
            {"date": "2025-01-11", "differential_pressure_bar": 1e-308, "flow_m3_h": 10},
            {"date": "2025-01-21", "differential_pressure_bar": 1e308, "flow_m3_h": 10},
        ], cleaning_threshold_bar=1)


def test_zero_flow_variation_tolerance_accepts_identical_flow_measurements():
    result = analyze_filter_pressure_drop_trend(
        [
            {"date": "2025-01-01", "differential_pressure_bar": 0.2, "flow_m3_h": 10},
            {"date": "2025-01-11", "differential_pressure_bar": 0.3, "flow_m3_h": 10},
            {"date": "2025-01-21", "differential_pressure_bar": 0.4, "flow_m3_h": 10},
        ],
        cleaning_threshold_bar=0.6,
        maximum_flow_variation_percent=0,
    )
    assert result["trend"]["maximum_flow_variation_percent"] == pytest.approx(0)
    assert result["trend"]["allowed_flow_variation_percent"] == 0


def test_zero_flow_variation_tolerance_rejects_any_flow_change():
    measurements = [
        {"date": "2025-01-01", "differential_pressure_bar": 0.2, "flow_m3_h": 10},
        {"date": "2025-01-11", "differential_pressure_bar": 0.3, "flow_m3_h": 10.001},
        {"date": "2025-01-21", "differential_pressure_bar": 0.4, "flow_m3_h": 10},
    ]
    with pytest.raises(ValueError, match="vary beyond"):
        analyze_filter_pressure_drop_trend(
            measurements,
            cleaning_threshold_bar=0.6,
            maximum_flow_variation_percent=0,
        )
