"""Predict emitter discharge at a target pressure from a reference point."""

import math


def _positive_finite(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{label} must be finite and positive.")
    return number


def predict_emitter_flow_at_pressure(
    reference_flow_lph,
    reference_pressure_bar,
    target_pressure_bar,
    pressure_exponent,
):
    """Predict q at target pressure using q2 = q1 * (P2/P1)**x.

    The pressure exponent must represent the installed emitter and the
    reference and target pressures must remain within its validated range.
    """
    reference_flow = _positive_finite(reference_flow_lph, "Reference emitter flow")
    reference_pressure = _positive_finite(
        reference_pressure_bar, "Reference pressure"
    )
    target_pressure = _positive_finite(target_pressure_bar, "Target pressure")
    if (
        not isinstance(pressure_exponent, (int, float))
        or isinstance(pressure_exponent, bool)
        or not math.isfinite(pressure_exponent)
        or pressure_exponent < 0
    ):
        raise ValueError("Pressure exponent must be finite and non-negative.")

    log_ratio = math.log(target_pressure) - math.log(reference_pressure)
    log_predicted_flow = math.log(reference_flow) + float(pressure_exponent) * log_ratio
    try:
        predicted_flow = math.exp(log_predicted_flow)
    except OverflowError:
        raise ValueError("Predicted emitter flow must be finite.") from None
    flow_ratio = predicted_flow / reference_flow
    change_percent = (flow_ratio - 1.0) * 100.0
    values = (predicted_flow, flow_ratio, change_percent)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Predicted emitter flow results must be finite.")

    return {
        "method": "emitter_power_law_reference_flow_pressure_ratio",
        "inputs": {
            "reference_flow_lph": reference_flow,
            "reference_pressure_bar": reference_pressure,
            "target_pressure_bar": target_pressure,
            "pressure_exponent": float(pressure_exponent),
        },
        "prediction": {
            "predicted_emitter_flow_lph": predicted_flow,
            "predicted_to_reference_flow_ratio": flow_ratio,
            "predicted_flow_change_percent": change_percent,
        },
        "limitations": [
            "The pressure exponent must represent the installed emitter and the tested pressure range.",
            "Reference and target pressures must use the same measurement basis and be within the emitter's operating range.",
            "The power-law estimate does not model manufacturing variation, clogging, aging, temperature, or pressure transients.",
            "Use direct emitter flow measurements to verify predictions in the field.",
        ],
    }
