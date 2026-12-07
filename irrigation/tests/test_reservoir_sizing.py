import pytest

from irrigation.calculations import calculate_irrigation_reservoir_capacity


def test_reservoir_capacity_includes_autonomy_losses_reserve_and_dead_storage():
    result = calculate_irrigation_reservoir_capacity(
        daily_irrigation_demand_l=1000,
        autonomy_days=3,
        dead_storage_l=200,
        daily_evaporation_loss_l=20,
        daily_other_losses_l=10,
        reserve_margin_percent=10,
    )
    sizing = result["sizing"]
    assert sizing["daily_total_water_requirement_l"] == pytest.approx(1030)
    assert sizing["base_operating_storage_l"] == pytest.approx(3090)
    assert sizing["reserve_margin_volume_l"] == pytest.approx(309)
    assert sizing["required_usable_operating_storage_l"] == pytest.approx(3399)
    assert sizing["minimum_total_reservoir_capacity_l"] == pytest.approx(3599)
    assert sizing["minimum_total_reservoir_capacity_m3"] == pytest.approx(3.599)


def test_dead_storage_is_added_after_usable_operating_storage():
    result = calculate_irrigation_reservoir_capacity(500, 2, dead_storage_l=300)
    assert result["sizing"]["required_usable_operating_storage_l"] == pytest.approx(1000)
    assert result["sizing"]["minimum_total_reservoir_capacity_l"] == pytest.approx(1300)


def test_zero_demand_and_losses_allow_dead_storage_only():
    result = calculate_irrigation_reservoir_capacity(
        0, 2, dead_storage_l=100
    )
    assert result["sizing"]["minimum_total_reservoir_capacity_l"] == pytest.approx(100)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"daily_irrigation_demand_l": -1},
        {"autonomy_days": 0},
        {"dead_storage_l": -1},
        {"daily_evaporation_loss_l": -1},
        {"daily_other_losses_l": -1},
        {"reserve_margin_percent": -1},
        {"daily_irrigation_demand_l": True},
        {"autonomy_days": float("inf")},
    ],
)
def test_invalid_reservoir_sizing_inputs_are_rejected(kwargs):
    values = {
        "daily_irrigation_demand_l": 100,
        "autonomy_days": 2,
    }
    values.update(kwargs)
    with pytest.raises(ValueError):
        calculate_irrigation_reservoir_capacity(**values)


def test_overflowing_reservoir_capacity_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_irrigation_reservoir_capacity(1e308, 1e308)
