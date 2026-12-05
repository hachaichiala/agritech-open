import math

import pytest

from irrigation.calculations.irrigation_nitrogen import (
    calculate_irrigation_nitrogen_contribution,
    convert_nitrate_ion_to_nitrate_n,
)


def test_calculates_nitrogen_mass_and_hectare_contribution():
    result = calculate_irrigation_nitrogen_contribution(10.0, 100.0, 1000.0)
    assert result["irrigation_water_volume_m3"] == pytest.approx(100.0)
    assert result["nitrogen_applied_kg"] == pytest.approx(1.0)
    assert result["nitrogen_applied_kg_ha"] == pytest.approx(10.0)
    assert result["concentration_basis"] == "nitrate_n_as_nitrogen"


def test_zero_nitrate_returns_zero_nitrogen_mass():
    result = calculate_irrigation_nitrogen_contribution(0.0, 25.0, 500.0)
    assert result["nitrogen_applied_kg"] == 0.0
    assert result["nitrogen_applied_kg_ha"] == 0.0


def test_zero_irrigation_depth_returns_zero_contribution():
    result = calculate_irrigation_nitrogen_contribution(12.0, 0.0, 500.0)
    assert result["irrigation_water_volume_m3"] == 0.0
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
    ("args", "message"),
    [
        ((-1.0, 20.0, 100.0), "Nitrate-N"),
        ((5.0, math.inf, 100.0), "Irrigation depth"),
        ((5.0, 20.0, 0.0), "Irrigated area"),
        ((5.0, 20.0, -10.0), "Irrigated area"),
        ((5.0, 1e308, 1e308), "numeric range"),
    ],
)
def test_rejects_invalid_inputs_and_overflow(args, message):
    with pytest.raises(ValueError, match=message):
        calculate_irrigation_nitrogen_contribution(*args)


def test_converts_nitrate_ion_to_nitrate_n():
    assert convert_nitrate_ion_to_nitrate_n(62.0) == pytest.approx(14.0)


@pytest.mark.parametrize("value", [-1.0, math.inf, True])
def test_nitrate_ion_conversion_rejects_invalid_input(value):
    with pytest.raises(ValueError, match="Nitrate ion"):
        convert_nitrate_ion_to_nitrate_n(value)
