"""Fit emitter discharge response to measured operating pressure."""

import math


def _positive_finite(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{label} must be finite and positive.")
    return number


def fit_emitter_pressure_exponent(measurements):
    """Fit q = k * pressure**x using log-log linear regression.

    Each measurement requires pressure_bar and emitter_flow_lph. At least
    three distinct pressure measurements are required. The fitted exponent
    describes the measured emitter's flow sensitivity to pressure.
    """
    if not isinstance(measurements, (list, tuple)) or len(measurements) < 3:
        raise ValueError("At least three emitter pressure-flow measurements are required.")

    points = []
    for index, item in enumerate(measurements, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Measurement {index} must be a dictionary.")
        pressure = _positive_finite(item.get("pressure_bar"), f"Pressure for measurement {index}")
        flow = _positive_finite(item.get("emitter_flow_lph"), f"Emitter flow for measurement {index}")
        points.append((pressure, flow))

    points.sort(key=lambda item: item[0])
    pressures = [item[0] for item in points]
    if len(set(pressures)) != len(pressures):
        raise ValueError("Pressure measurements must be distinct.")

    log_pressure = [math.log(value) for value in pressures]
    log_flow = [math.log(item[1]) for item in points]
    mean_x = math.fsum(value / len(points) for value in log_pressure)
    mean_y = math.fsum(value / len(points) for value in log_flow)
    centered_x = [value - mean_x for value in log_pressure]
    centered_y = [value - mean_y for value in log_flow]
    sum_xx = math.fsum(value * value for value in centered_x)
    sum_xy = math.fsum(x * y for x, y in zip(centered_x, centered_y))
    if sum_xx <= 0 or not math.isfinite(sum_xx) or not math.isfinite(sum_xy):
        raise ValueError("Pressure-flow measurements do not support a valid regression.")

    exponent = sum_xy / sum_xx
    log_k = mean_y - exponent * mean_x
    if not math.isfinite(exponent) or not math.isfinite(log_k):
        raise ValueError("Fitted emitter pressure coefficients must be finite.")
    try:
        coefficient_k = math.exp(log_k)
    except OverflowError:
        raise ValueError("Fitted emitter flow coefficient must be finite.") from None
    if not math.isfinite(coefficient_k) or coefficient_k <= 0:
        raise ValueError("Fitted emitter flow coefficient must be finite and positive.")

    predictions = []
    residuals = []
    for pressure, observed_flow in points:
        log_prediction = log_k + exponent * math.log(pressure)
        try:
            predicted_flow = math.exp(log_prediction)
        except OverflowError:
            raise ValueError("Predicted emitter flow must be finite.") from None
        residual = math.log(observed_flow) - log_prediction
        if not math.isfinite(predicted_flow) or not math.isfinite(residual):
            raise ValueError("Predicted emitter flow must be finite.")
        residuals.append(residual)
        predictions.append({
            "pressure_bar": pressure,
            "observed_flow_lph": observed_flow,
            "predicted_flow_lph": predicted_flow,
            "residual_log_flow": residual,
        })

    sum_error = math.fsum(value * value for value in residuals)
    sum_total = math.fsum(value * value for value in centered_y)
    r_squared = 1.0 - sum_error / sum_total if sum_total > 0 else None
    if r_squared is not None and not math.isfinite(r_squared):
        raise ValueError("Emitter pressure fit statistic must be finite.")

    return {
        "method": "log_log_fit_of_emitter_flow_equals_k_times_pressure_to_exponent_x",
        "model": {
            "flow_coefficient_k": coefficient_k,
            "pressure_exponent_x": exponent,
            "equation": "flow_lph = k * pressure_bar**x",
        },
        "fit": {
            "sample_count": len(points),
            "r_squared_log_space": r_squared,
            "measurements": predictions,
        },
        "limitations": [
            "Pressure and flow measurements must represent the same emitter type under stable conditions.",
            "The fitted exponent describes the measured pressure range and should not be extrapolated beyond it.",
            "A low exponent may indicate pressure compensation but does not certify emitter performance or operating range.",
            "Manufacturing variation, filtration, clogging, temperature, and measurement error may affect the fitted response.",
        ],
    }
