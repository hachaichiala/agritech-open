import pytest

from irrigation.calculations import simulate_reservoir_daily_operation


def test_reservoir_daily_balance_tracks_overflow_evaporation_and_demand():
    result = simulate_reservoir_daily_operation(
        reservoir_capacity_m3=10,
        initial_storage_m3=8,
        daily_operations=[
            {
                "inflow_m3": 5,
                "irrigation_demand_m3": 4,
                "evaporation_depth_mm": 2,
                "reservoir_surface_area_m2": 100,
                "other_losses_m3": 0.3,
            },
            {
                "inflow_m3": 0,
                "irrigation_demand_m3": 6,
                "evaporation_depth_mm": 2,
                "reservoir_surface_area_m2": 100,
            },
        ],
    )
    first, second = result["daily_results"]
    assert first["overflow_m3"] == pytest.approx(3)
    assert first["evaporation_loss_m3"] == pytest.approx(0.2)
    assert first["irrigation_supplied_m3"] == pytest.approx(4)
    assert first["ending_storage_m3"] == pytest.approx(5.5)
    assert second["irrigation_supplied_m3"] == pytest.approx(5.3)
    assert second["unmet_irrigation_m3"] == pytest.approx(0.7)
    assert second["ending_storage_m3"] == pytest.approx(0)


def test_reservoir_operation_reports_no_shortfall_when_supply_is_sufficient():
    result = simulate_reservoir_daily_operation(
        20,
        10,
        [
            {
                "inflow_m3": 2,
                "irrigation_demand_m3": 5,
                "evaporation_depth_mm": 0,
                "reservoir_surface_area_m2": 100,
            }
        ],
    )
    assert result["summary"]["unmet_irrigation_m3"] == 0
    assert result["reservoir"]["final_storage_m3"] == pytest.approx(7)


def test_evaporation_is_limited_by_available_reservoir_storage():
    result = simulate_reservoir_daily_operation(
        10,
        1,
        [
            {
                "inflow_m3": 0,
                "irrigation_demand_m3": 0,
                "evaporation_depth_mm": 20,
                "reservoir_surface_area_m2": 100,
            }
        ],
    )
    day = result["daily_results"][0]
    assert day["evaporation_demand_m3"] == pytest.approx(2)
    assert day["evaporation_loss_m3"] == pytest.approx(1)
    assert day["ending_storage_m3"] == 0


@pytest.mark.parametrize(
    "capacity, initial, operations",
    [
        (0, 0, [{"inflow_m3": 0, "irrigation_demand_m3": 0, "evaporation_depth_mm": 0, "reservoir_surface_area_m2": 1}]),
        (10, 11, [{"inflow_m3": 0, "irrigation_demand_m3": 0, "evaporation_depth_mm": 0, "reservoir_surface_area_m2": 1}]),
        (10, 0, []),
        (10, 0, [{"inflow_m3": -1, "irrigation_demand_m3": 0, "evaporation_depth_mm": 0, "reservoir_surface_area_m2": 1}]),
        (10, 0, [{"inflow_m3": 0, "irrigation_demand_m3": 0, "evaporation_depth_mm": 0, "reservoir_surface_area_m2": 0}]),
    ],
)
def test_invalid_reservoir_operation_inputs_are_rejected(capacity, initial, operations):
    with pytest.raises(ValueError):
        simulate_reservoir_daily_operation(capacity, initial, operations)


def test_non_finite_reservoir_balance_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        simulate_reservoir_daily_operation(
            1e308,
            1e308,
            [{
                "inflow_m3": 1e308,
                "irrigation_demand_m3": 0,
                "evaporation_depth_mm": 0,
                "reservoir_surface_area_m2": 1,
            }],
        )
