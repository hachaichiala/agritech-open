"""Estimate pumping electricity use and operating cost."""

import math


def _finite_number(value, name):
    if (
        not isinstance(value, (int, float))
        or isinstance(value, bool)
    ):
        raise ValueError(f"{name} must be a finite number.")
    try:
        number = float(value)
    except (OverflowError, TypeError, ValueError):
        raise ValueError(f"{name} must be a finite number.") from None
    if not math.isfinite(number):
        raise ValueError(f"{name} must be a finite number.")
    return number


def calculate_pumping_energy_cost(
    electrical_input_power_kw,
    operating_hours,
    electricity_price_per_kwh,
    pumped_volume_m3=None,
):
    """Calculate energy, electricity cost, and optional unit costs.

    The electrical input power must represent measured or estimated
    power at the pump's electrical supply, not hydraulic or shaft power.
    The tariff is expressed in the user's currency per kWh.
    """
    power = _finite_number(electrical_input_power_kw, "Electrical input power")
    hours = _finite_number(operating_hours, "Operating hours")
    tariff = _finite_number(electricity_price_per_kwh, "Electricity price")

    if power < 0:
        raise ValueError("Electrical input power cannot be negative.")
    if hours < 0:
        raise ValueError("Operating hours cannot be negative.")
    if tariff < 0:
        raise ValueError("Electricity price cannot be negative.")

    volume = None
    if pumped_volume_m3 is not None:
        volume = _finite_number(pumped_volume_m3, "Pumped volume")
        if volume < 0:
            raise ValueError("Pumped volume cannot be negative.")

    energy = power * hours
    cost = energy * tariff
    if not math.isfinite(energy) or not math.isfinite(cost):
        raise ValueError("Calculated energy or cost is not finite.")

    specific_energy = None
    cost_per_m3 = None
    if volume is not None and volume > 0:
        specific_energy = energy / volume
        cost_per_m3 = cost / volume
        if not math.isfinite(specific_energy) or not math.isfinite(cost_per_m3):
            raise ValueError("Calculated unit energy or cost is not finite.")

    return {
        "electrical_input_power_kw": power,
        "operating_hours": hours,
        "electricity_price_per_kwh": tariff,
        "pumped_volume_m3": volume,
        "energy_kwh": energy,
        "electricity_cost": cost,
        "specific_energy_kwh_per_m3": specific_energy,
        "electricity_cost_per_m3": cost_per_m3,
    }
