import pytest

from irrigation.calculations import estimate_reservoir_dredging_cost


def test_dredging_estimate_calculates_removed_volume_and_costs():
    result = estimate_reservoir_dredging_cost(
        estimated_sediment_volume_m3=300,
        removal_fraction=0.5,
        bulking_factor=1.2,
        dredging_cost_per_in_situ_m3=10,
        disposal_cost_per_loose_m3=3,
        mobilization_cost=500,
    )
    dredging = result["dredging"]
    costs = result["cost_estimate"]
    assert dredging["estimated_in_situ_volume_removed_m3"] == pytest.approx(150)
    assert dredging["estimated_loose_disposal_volume_m3"] == pytest.approx(180)
    assert dredging["estimated_remaining_sediment_volume_m3"] == pytest.approx(150)
    assert costs["dredging_cost"] == pytest.approx(1500)
    assert costs["disposal_cost"] == pytest.approx(540)
    assert costs["estimated_total_cost"] == pytest.approx(2540)


def test_zero_removal_fraction_only_retains_mobilization_cost():
    result = estimate_reservoir_dredging_cost(300, 0, 1.2, 10, 3, 500)
    assert result["dredging"]["estimated_in_situ_volume_removed_m3"] == 0
    assert result["cost_estimate"]["estimated_total_cost"] == 500


def test_full_removal_fraction_removes_all_estimated_sediment():
    result = estimate_reservoir_dredging_cost(300, 1, 1, 10)
    assert result["dredging"]["estimated_remaining_sediment_volume_m3"] == 0


@pytest.mark.parametrize(
    "kwargs",
    [
        {"estimated_sediment_volume_m3": -1},
        {"removal_fraction": -0.1},
        {"removal_fraction": 1.1},
        {"bulking_factor": 0},
        {"dredging_cost_per_in_situ_m3": -1},
        {"disposal_cost_per_loose_m3": -1},
        {"mobilization_cost": -1},
        {"estimated_sediment_volume_m3": True},
    ],
)
def test_invalid_dredging_estimate_inputs_are_rejected(kwargs):
    values = {
        "estimated_sediment_volume_m3": 300,
        "removal_fraction": 0.5,
        "bulking_factor": 1.2,
        "dredging_cost_per_in_situ_m3": 10,
    }
    values.update(kwargs)
    with pytest.raises(ValueError):
        estimate_reservoir_dredging_cost(**values)


def test_non_finite_dredging_estimate_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        estimate_reservoir_dredging_cost(1e308, 1, 1e308, 1e308)
