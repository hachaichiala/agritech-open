import pytest

from irrigation.calculations import analyze_irrigation_water_ec_trend


def test_ec_trend_detects_increase_and_sorts_dates():
    result = analyze_irrigation_water_ec_trend([
        {"date": "2026-03-01", "ec25_ds_m": 1.5},
        {"date": "2025-03-01", "ec25_ds_m": 1.0},
        {"date": "2025-09-01", "ec25_ds_m": 1.25},
    ])
    assert result["measurements"][0]["date"] == "2025-03-01"
    assert result["trend"]["change_percent"] == pytest.approx(50)
    assert result["trend"]["status"] == "increasing_ec"


def test_ec_trend_detects_decrease_and_stability():
    decreasing = analyze_irrigation_water_ec_trend([
        {"date": "2025-01-01", "ec25_ds_m": 2},
        {"date": "2025-06-01", "ec25_ds_m": 1.5},
        {"date": "2026-01-01", "ec25_ds_m": 1},
    ])
    stable = analyze_irrigation_water_ec_trend([
        {"date": "2025-01-01", "ec25_ds_m": 1},
        {"date": "2025-06-01", "ec25_ds_m": 1.02},
        {"date": "2026-01-01", "ec25_ds_m": 1.05},
    ])
    assert decreasing["trend"]["status"] == "decreasing_ec"
    assert stable["trend"]["status"] == "stable_within_threshold"


@pytest.mark.parametrize(
    "measurements",
    [
        [],
        [{"date": "2025-01-01", "ec25_ds_m": 1}],
        [
            {"date": "2025-01-01", "ec25_ds_m": 1},
            {"date": "2025-01-01", "ec25_ds_m": 1.1},
            {"date": "2026-01-01", "ec25_ds_m": 1.2},
        ],
        [
            {"date": "bad-date", "ec25_ds_m": 1},
            {"date": "2025-06-01", "ec25_ds_m": 1.1},
            {"date": "2026-01-01", "ec25_ds_m": 1.2},
        ],
        [
            {"date": "2025-01-01", "ec25_ds_m": 1},
            {"date": "2025-06-01", "ec25_ds_m": 0},
            {"date": "2026-01-01", "ec25_ds_m": 1.2},
        ],
    ],
)
def test_invalid_ec_measurement_history_is_rejected(measurements):
    with pytest.raises(ValueError):
        analyze_irrigation_water_ec_trend(measurements)


def test_invalid_change_threshold_is_rejected():
    with pytest.raises(ValueError):
        analyze_irrigation_water_ec_trend(
            [
                {"date": "2025-01-01", "ec25_ds_m": 1},
                {"date": "2025-06-01", "ec25_ds_m": 1.1},
                {"date": "2026-01-01", "ec25_ds_m": 1.2},
            ],
            change_threshold_percent=0,
        )


def test_non_finite_ec_trend_is_rejected():
    with pytest.raises(ValueError):
        analyze_irrigation_water_ec_trend([
            {"date": "2025-01-01", "ec25_ds_m": 1e308},
            {"date": "2025-06-01", "ec25_ds_m": 1e-308},
            {"date": "2026-01-01", "ec25_ds_m": 1e308},
        ])
