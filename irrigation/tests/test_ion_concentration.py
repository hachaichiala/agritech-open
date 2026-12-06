import math

import pytest

from irrigation.calculations.ion_concentration import (
    convert_irrigation_ion_concentration,
)


@pytest.mark.parametrize(
    ("ion", "mg_l", "expected_meq_l"),
    [
        ("Na", 229.89769, 10.0),
        ("calcium", 200.39, 10.0),
        ("Mg", 121.525, 10.0),
        ("Cl", 354.53, 10.0),
        ("HCO3", 610.168, 10.0),
        ("SO4", 480.3, 10.0),
        ("NO3", 620.049, 10.0),
    ],
)
def test_mg_l_to_meq_l(ion, mg_l, expected_meq_l):
    result = convert_irrigation_ion_concentration(mg_l, ion)
    assert result["converted_concentration"] == pytest.approx(expected_meq_l)
    assert result["input_unit"] == "mg/L"
    assert result["output_unit"] == "meq/L"


def test_round_trip_conversion():
    forward = convert_irrigation_ion_concentration(80.156, "Ca")
    reverse = convert_irrigation_ion_concentration(
        forward["converted_concentration"], "calcium", to_unit="mg_l"
    )
    assert reverse["converted_concentration"] == pytest.approx(80.156)


def test_zero_concentration_is_valid():
    result = convert_irrigation_ion_concentration(0, "Na")
    assert result["converted_concentration"] == 0


@pytest.mark.parametrize("value", [-1, float("nan"), float("inf"), True, "10"])
def test_rejects_invalid_concentrations(value):
    with pytest.raises(ValueError, match="finite non-negative"):
        convert_irrigation_ion_concentration(value, "Na")


def test_rejects_unknown_ion():
    with pytest.raises(ValueError, match="Unsupported ion"):
        convert_irrigation_ion_concentration(10, "NO3-N")


def test_rejects_unknown_output_unit():
    with pytest.raises(ValueError, match="to_unit"):
        convert_irrigation_ion_concentration(10, "Na", to_unit="ppm")


def test_rejects_empty_ion():
    with pytest.raises(ValueError, match="Ion"):
        convert_irrigation_ion_concentration(10, " ")


def test_rejects_integer_too_large_for_finite_float():
    with pytest.raises(ValueError, match="finite non-negative"):
        convert_irrigation_ion_concentration(10**1000, "Na")
