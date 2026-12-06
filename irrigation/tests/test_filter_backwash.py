import pytest

from irrigation.calculations import calculate_filter_backwash_water_demand


def test_sequential_backwash_reports_total_volume_peak_flow_and_elapsed_time():
    result = calculate_filter_backwash_water_demand(1800, 5, 3, "sequential", 2)
    assert result["per_filter"]["backwash_water_volume_l"] == pytest.approx(150)
    assert result["per_cycle"]["total_backwash_water_volume_l"] == pytest.approx(450)
    assert result["per_cycle"]["peak_backwash_flow_lph"] == pytest.approx(1800)
    assert result["per_cycle"]["elapsed_backwash_time_minutes"] == pytest.approx(15)
    assert result["daily"]["backwash_water_volume_l"] == pytest.approx(900)


def test_simultaneous_backwash_has_same_volume_but_higher_peak_flow():
    result = calculate_filter_backwash_water_demand(1800, 5, 3, "simultaneous")
    assert result["per_cycle"]["total_backwash_water_volume_l"] == pytest.approx(450)
    assert result["per_cycle"]["peak_backwash_flow_lph"] == pytest.approx(5400)
    assert result["per_cycle"]["elapsed_backwash_time_minutes"] == pytest.approx(5)


def test_makeup_supply_estimates_daily_volume_replenishment_time():
    result = calculate_filter_backwash_water_demand(1800, 5, 3, available_makeup_flow_lph=900)
    assert result["makeup_supply"]["estimated_refill_time_minutes"] == pytest.approx(30)


@pytest.mark.parametrize(
    "kwargs, message",
    [
        ({"backwash_flow_per_filter_lph": 0}, "Backwash flow"),
        ({"backwash_duration_minutes": -1}, "Backwash duration"),
        ({"number_of_filters": 0}, "Number of filters"),
        ({"number_of_filters": True}, "Number of filters"),
        ({"backwash_mode": "automatic"}, "Backwash mode"),
        ({"cycles_per_day": float("inf")}, "Cycles per day"),
        ({"available_makeup_flow_lph": 0}, "Available makeup flow"),
    ],
)
def test_invalid_backwash_inputs_are_rejected(kwargs, message):
    values = {"backwash_flow_per_filter_lph": 1800, "backwash_duration_minutes": 5, "number_of_filters": 2}
    values.update(kwargs)
    with pytest.raises(ValueError, match=message):
        calculate_filter_backwash_water_demand(**values)


def test_overflowing_daily_backwash_volume_is_rejected():
    with pytest.raises(ValueError, match="non-finite"):
        calculate_filter_backwash_water_demand(1e308, 1e308, 2, cycles_per_day=1e308)
