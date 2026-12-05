import math

import pytest

from irrigation.calculations.pumping_energy import (
    calculate_pumping_energy_cost,
)


def test_calculates_daily_energy_and_cost():
    result = calculate_pumping_energy_cost(
        electrical_input_power_kw=0.75,
        operating_hours=4,
        electricity_price_per_kwh=0.2,
        pumped_volume_m3=12,
    )
    assert result["energy_kwh"] == pytest.approx(3.0)
    assert result["electricity_cost"] == pytest.approx(0.6)
    assert result["specific_energy_kwh_per_m3"] == pytest.approx(0.25)
    assert result["electricity_cost_per_m3"] == pytest.approx(0.05)


def test_omits_unit_metrics_when_volume_is_not_supplied():
    result = calculate_pumping_energy_cost(1.2, 2, 0.3)
    assert result["energy_kwh"] == pytest.approx(2.4)
    assert result["electricity_cost"] == pytest.approx(0.72)
    assert result["specific_energy_kwh_per_m3"] is None
    assert result["electricity_cost_per_m3"] is None


def test_zero_volume_leaves_unit_metrics_undefined():
    result = calculate_pumping_energy_cost(1, 2, 0.2, 0)
    assert result["energy_kwh"] == pytest.approx(2)
    assert result["specific_energy_kwh_per_m3"] is None
    assert result["electricity_cost_per_m3"] is None


def test_zero_runtime_and_zero_tariff_are_valid():
    result = calculate_pumping_energy_cost(1, 0, 0, 10)
    assert result["energy_kwh"] == 0
    assert result["electricity_cost"] == 0
    assert result["specific_energy_kwh_per_m3"] == 0


@pytest.mark.parametrize(
    "args",
    [
        (-1, 1, 0.2, 1),
        (1, -1, 0.2, 1),
        (1, 1, -0.2, 1),
        (1, 1, 0.2, -1),
        (True, 1, 0.2, 1),
        (1, False, 0.2, 1),
        (1, 1, float("nan"), 1),
        (1, 1, 0.2, float("inf")),
        ("1", 1, 0.2, 1),
    ],
)
def test_rejects_invalid_inputs(args):
    with pytest.raises(ValueError):
        calculate_pumping_energy_cost(*args)


def test_rejects_overflow_in_energy():
    with pytest.raises(ValueError, match="not finite"):
        calculate_pumping_energy_cost(1e308, 1e308, 0)


def test_rejects_overflow_in_cost():
    with pytest.raises(ValueError, match="not finite"):
        calculate_pumping_energy_cost(1e200, 1, 1e200)


def test_rejects_overflow_in_unit_energy():
    with pytest.raises(ValueError, match="unit energy"):
        calculate_pumping_energy_cost(1e308, 1, 0, 1e-308)


def test_rejects_unrepresentable_integer_inputs():
    with pytest.raises(ValueError, match="finite number"):
        calculate_pumping_energy_cost(10**400, 1, 0.2)
