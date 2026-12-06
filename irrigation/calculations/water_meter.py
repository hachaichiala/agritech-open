"""Assess irrigation water-meter accuracy against a reference volume."""

import math


def _positive_finite(value, label, allow_zero=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or (number < 0 if allow_zero else number <= 0):
        qualifier = "non-negative" if allow_zero else "positive"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return number


def assess_water_meter_accuracy(
    meter_start_reading_m3,
    meter_end_reading_m3,
    reference_volume_m3,
    acceptable_error_percent=2.0,
):
    """Compare indicated meter volume with a known reference volume.

    The reference volume must come from a more accurate, traceable volumetric
    standard. Error is (indicated - reference) / reference × 100. The
    correction factor is reference / indicated and applies only when the
    meter's error is stable across the operating flow range.
    """
    start = _positive_finite(meter_start_reading_m3, "Starting meter reading", allow_zero=True)
    end = _positive_finite(meter_end_reading_m3, "Ending meter reading", allow_zero=True)
    reference = _positive_finite(reference_volume_m3, "Reference volume")
    tolerance = _positive_finite(acceptable_error_percent, "Acceptable error", allow_zero=True)
    if end <= start:
        raise ValueError("Ending meter reading must exceed starting meter reading.")

    indicated = end - start
    error = indicated - reference
    error_percent = error / reference * 100.0
    correction_factor = reference / indicated
    if not all(math.isfinite(value) for value in (indicated, error, error_percent, correction_factor)):
        raise ValueError("Meter accuracy assessment produced a non-finite result.")

    within_tolerance = abs(error_percent) <= tolerance or math.isclose(
        abs(error_percent), tolerance, rel_tol=0.0, abs_tol=1e-9
    )
    status = "within_tolerance" if within_tolerance else (
        "over_registering" if error_percent > 0 else "under_registering"
    )
    return {
        "method": "meter_indicated_volume_vs_reference_volume",
        "meter": {
            "starting_reading_m3": start,
            "ending_reading_m3": end,
            "indicated_volume_m3": indicated,
        },
        "reference": {
            "reference_volume_m3": reference,
        },
        "assessment": {
            "absolute_error_m3": abs(error),
            "signed_error_m3": error,
            "error_percent": error_percent,
            "acceptable_error_percent": tolerance,
            "status": status,
            "within_tolerance": within_tolerance,
        },
        "correction": {
            "multiplicative_correction_factor": correction_factor,
            "corrected_volume_estimate_m3": indicated * correction_factor,
            "basis": "reference volume divided by indicated meter volume",
        },
        "limitations": [
            "The reference volume must be measured with a more accurate and traceable standard.",
            "A single-point check does not establish accuracy across the meter's full flow range.",
            "Meter installation, straight pipe lengths, air, pulsation, and operating flow may affect field readings.",
            "The correction factor is diagnostic and does not replace meter repair, calibration certification, or manufacturer procedures.",
        ],
    }
