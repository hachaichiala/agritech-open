import pytest

from irrigation.calculations import assess_well_specific_capacity_trend


def test_specific_capacity_trend_detects_decline_and_sorts_dates():
    result = assess_well_specific_capacity_trend([
        {"date": "2026-06-01", "flow_m3_h": 10, "drawdown_m": 5},
        {"date": "2025-06-01", "flow_m3_h": 10, "drawdown_m": 4},
    ])
    assert result["tests"][0]["date"] == "2025-06-01"
    assert result["comparison"]["change_percent"] == pytest.approx(-20)
    assert result["comparison"]["status"] == "declining_specific_capacity"


def test_specific_capacity_trend_detects_improvement_and_stability():
    improved = assess_well_specific_capacity_trend([
        {"date": "2025-01-01", "flow_m3_h": 10, "drawdown_m": 5},
        {"date": "2026-01-01", "flow_m3_h": 10, "drawdown_m": 4},
    ])
    stable = assess_well_specific_capacity_trend([
        {"date": "2025-01-01", "flow_m3_h": 10, "drawdown_m": 5},
        {"date": "2026-01-01", "flow_m3_h": 10, "drawdown_m": 4.8},
    ])
    assert improved["comparison"]["status"] == "improving_specific_capacity"
    assert stable["comparison"]["status"] == "stable_within_threshold"


def test_tests_with_comparable_flow_variation_are_accepted():
    result = assess_well_specific_capacity_trend([
        {"date": "2025-01-01", "flow_m3_h": 10, "drawdown_m": 5},
        {"date": "2026-01-01", "flow_m3_h": 10.2, "drawdown_m": 5},
    ])
    assert result["comparison"]["maximum_flow_variation_percent"] < 5


@pytest.mark.parametrize(
    "tests",
    [
        [],
        [{"date": "2025-01-01", "flow_m3_h": 10, "drawdown_m": 5}],
        [
            {"date": "2025-01-01", "flow_m3_h": 10, "drawdown_m": 5},
            {"date": "2025-01-01", "flow_m3_h": 10, "drawdown_m": 4},
        ],
        [
            {"date": "bad-date", "flow_m3_h": 10, "drawdown_m": 5},
            {"date": "2026-01-01", "flow_m3_h": 10, "drawdown_m": 4},
        ],
        [
            {"date": "2025-01-01", "flow_m3_h": 10, "drawdown_m": 5},
            {"date": "2026-01-01", "flow_m3_h": 20, "drawdown_m": 4},
        ],
    ],
)
def test_invalid_specific_capacity_history_is_rejected(tests):
    with pytest.raises(ValueError):
        assess_well_specific_capacity_trend(tests)


def test_invalid_threshold_is_rejected():
    with pytest.raises(ValueError):
        assess_well_specific_capacity_trend(
            [
                {"date": "2025-01-01", "flow_m3_h": 10, "drawdown_m": 5},
                {"date": "2026-01-01", "flow_m3_h": 10, "drawdown_m": 4},
            ],
            change_threshold_percent=0,
        )


def test_non_finite_specific_capacity_is_rejected():
    with pytest.raises(ValueError):
        assess_well_specific_capacity_trend([
            {"date": "2025-01-01", "flow_m3_h": 1e308, "drawdown_m": 1e-308},
            {"date": "2026-01-01", "flow_m3_h": 1e308, "drawdown_m": 1e-308},
        ])
