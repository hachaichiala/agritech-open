"""Assess measured field pressure variation and its emitter-flow implication."""

import math


def _positive_finite(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{label} must be finite and positive.")
    return number


def assess_field_pressure_uniformity(
    pressure_readings_bar,
    emitter_pressure_exponent,
):
    """Summarize pressure spread and estimate flow ratio using q ∝ P**x.

    Pressure readings should be collected simultaneously or under stable
    operating conditions at representative lateral positions. The exponent
    must come from manufacturer data or a suitable measured pressure-flow fit.
    """
    if not isinstance(pressure_readings_bar, (list, tuple)) or len(pressure_readings_bar) < 2:
        raise ValueError("At least two field pressure readings are required.")
    if (
        not isinstance(emitter_pressure_exponent, (int, float))
        or isinstance(emitter_pressure_exponent, bool)
        or not math.isfinite(emitter_pressure_exponent)
        or emitter_pressure_exponent < 0
    ):
        raise ValueError("Emitter pressure exponent must be finite and non-negative.")

    pressures = [
        _positive_finite(value, f"Pressure reading {index}")
        for index, value in enumerate(pressure_readings_bar, start=1)
    ]
    mean_pressure = math.fsum(value / len(pressures) for value in pressures)
    minimum = min(pressures)
    maximum = max(pressures)
    pressure_spread = (maximum - minimum) / mean_pressure * 100.0
    pressure_ratio = minimum / maximum
    predicted_flow_ratio = pressure_ratio ** float(emitter_pressure_exponent)
    predicted_flow_variation = (1.0 - predicted_flow_ratio) * 100.0
    values = (
        mean_pressure, pressure_spread, pressure_ratio,
        predicted_flow_ratio, predicted_flow_variation,
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Field pressure uniformity results must be finite.")

    return {
        "method": "measured_pressure_spread_and_emitter_power_law_flow_response",
        "pressure": {
            "sample_count": len(pressures),
            "readings_bar": pressures,
            "minimum_pressure_bar": minimum,
            "maximum_pressure_bar": maximum,
            "mean_pressure_bar": mean_pressure,
            "pressure_spread_percent_of_mean": pressure_spread,
        },
        "emitter_flow_implication": {
            "emitter_pressure_exponent": float(emitter_pressure_exponent),
            "minimum_to_maximum_pressure_ratio": pressure_ratio,
            "predicted_minimum_to_maximum_emitter_flow_ratio": predicted_flow_ratio,
            "predicted_flow_variation_percent": predicted_flow_variation,
        },
        "limitations": [
            "Pressure measurements must represent stable operating conditions and comparable locations.",
            "The emitter pressure exponent must represent the installed emitter type and tested pressure range.",
            "The predicted flow ratio uses the power-law response and does not replace direct emitter discharge measurements.",
            "The calculation does not diagnose pressure-loss causes, filter restriction, valve settings, or elevation effects.",
        ],
    }
