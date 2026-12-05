import pytest

from irrigation.calculations import simulate_rainwater_reservoir_supply


CATCHMENTS = [
    {
        "name": "roof",
        "area_m2": 100,
        "runoff_coefficient": 0.9,
        "collection_efficiency_percent": 90,
    },
    {
        "name": "yard",
        "area_m2": 200,
        "runoff_coefficient": 0.5,
        "collection_efficiency_percent": 80,
    },
]


def test_multi_catchment_rainfall_fills_reservoir_and_supplies_irrigation():
    result = simulate_rainwater_reservoir_supply(
        reservoir_capacity_m3=10,
        initial_storage_m3=5,
        catchments=CATCHMENTS,
        daily_operations=[{
            "rainfall_mm": 10,
            "irrigation_demand_m3": 3,
            "reservoir_evaporation_depth_mm": 1,
            "reservoir_surface_area_m2": 100,
        }],
    )
    day = result["daily_results"][0]
    assert day["catchments"][0]["captured_inflow_m3"] == pytest.approx(0.81)
    assert day["catchments"][1]["captured_inflow_m3"] == pytest.approx(1.6)
    assert day["captured_rainwater_inflow_m3"] == pytest.approx(2.41)
    assert day["evaporation_loss_m3"] == pytest.approx(0.1)
    assert day["irrigation_supplied_m3"] == pytest.approx(3)
    assert day["ending_storage_m3"] == pytest.approx(4.31)


def test_multi_catchment_inflow_can_overflow_reservoir():
    result = simulate_rainwater_reservoir_supply(
        5,
        4,
        [{"area_m2": 1000, "runoff_coefficient": 1, "collection_efficiency_percent": 100}],
        [{
            "rainfall_mm": 10,
            "irrigation_demand_m3": 0,
            "reservoir_evaporation_depth_mm": 0,
            "reservoir_surface_area_m2": 10,
        }],
    )
    assert result["daily_results"][0]["overflow_m3"] == pytest.approx(9)
    assert result["reservoir"]["maximum_storage_m3"] == pytest.approx(5)


def test_multi_catchment_supply_reports_unmet_irrigation():
    result = simulate_rainwater_reservoir_supply(
        10,
        1,
        CATCHMENTS,
        [{
            "rainfall_mm": 0,
            "irrigation_demand_m3": 2,
            "reservoir_evaporation_depth_mm": 0,
            "reservoir_surface_area_m2": 100,
        }],
    )
    assert result["summary"]["unmet_irrigation_m3"] == pytest.approx(1)


@pytest.mark.parametrize(
    "capacity, initial, catchments, operations",
    [
        (0, 0, CATCHMENTS, [{"rainfall_mm": 0, "irrigation_demand_m3": 0, "reservoir_evaporation_depth_mm": 0, "reservoir_surface_area_m2": 10}]),
        (10, 11, CATCHMENTS, [{"rainfall_mm": 0, "irrigation_demand_m3": 0, "reservoir_evaporation_depth_mm": 0, "reservoir_surface_area_m2": 10}]),
        (10, 0, [], [{"rainfall_mm": 0, "irrigation_demand_m3": 0, "reservoir_evaporation_depth_mm": 0, "reservoir_surface_area_m2": 10}]),
        (10, 0, CATCHMENTS, []),
        (10, 0, CATCHMENTS, [{"rainfall_mm": -1, "irrigation_demand_m3": 0, "reservoir_evaporation_depth_mm": 0, "reservoir_surface_area_m2": 10}]),
    ],
)
def test_invalid_rainwater_reservoir_inputs_are_rejected(
    capacity, initial, catchments, operations
):
    with pytest.raises(ValueError):
        simulate_rainwater_reservoir_supply(capacity, initial, catchments, operations)


def test_non_finite_reservoir_balance_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        simulate_rainwater_reservoir_supply(
            1e308,
            1e308,
            [{"area_m2": 1000, "runoff_coefficient": 1, "collection_efficiency_percent": 100}],
            [{
                "rainfall_mm": 1e308,
                "irrigation_demand_m3": 0,
                "reservoir_evaporation_depth_mm": 0,
                "reservoir_surface_area_m2": 1,
            }],
        )
