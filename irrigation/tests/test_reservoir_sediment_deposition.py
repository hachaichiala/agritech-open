import pytest

from irrigation.calculations import estimate_reservoir_sediment_deposition


def test_sediment_deposition_calculates_incoming_trapped_mass_and_volume():
    result = estimate_reservoir_sediment_deposition(
        runoff_volume_m3=1000,
        suspended_sediment_concentration_mg_l=500,
        reservoir_trapping_efficiency_percent=80,
        deposited_sediment_dry_bulk_density_kg_m3=1000,
    )
    balance = result["sediment_balance"]
    assert balance["incoming_sediment_mass_kg"] == pytest.approx(500)
    assert balance["trapped_sediment_mass_kg"] == pytest.approx(400)
    assert balance["sediment_mass_passing_reservoir_kg"] == pytest.approx(100)
    assert balance["estimated_deposited_sediment_volume_m3"] == pytest.approx(0.4)


def test_zero_trapping_efficiency_produces_no_deposition():
    result = estimate_reservoir_sediment_deposition(1000, 500, 0, 1000)
    assert result["sediment_balance"]["estimated_deposited_sediment_volume_m3"] == 0


def test_zero_suspended_sediment_concentration_produces_no_deposition():
    result = estimate_reservoir_sediment_deposition(1000, 0, 80, 1000)
    assert result["sediment_balance"]["trapped_sediment_mass_kg"] == 0


@pytest.mark.parametrize(
    "kwargs",
    [
        {"runoff_volume_m3": -1},
        {"suspended_sediment_concentration_mg_l": -1},
        {"reservoir_trapping_efficiency_percent": -1},
        {"reservoir_trapping_efficiency_percent": 101},
        {"deposited_sediment_dry_bulk_density_kg_m3": 0},
        {"runoff_volume_m3": True},
        {"suspended_sediment_concentration_mg_l": float("inf")},
    ],
)
def test_invalid_sediment_deposition_inputs_are_rejected(kwargs):
    values = {
        "runoff_volume_m3": 1000,
        "suspended_sediment_concentration_mg_l": 500,
        "reservoir_trapping_efficiency_percent": 80,
        "deposited_sediment_dry_bulk_density_kg_m3": 1000,
    }
    values.update(kwargs)
    with pytest.raises(ValueError):
        estimate_reservoir_sediment_deposition(**values)


def test_non_finite_sediment_deposition_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        estimate_reservoir_sediment_deposition(1e308, 1e308, 100, 1)
