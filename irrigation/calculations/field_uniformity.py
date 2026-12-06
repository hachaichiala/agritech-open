"""Field-measured irrigation distribution uniformity from catch-can samples."""
import math

def assess_field_distribution_uniformity(catch_volumes):
    """Calculate low-quarter DU, Christiansen CU, and CV from equal-duration samples.

    All volumes must use the same unit and represent the same collection period.
    At least four spatially representative samples are required.
    """
    if not isinstance(catch_volumes, (list, tuple)) or len(catch_volumes) < 4:
        raise ValueError("Catch volumes must contain at least four samples.")
    values = []
    for index, value in enumerate(catch_volumes, start=1):
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise ValueError(f"Catch volume {index} must be a finite number.")
        value = float(value)
        if not math.isfinite(value) or value < 0:
            raise ValueError(f"Catch volume {index} must be finite and non-negative.")
        values.append(value)
    mean = sum(values) / len(values)
    if mean <= 0:
        raise ValueError("Mean catch volume must be greater than zero.")
    low_quarter_count = max(1, math.ceil(len(values) * 0.25))
    low_quarter = sorted(values)[:low_quarter_count]
    low_quarter_mean = sum(low_quarter) / low_quarter_count
    mean_absolute_deviation = sum(abs(value - mean) for value in values) / len(values)
    variance = sum((value - mean) ** 2 for value in values) / len(values)
    standard_deviation = math.sqrt(variance)
    return {
        "method": "field_catch_can_low_quarter_DU_and_Christiansen_CU",
        "sample_count": len(values),
        "mean_catch_volume": mean,
        "minimum_catch_volume": min(values),
        "maximum_catch_volume": max(values),
        "low_quarter_sample_count": low_quarter_count,
        "low_quarter_mean_volume": low_quarter_mean,
        "distribution_uniformity_low_quarter_percent": 100.0 * low_quarter_mean / mean,
        "christiansen_uniformity_coefficient_percent": 100.0 * (1.0 - mean_absolute_deviation / mean),
        "coefficient_of_variation_percent": 100.0 * standard_deviation / mean,
        "limitations": [
            "All catch volumes must use the same unit and collection duration.",
            "Place samples at representative locations across the irrigated area.",
            "The result evaluates spatial application distribution during the test, not crop-water application efficiency.",
            "The calculation does not diagnose whether non-uniformity comes from pressure, emitter blockage, spacing, wind, or measurement error.",
            "Use the same operating pressure and stable flow conditions as normal irrigation."]
    }