import pytest

from irrigation.calculations import assess_metered_irrigation_event


def test_metered_event_reports_volume_deviation_and_runtime_correction():
    result = assess_metered_irrigation_event(
        target_volume_m3=2.0,
        meter_start_m3=125.4,
        meter_end_m3=127.2,
        duration_minutes=30,
        planned_sector_flow_m3_h=3.6,
    )
    assert result["meter"]["measured_event_volume_m3"] == pytest.approx(1.8)
    assert result["operation"]["measured_average_flow_m3_h"] == pytest.approx(3.6)
    assert result["operation"]["volume_deviation_percent"] == pytest.approx(-10)
    assert result["operation"]["status"] == "within_tolerance"
    assert result["runtime_adjustment"]["estimated_total_runtime_at_measured_flow_minutes"] == pytest.approx(33.3333333)
    assert result["flow_comparison"]["flow_difference_percent"] == pytest.approx(0)


def test_under_and_over_application_are_classified():
    under = assess_metered_irrigation_event(2, 0, 1.5, 30, acceptable_deviation_percent=5)
    over = assess_metered_irrigation_event(2, 0, 2.5, 30, acceptable_deviation_percent=5)
    assert under["operation"]["status"] == "under_applied"
    assert over["operation"]["status"] == "over_applied"


def test_runtime_adjustment_reports_remaining_or_reduced_time():
    result = assess_metered_irrigation_event(2, 10, 12, 30)
    assert result["runtime_adjustment"]["additional_runtime_minutes"] == pytest.approx(0)
    assert result["runtime_adjustment"]["runtime_reduction_minutes"] == pytest.approx(0)


@pytest.mark.parametrize(
    "kwargs, message",
    [
        ({"target_volume_m3": 0}, "Target volume"),
        ({"meter_start_m3": -1}, "Starting meter"),
        ({"meter_end_m3": 1, "meter_start_m3": 2}, "Ending meter"),
        ({"duration_minutes": 0}, "Irrigation duration"),
        ({"planned_sector_flow_m3_h": 0}, "Planned sector flow"),
        ({"acceptable_deviation_percent": -1}, "Acceptable deviation"),
    ],
)
def test_invalid_metered_event_inputs_are_rejected(kwargs, message):
    values = {
        "target_volume_m3": 2,
        "meter_start_m3": 10,
        "meter_end_m3": 12,
        "duration_minutes": 30,
    }
    values.update(kwargs)
    with pytest.raises(ValueError, match=message):
        assess_metered_irrigation_event(**values)


def test_zero_measured_volume_is_rejected():
    with pytest.raises(ValueError, match="greater than zero"):
        assess_metered_irrigation_event(2, 10, 10, 30)


def test_non_finite_metered_results_are_rejected():
    with pytest.raises(ValueError, match="non-finite"):
        assess_metered_irrigation_event(1e-308, 0, 1e308, 1e-308)


def test_deviation_exactly_at_tolerance_boundary_is_accepted():
    result = assess_metered_irrigation_event(2, 0, 1.8, 30, acceptable_deviation_percent=10)
    assert result["operation"]["status"] == "within_tolerance"
