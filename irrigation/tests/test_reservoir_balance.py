import pytest

from irrigation.calculations import simulate_irrigation_reservoir_balance


def test_daily_balance_accounts_for_inflow_delivery_and_closing_storage():
    result = simulate_irrigation_reservoir_balance(
        [
            {"day": "D1", "inflow_l": 500, "irrigation_demand_l": 300},
            {"day": "D2", "inflow_l": 100, "irrigation_demand_l": 250},
        ],
        reservoir_capacity_l=1000,
        initial_storage_l=400,
    )
    first, second = result["daily_balance"]
    assert first["closing_storage_l"] == pytest.approx(600)
    assert second["closing_storage_l"] == pytest.approx(450)
    assert result["summary"]["total_irrigation_delivered_l"] == pytest.approx(550)
    assert result["summary"]["all_daily_demands_met"] is True


def test_overflow_is_recorded_and_storage_never_exceeds_capacity():
    result = simulate_irrigation_reservoir_balance(
        [{"inflow_l": 300, "irrigation_demand_l": 100}],
        reservoir_capacity_l=500,
        initial_storage_l=400,
    )
    day = result["daily_balance"][0]
    assert day["overflow_l"] == pytest.approx(200)
    assert day["closing_storage_l"] == pytest.approx(400)
    assert result["summary"]["maximum_storage_l"] == pytest.approx(500)


def test_evaporation_is_limited_by_available_stored_water():
    result = simulate_irrigation_reservoir_balance(
        [{"inflow_l": 0, "irrigation_demand_l": 50, "evaporation_loss_l": 200}],
        reservoir_capacity_l=100,
        initial_storage_l=100,
    )
    day = result["daily_balance"][0]
    assert day["evaporation_loss_actual_l"] == pytest.approx(100)
    assert day["irrigation_delivered_l"] == pytest.approx(0)
    assert day["unmet_irrigation_demand_l"] == pytest.approx(50)
    assert day["closing_storage_l"] == pytest.approx(0)


def test_unmet_demand_carries_forward_as_reduced_future_storage():
    result = simulate_irrigation_reservoir_balance(
        [
            {"inflow_l": 0, "irrigation_demand_l": 150},
            {"inflow_l": 100, "irrigation_demand_l": 50},
        ],
        reservoir_capacity_l=200,
        initial_storage_l=100,
    )
    first, second = result["daily_balance"]
    assert first["irrigation_delivered_l"] == pytest.approx(100)
    assert first["unmet_irrigation_demand_l"] == pytest.approx(50)
    assert second["irrigation_delivered_l"] == pytest.approx(50)
    assert second["closing_storage_l"] == pytest.approx(50)


@pytest.mark.parametrize(
    "operations, capacity, initial",
    [
        ([], 100, 0),
        ([{"inflow_l": -1, "irrigation_demand_l": 0}], 100, 0),
        ([{"inflow_l": 0, "irrigation_demand_l": -1}], 100, 0),
        ([{"inflow_l": 0, "irrigation_demand_l": 0, "evaporation_loss_l": -1}], 100, 0),
        ([{"inflow_l": 0, "irrigation_demand_l": 0}], 0, 0),
        ([{"inflow_l": 0, "irrigation_demand_l": 0}], 100, 101),
    ],
)
def test_invalid_reservoir_balance_inputs_are_rejected(operations, capacity, initial):
    with pytest.raises(ValueError):
        simulate_irrigation_reservoir_balance(operations, capacity, initial)


def test_boolean_and_non_finite_inputs_are_rejected():
    with pytest.raises(ValueError):
        simulate_irrigation_reservoir_balance(
            [{"inflow_l": True, "irrigation_demand_l": 0}], 100, 0
        )
    with pytest.raises(ValueError):
        simulate_irrigation_reservoir_balance(
            [{"inflow_l": 0, "irrigation_demand_l": 0}], float("inf"), 0
        )
