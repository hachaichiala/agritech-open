import pytest

from irrigation.calculations import allocate_limited_irrigation_water


def test_equal_weights_share_limited_supply_equally_until_demand_cap():
    result = allocate_limited_irrigation_water(
        [
            {"name": "A", "requested_volume_l": 100},
            {"name": "B", "requested_volume_l": 300},
        ],
        available_supply_l=200,
    )
    by_name = {item["name"]: item for item in result["sectors"]}
    assert by_name["A"]["allocated_volume_l"] == pytest.approx(100)
    assert by_name["B"]["allocated_volume_l"] == pytest.approx(100)
    assert result["total_unmet_volume_l"] == pytest.approx(200)


def test_priority_weights_control_share_of_unmet_demands():
    result = allocate_limited_irrigation_water(
        [
            {"name": "priority", "requested_volume_l": 1000, "priority_weight": 3},
            {"name": "standard", "requested_volume_l": 1000, "priority_weight": 1},
        ],
        available_supply_l=400,
    )
    by_name = {item["name"]: item for item in result["sectors"]}
    assert by_name["priority"]["allocated_volume_l"] == pytest.approx(300)
    assert by_name["standard"]["allocated_volume_l"] == pytest.approx(100)


def test_unused_share_is_redistributed_after_a_sector_is_fully_supplied():
    result = allocate_limited_irrigation_water(
        [
            {"name": "small", "requested_volume_l": 50, "priority_weight": 1},
            {"name": "large", "requested_volume_l": 500, "priority_weight": 1},
        ],
        available_supply_l=200,
    )
    by_name = {item["name"]: item for item in result["sectors"]}
    assert by_name["small"]["allocated_volume_l"] == pytest.approx(50)
    assert by_name["large"]["allocated_volume_l"] == pytest.approx(150)
    assert result["unused_supply_volume_l"] == pytest.approx(0)


def test_sufficient_supply_fulfills_all_demands_and_reports_surplus():
    result = allocate_limited_irrigation_water(
        [{"name": "orchard", "requested_volume_l": 100}],
        available_supply_l=150,
    )
    assert result["total_allocated_volume_l"] == pytest.approx(100)
    assert result["unused_supply_volume_l"] == pytest.approx(50)
    assert result["supply_sufficient"] is True


def test_zero_demand_sector_is_retained_without_consuming_supply():
    result = allocate_limited_irrigation_water(
        [{"name": "idle", "requested_volume_l": 0}],
        available_supply_l=10,
    )
    assert result["sectors"][0]["status"] == "fully_supplied"
    assert result["total_allocated_volume_l"] == 0


@pytest.mark.parametrize(
    "sectors, supply",
    [
        ([], 10),
        ([{"name": "A", "requested_volume_l": -1}], 10),
        ([{"name": "A", "requested_volume_l": 10, "priority_weight": 0}], 10),
        ([{"name": "A", "requested_volume_l": 10}, {"name": "A", "requested_volume_l": 5}], 10),
        ([{"name": " ", "requested_volume_l": 10}], 10),
        ([{"name": "A", "requested_volume_l": 10}], -1),
    ],
)
def test_invalid_allocation_inputs_are_rejected(sectors, supply):
    with pytest.raises(ValueError):
        allocate_limited_irrigation_water(sectors, supply)


def test_boolean_and_non_finite_values_are_rejected():
    with pytest.raises(ValueError):
        allocate_limited_irrigation_water([{"name": "A", "requested_volume_l": True}], 10)
    with pytest.raises(ValueError):
        allocate_limited_irrigation_water([{"name": "A", "requested_volume_l": 10}], float("inf"))


def test_zero_supply_allocates_nothing():
    result = allocate_limited_irrigation_water(
        [{"name": "A", "requested_volume_l": 10}],
        available_supply_l=0,
    )
    assert result["total_allocated_volume_l"] == 0
    assert result["sectors"][0]["status"] == "not_supplied"
