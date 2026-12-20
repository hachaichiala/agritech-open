"""Fit a linear calibration from raw soil-moisture sensor readings."""

import math


def _finite(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{label} must be a finite number.")
    return number


def calibrate_soil_moisture_sensor(paired_measurements):
    """Fit reference volumetric water content against raw sensor readings.

    Each pair requires sensor_reading and reference_vwc. Reference VWC is
    expressed as m3/m3 in the range 0..1. At least three paired measurements
    are required. The fitted linear equation is VWC = slope * reading + intercept.
    """
    if not isinstance(paired_measurements, (list, tuple)) or len(paired_measurements) < 3:
        raise ValueError("At least three paired sensor measurements are required.")

    readings = []
    references = []
    for index, pair in enumerate(paired_measurements, start=1):
        if not isinstance(pair, dict):
            raise ValueError(f"Measurement {index} must be a dictionary.")
        reading = _finite(pair.get("sensor_reading"), f"Sensor reading {index}")
        reference = _finite(pair.get("reference_vwc"), f"Reference VWC {index}")
        if reference < 0 or reference > 1:
            raise ValueError(f"Reference VWC {index} must be between 0 and 1.")
        readings.append(reading)
        references.append(reference)

    if len(set(readings)) < 2:
        raise ValueError("Sensor readings must contain at least two distinct values.")

    mean_reading = math.fsum(readings) / len(readings)
    mean_reference = math.fsum(references) / len(references)
    centered_readings = [value - mean_reading for value in readings]
    centered_references = [value - mean_reference for value in references]
    sum_xx = math.fsum(value * value for value in centered_readings)
    sum_xy = math.fsum(
        x * y for x, y in zip(centered_readings, centered_references)
    )
    if sum_xx <= 0 or not math.isfinite(sum_xx) or not math.isfinite(sum_xy):
        raise ValueError("Sensor calibration regression is not numerically valid.")

    slope = sum_xy / sum_xx
    intercept = mean_reference - slope * mean_reading
    if not math.isfinite(slope) or not math.isfinite(intercept):
        raise ValueError("Calibration coefficients must be finite.")

    predictions = []
    residuals = []
    for reading, reference in zip(readings, references):
        predicted = slope * reading + intercept
        residual = reference - predicted
        if not math.isfinite(predicted) or not math.isfinite(residual):
            raise ValueError("Calibration predictions must be finite.")
        predictions.append(predicted)
        residuals.append(residual)

    sum_squared_error = math.fsum(value * value for value in residuals)
    sum_total_squares = math.fsum(value * value for value in centered_references)
    rmse = math.sqrt(sum_squared_error / len(readings))
    r_squared = (
        1.0 - sum_squared_error / sum_total_squares
        if sum_total_squares > 0 and len(set(references)) > 1 else None
    )
    if not math.isfinite(rmse) or (
        r_squared is not None and not math.isfinite(r_squared)
    ):
        raise ValueError("Calibration fit statistics must be finite.")

    out_of_range = sum(value < 0 or value > 1 for value in predictions)
    return {
        "method": "ordinary_least_squares_linear_sensor_calibration",
        "equation": {
            "form": "reference_vwc = slope * sensor_reading + intercept",
            "slope": slope,
            "intercept": intercept,
        },
        "fit": {
            "sample_count": len(readings),
            "r_squared": r_squared,
            "root_mean_square_error_vwc": rmse,
            "predictions_outside_physical_vwc_range_count": out_of_range,
        },
        "calibration_points": [
            {
                "sensor_reading": reading,
                "reference_vwc": reference,
                "predicted_vwc": predicted,
                "residual_vwc": residual,
            }
            for reading, reference, predicted, residual in zip(
                readings, references, predictions, residuals
            )
        ],
        "limitations": [
            "Reference VWC must come from a suitable gravimetric or independently calibrated method.",
            "A linear model may not represent the full response of capacitance, TDR, or other sensor technologies.",
            "Use measurements across the expected soil moisture range and relevant soil conditions.",
            "Predictions outside 0..1 are reported and are not clipped to physical bounds.",
            "Calibration is specific to the sensor, soil, installation, salinity, bulk density, and temperature conditions represented by the samples.",
        ],
    }



def apply_soil_moisture_sensor_calibration(sensor_reading, calibration):
    """Convert one raw sensor reading with a fitted calibration, without clipping."""
    reading = _finite(sensor_reading, "Raw sensor reading")
    if not isinstance(calibration, dict):
        raise ValueError("Sensor calibration must be a calibration result object.")
    equation = calibration.get("equation")
    if not isinstance(equation, dict):
        raise ValueError("Sensor calibration result is missing its equation.")
    slope = _finite(equation.get("slope"), "Calibration slope")
    intercept = _finite(equation.get("intercept"), "Calibration intercept")
    points = calibration.get("calibration_points")
    if not isinstance(points, list) or len(points) < 3:
        raise ValueError("Sensor calibration result must include at least three calibration points.")
    calibration_readings = [
        _finite(point.get("sensor_reading"), "Calibration-point sensor reading")
        for point in points if isinstance(point, dict)
    ]
    if len(calibration_readings) != len(points):
        raise ValueError("Sensor calibration points must be valid measurement objects.")
    minimum_reading = min(calibration_readings)
    maximum_reading = max(calibration_readings)
    predicted = slope * reading + intercept
    if not math.isfinite(predicted):
        raise ValueError("Calibrated VWC must be finite.")
    if predicted < 0 or predicted > 1:
        raise ValueError(
            "Calibrated VWC falls outside the physical 0..1 range. "
            "Review the sensor reading, calibration, and soil conditions."
        )
    if reading < minimum_reading or reading > maximum_reading:
        raise ValueError(
            "Raw sensor reading is outside the calibrated measurement range "
            f"({minimum_reading}..{maximum_reading}). Extrapolation is not accepted."
        )
    return predicted
