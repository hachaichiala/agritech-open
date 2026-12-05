"""Assess fertigation injector flow against its nominal rate."""

import math


def _finite(value, label, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return number


def assess_fertigation_injector_flow(
    measured_stock_volume_l,
    measurement_duration_minutes,
    nominal_injector_flow_lph,
    acceptable_deviation_percent=10.0,
):
    """Compare measured stock-solution drawdown with nominal injector flow."""
    volume = _finite(measured_stock_volume_l, "Measured stock volume", positive=True)
    duration = _finite(
        measurement_duration_minutes, "Measurement duration", positive=True
    )
    nominal = _finite(
        nominal_injector_flow_lph, "Nominal injector flow", positive=True
    )
    tolerance = _finite(acceptable_deviation_percent, "Acceptable deviation")

    measured_flow = volume * 60.0 / duration
    deviation = (measured_flow - nominal) / nominal * 100.0
    values = (measured_flow, deviation)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Measured injector flow assessment must be finite.")

    if deviation < -tolerance and not math.isclose(
        deviation, -tolerance, rel_tol=0.0, abs_tol=1e-9
    ):
        status = "under_injection"
    elif deviation > tolerance and not math.isclose(
        deviation, tolerance, rel_tol=0.0, abs_tol=1e-9
    ):
        status = "over_injection"
    else:
        status = "within_tolerance"

    return {
        "method": "measured_stock_tank_volume_drawdown_per_elapsed_time",
        "measurements": {
            "measured_stock_volume_l": volume,
            "measurement_duration_minutes": duration,
            "nominal_injector_flow_lph": nominal,
        },
        "assessment": {
            "measured_injector_flow_lph": measured_flow,
            "flow_difference_lph": measured_flow - nominal,
            "flow_deviation_percent": deviation,
            "acceptable_deviation_percent": tolerance,
            "status": status,
        },
        "limitations": [
            "Measure stock-tank volume decrease under stable injector operation.",
            "The measurement must exclude tank refill, leakage, and other withdrawals.",
            "Injector flow may vary with pressure, viscosity, solution density, and suction conditions.",
            "The result does not verify nutrient concentration or chemical compatibility in the irrigation line.",
        ],
    }
