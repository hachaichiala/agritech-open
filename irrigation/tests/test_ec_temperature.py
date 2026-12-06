import math

import pytest

from irrigation.calculations.ec_temperature import (
    correct_irrigation_ec_temperature,
)


def test_corrects_warm_water_ec_to_25_c():
    result = correct_irrigation_ec_temperature(
        measured_ec_ds_m=1.1,
        measured_temperature_c=30.0,
    )
    assert result["corrected_ec_ds_m_at_reference_temperature"] == pytest.approx(1.0)
    assert result["correction_factor"] == pytest.approx(1 / 1.1)


def test_corrects_cool_water_ec_to_25_c():
    result = correct_irrigation_ec_temperature(
        measured_ec_ds_m=0.9,
        measured_temperature_c=20.0,
    )
    assert result["corrected_ec_ds_m_at_reference_temperature"] == pytest.approx(1.0)


def test_same_temperature_leaves_ec_unchanged():
    result = correct_irrigation_ec_temperature(
        measured_ec_ds_m=1.35,
        measured_temperature_c=25.0,
    )
    assert result["corrected_ec_ds_m_at_reference_temperature"] == pytest.approx(1.35)
    assert result["correction_factor"] == pytest.approx(1.0)


def test_uses_user_supplied_temperature_coefficient_and_reference():
    result = correct_irrigation_ec_temperature(
        measured_ec_ds_m=2.0,
        measured_temperature_c=30.0,
        reference_temperature_c=20.0,
        temperature_coefficient_per_c=0.01,
    )
    assert result["corrected_ec_ds_m_at_reference_temperature"] == pytest.approx(
        2.0 / 1.1
    )


def test_zero_ec_is_valid():
    result = correct_irrigation_ec_temperature(0, 30)
    assert result["corrected_ec_ds_m_at_reference_temperature"] == 0


@pytest.mark.parametrize("value", [-1, math.inf, math.nan, True, "1"])
def test_rejects_invalid_ec(value):
    with pytest.raises(ValueError, match="Measured EC"):
        correct_irrigation_ec_temperature(value, 25)


@pytest.mark.parametrize("value", [math.inf, math.nan, True, "25"])
def test_rejects_invalid_measured_temperature(value):
    with pytest.raises(ValueError, match="Measured temperature"):
        correct_irrigation_ec_temperature(1.0, value)


@pytest.mark.parametrize("value", [math.inf, math.nan, True, "0.02", -0.1])
def test_rejects_invalid_temperature_coefficient(value):
    with pytest.raises(ValueError, match="Temperature coefficient"):
        correct_irrigation_ec_temperature(1.0, 30, temperature_coefficient_per_c=value)


def test_rejects_non_positive_correction_denominator():
    with pytest.raises(ValueError, match="denominator"):
        correct_irrigation_ec_temperature(
            1.0,
            measured_temperature_c=-100,
            reference_temperature_c=25,
            temperature_coefficient_per_c=0.02,
        )


def test_rejects_integer_too_large_for_finite_float():
    with pytest.raises(ValueError, match="Measured EC"):
        correct_irrigation_ec_temperature(10**1000, 25)
