import math

import pytest

from irrigation.calculations.irrigation_nitrogen import (
    calculate_irrigation_nitrogen_contribution,
)


def test_calculates_nitrogen_mass_and_hectare_contribution():
    result = calculate_irrigation_nitrogen_contribution(
        nitrate_n_mg_l=10.0,
        irrigation_depth_mm=100.0,
        irrigated_area_m2=1000.0,
    )
    assert result["irrigation_water_volume_m3"] == pytest.approx(100.0)
    assert result["nitrogen_applied_kg"] == pytest.approx(1.0)
    assert result["nitrogen_applied_kg_ha"] == pytest.approx(10.0)
    assert result["concentration_basis"] == "nitrate_n_as_nitrogen"


def test_zero_nitrate_returns_zero_nitrogen_mass():
    result = calculate_irrigation_nitrogen_contribution(
        nitrate_n_mg_l=0.0,
        irrigation_depth_mm=25.0,
        irrigated_area_m2=500.0,
    )
    assert result["nitrogen_applied_kg"] == 0.0
    assert result["nitrogen_applied_kg_ha"] == 0.0


def test_hectare_contribution_is_independent_of_area_for_same_depth():
    small = calculate_irrigation_nitrogen_contribution(8.0, 50.0, 500.0)
    large = calculate_irrigation_nitrogen_contribution(8.0, 50.0, 5000.0)
    assert small["nitrogen_applied_kg_ha"] == pytest.approx(4.0)
    assert large["nitrogen_applied_kg_ha"] == pytest.approx(4.0)
    assert large["nitrogen_applied_kg"] == pytest.approx(
        small["nitrogen_applied_kg"] * 10.0
    )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("nitrate_n_mg_l", -1.0),
        ("nitrate_n_mg_l", math.inf),
        ("nitrate_n_mg_l", True),
        ("irrigation_depth_mm", 0.0),
        ("irrigation_depth_mm", math.nan),
        ("irrigated_area_m2", 0.0),
        ("irrigated_area_m2", -10.0),
    ],
)
def test_rejects_invalid_inputs(field, value):
    inputs = {
        "nitrate_n_mg_l": 5.0,
        "irrigation_depth_mm": 20.0,
        "irrigated_area_m2": 100.0,
    }
    inputs[field] = value
    with pytest.raises(ValueError):
        calculate_irrigation_nitrogen_contribution(**inputs)


def test_converts_nitrate_ion_to_nitrate_n():
    from irrigation.calculations.irrigation_nitrogen import (
        convert_nitrate_ion_to_nitrate_n,
    )

    assert convert_nitrate_ion_to_nitrate_n(62.0) == pytest.approx(14.0)


@pytest.mark.parametrize("value", [-1.0, math.inf, True])
def test_nitrate_ion_conversion_rejects_invalid_input(value):
    from irrigation.calculations.irrigation_nitrogen import (
        convert_nitrate_ion_to_nitrate_n,
    )

    with pytest.raises(ValueError, match="Nitrate ion"):
        convert_nitrate_ion_to_nitrate_n(value)
