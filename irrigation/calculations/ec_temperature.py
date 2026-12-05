"""Temperature-correct measured irrigation-water EC to a reference temperature.

Uses the linear compensation relation EC_ref = EC_measured /
(1 + alpha * (T_measured - T_ref)). The default alpha is 0.02 per °C;
use a coefficient supplied by the meter or a sample-specific calibration
when available.
"""

import math


def _finite_number(value, name):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{name} must be a finite number.")
    try:
        number = float(value)
    except (OverflowError, TypeError, ValueError):
        raise ValueError(f"{name} must be a finite number.") from None
    if not math.isfinite(number):
        raise ValueError(f"{name} must be a finite number.")
    return number


def correct_irrigation_ec_temperature(
    measured_ec_ds_m,
    measured_temperature_c,
    reference_temperature_c=25.0,
    temperature_coefficient_per_c=0.02,
):
    """Correct an EC reading to a reference temperature.

    Args:
        measured_ec_ds_m: Measured electrical conductivity in dS/m.
        measured_temperature_c: Sample temperature when EC was measured.
        reference_temperature_c: Target temperature, normally 25 °C.
        temperature_coefficient_per_c: Fractional EC change per °C.
            The default 0.02 represents an approximate 2% per °C.
            Supply the meter's coefficient when known.

    Returns:
        Corrected EC, correction factor, and the calculation inputs.
    """
    ec = _finite_number(measured_ec_ds_m, "Measured EC")
    measured_temp = _finite_number(
        measured_temperature_c, "Measured temperature"
    )
    reference_temp = _finite_number(
        reference_temperature_c, "Reference temperature"
    )
    coefficient = _finite_number(
        temperature_coefficient_per_c, "Temperature coefficient"
    )

    if ec < 0:
        raise ValueError("Measured EC must be non-negative.")
    if coefficient < 0:
        raise ValueError("Temperature coefficient must be non-negative.")

    temperature_difference = measured_temp - reference_temp
    denominator = 1.0 + coefficient * temperature_difference
    if not math.isfinite(denominator) or denominator <= 0:
        raise ValueError("Temperature correction denominator must be positive and finite.")

    correction_factor = 1.0 / denominator
    corrected_ec = ec * correction_factor
    if not math.isfinite(corrected_ec):
        raise ValueError("Corrected EC must be finite.")

    return {
        "measured_ec_ds_m": ec,
        "measured_temperature_c": measured_temp,
        "reference_temperature_c": reference_temp,
        "temperature_coefficient_per_c": coefficient,
        "temperature_difference_c": temperature_difference,
        "correction_factor": correction_factor,
        "corrected_ec_ds_m_at_reference_temperature": corrected_ec,
        "method": "linear_temperature_compensation",
        "limitations": [
            "The default 0.02 per °C coefficient is an approximation, not a universal property of every water sample.",
            "Use the conductivity meter's documented coefficient or a sample-specific calibration when available.",
            "Linear compensation becomes less reliable as the sample temperature moves farther from the reference temperature.",
            "Do not correct a reading a second time when the meter already applied automatic temperature compensation.",
        ],
    }
