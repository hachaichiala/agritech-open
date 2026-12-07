import pytest

from irrigation.calculations import assess_borehole_pumping_test


def test_pumping_test_calculates_drawdown_specific_capacity_and_volume():
    result = assess_borehole_pumping_test(
        static_water_level_depth_m=8,
        pumping_water_level_depth_m=14,
        pumping_flow_m3_h=3,
        pumping_duration_hours=4,
    )
    assert result["pumping"]["drawdown_m"] == pytest.approx(6)
    assert result["pumping"]["estimated_pumped_volume_m3"] == pytest.approx(12)
    assert result["pumping"]["specific_capacity_m3_h_per_m"] == pytest.approx(0.5)
    assert result["recovery"] is None


def test_recovery_assessment_reports_partial_recovery():
    result = assess_borehole_pumping_test(
        8, 14, 3, 4,
        recovery_water_level_depth_m=10,
        recovery_time_hours=2,
    )
    recovery = result["recovery"]
    assert recovery["residual_drawdown_m"] == pytest.approx(2)
    assert recovery["recovery_percent"] == pytest.approx(66.6666667)
    assert recovery["average_recovery_rate_m_h"] == pytest.approx(2)
    assert recovery["status"] == "partially_recovered"


def test_full_recovery_and_recovery_beyond_static_level_are_reported():
    full = assess_borehole_pumping_test(8, 14, 3, 4, 8, 2)
    above = assess_borehole_pumping_test(8, 14, 3, 4, 7, 2)
    assert full["recovery"]["status"] == "recovered_to_static_level"
    assert above["recovery"]["status"] == "recovered_to_or_above_static_level"
    assert above["recovery"]["recovery_percent"] > 100


def test_no_recovery_observed_is_reported():
    result = assess_borehole_pumping_test(8, 14, 3, 4, 15, 1)
    assert result["recovery"]["status"] == "no_recovery_observed"
    assert result["recovery"]["recovery_percent"] < 0


@pytest.mark.parametrize(
    "kwargs",
    [
        {"static_water_level_depth_m": -1},
        {"pumping_water_level_depth_m": 8},
        {"pumping_flow_m3_h": 0},
        {"pumping_duration_hours": 0},
        {"recovery_water_level_depth_m": 10},
        {"recovery_time_hours": 1},
    ],
)
def test_invalid_pumping_test_inputs_are_rejected(kwargs):
    values = {
        "static_water_level_depth_m": 8,
        "pumping_water_level_depth_m": 14,
        "pumping_flow_m3_h": 3,
        "pumping_duration_hours": 4,
    }
    values.update(kwargs)
    with pytest.raises(ValueError):
        assess_borehole_pumping_test(**values)


def test_non_finite_pumping_test_results_are_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        assess_borehole_pumping_test(0, 1e-308, 1e308, 1e308)
