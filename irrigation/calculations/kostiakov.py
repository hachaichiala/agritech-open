"""Fit a Kostiakov empirical model to cumulative infiltration data."""

import math


def _positive_finite(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{label} must be finite and positive.")
    return number


def fit_kostiakov_infiltration_model(measurements):
    """Fit cumulative infiltration F = k * t**a using log-linear regression.

    Each measurement requires positive time_hours and positive cumulative
    infiltration_mm. At least three distinct times are required. The fitted
    exponent must be between zero and one for the classical Kostiakov form.
    """
    if not isinstance(measurements, (list, tuple)) or len(measurements) < 3:
        raise ValueError("At least three positive-time infiltration measurements are required.")

    points = []
    for index, item in enumerate(measurements, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Measurement {index} must be a dictionary.")
        time = _positive_finite(item.get("time_hours"), f"Time for measurement {index}")
        depth = _positive_finite(
            item.get("cumulative_infiltration_mm"),
            f"Cumulative infiltration for measurement {index}",
        )
        points.append((time, depth))

    points.sort(key=lambda item: item[0])
    times = [item[0] for item in points]
    depths = [item[1] for item in points]
    if len(set(times)) != len(times):
        raise ValueError("Infiltration measurement times must be distinct.")
    if any(later < earlier for earlier, later in zip(depths, depths[1:])):
        raise ValueError("Cumulative infiltration must not decrease with time.")

    log_times = [math.log(value) for value in times]
    log_depths = [math.log(value) for value in depths]
    mean_x = math.fsum(log_times) / len(log_times)
    mean_y = math.fsum(log_depths) / len(log_depths)
    centered_x = [value - mean_x for value in log_times]
    centered_y = [value - mean_y for value in log_depths]
    sum_xx = math.fsum(value * value for value in centered_x)
    sum_xy = math.fsum(x * y for x, y in zip(centered_x, centered_y))
    if sum_xx <= 0 or not math.isfinite(sum_xx) or not math.isfinite(sum_xy):
        raise ValueError("Infiltration measurements do not support a valid regression.")

    exponent = sum_xy / sum_xx
    log_k = mean_y - exponent * mean_x
    if not math.isfinite(exponent) or not math.isfinite(log_k):
        raise ValueError("Fitted Kostiakov coefficients must be finite.")
    if not 0.0 < exponent < 1.0:
        raise ValueError("Fitted Kostiakov exponent must be between 0 and 1.")
    try:
        coefficient_k = math.exp(log_k)
    except OverflowError:
        raise ValueError("Fitted Kostiakov coefficient must be finite.") from None
    if not math.isfinite(coefficient_k) or coefficient_k <= 0:
        raise ValueError("Fitted Kostiakov coefficient must be finite and positive.")

    results = []
    residuals = []
    for time, observed in points:
        log_prediction = log_k + exponent * math.log(time)
        try:
            predicted = math.exp(log_prediction)
        except OverflowError:
            raise ValueError("Predicted infiltration must be finite.") from None
        rate = exponent * predicted / time
        residual = observed - predicted
        if not all(math.isfinite(value) for value in (predicted, rate, residual)):
            raise ValueError("Predicted infiltration results must be finite.")
        residuals.append(math.log(observed) - log_prediction)
        results.append({
            "time_hours": time,
            "observed_cumulative_infiltration_mm": observed,
            "predicted_cumulative_infiltration_mm": predicted,
            "predicted_infiltration_rate_mm_h": rate,
            "residual_mm": residual,
        })

    sum_error = math.fsum(value * value for value in residuals)
    sum_total = math.fsum(value * value for value in centered_y)
    r_squared = 1.0 - sum_error / sum_total if sum_total > 0 else None
    if r_squared is not None and not math.isfinite(r_squared):
        raise ValueError("Kostiakov fit statistic must be finite.")

    return {
        "method": "classical_Kostiakov_F_equals_k_times_t_to_power_a",
        "model": {
            "coefficient_k_mm_per_hour_power_a": coefficient_k,
            "exponent_a": exponent,
            "cumulative_infiltration_equation": "F_mm = k * time_hours**a",
            "infiltration_rate_equation": "f_mm_h = a * k * time_hours**(a - 1)",
        },
        "fit": {
            "sample_count": len(points),
            "r_squared_log_space": r_squared,
            "measurements": results,
        },
        "limitations": [
            "The classical Kostiakov model has no non-zero long-term steady infiltration rate.",
            "The fit is empirical and should be used within the measured time and soil-condition range.",
            "The model does not account for soil layering, changing water table, crusting, or rainfall intensity.",
            "Use the Kostiakov-Lewis form or another model when a non-zero steady infiltration term is required.",
        ],
    }
