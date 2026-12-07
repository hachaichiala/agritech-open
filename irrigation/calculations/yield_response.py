"""Estimate crop yield response to seasonal water deficit using FAO Ky."""

import math


def _finite_nonnegative(value, label, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return number


def estimate_crop_yield_response_to_water_deficit(
    potential_yield,
    yield_response_factor_ky,
    actual_crop_et_mm,
    maximum_crop_et_mm,
):
    """Apply the FAO yield-response relation 1 - Ya/Ym = Ky(1 - ETa/ETm).

    Potential yield and estimated yield retain the same caller-supplied unit.
    Ky must represent the crop and growth period being assessed.
    """
    potential = _finite_nonnegative(potential_yield, "Potential yield", positive=True)
    ky = _finite_nonnegative(yield_response_factor_ky, "Yield response factor Ky")
    actual_et = _finite_nonnegative(actual_crop_et_mm, "Actual crop ET")
    maximum_et = _finite_nonnegative(maximum_crop_et_mm, "Maximum crop ET", positive=True)
    if actual_et > maximum_et:
        raise ValueError("Actual crop ET must not exceed maximum crop ET.")

    relative_et_deficit = 1.0 - actual_et / maximum_et
    relative_yield_reduction = ky * relative_et_deficit
    relative_yield_fraction = 1.0 - relative_yield_reduction
    reduction_percent = relative_yield_reduction * 100.0
    values = (
        relative_et_deficit, relative_yield_reduction,
        relative_yield_fraction, reduction_percent,
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Calculated crop yield response must be finite.")

    outside_linear_range = relative_yield_reduction > 1.0
    estimated_yield = (
        potential * relative_yield_fraction
        if not outside_linear_range else None
    )
    if estimated_yield is not None and not math.isfinite(estimated_yield):
        raise ValueError("Estimated actual yield must be finite.")

    return {
        "method": "FAO_water_production_function_1_minus_Ya_over_Ym_equals_Ky_times_1_minus_ETa_over_ETm",
        "inputs": {
            "potential_yield": potential,
            "yield_response_factor_ky": ky,
            "actual_crop_et_mm": actual_et,
            "maximum_crop_et_mm": maximum_et,
        },
        "response": {
            "relative_et_deficit_fraction": relative_et_deficit,
            "relative_yield_reduction_fraction": relative_yield_reduction,
            "relative_yield_reduction_percent": reduction_percent,
            "relative_yield_fraction": relative_yield_fraction,
            "estimated_actual_yield": estimated_yield,
            "status": (
                "outside_linear_response_range"
                if outside_linear_range else "within_linear_response_range"
            ),
        },
        "limitations": [
            "Ky must represent the crop and growth period. Seasonal Ky differs from stage-specific Ky.",
            "Potential yield must be an appropriate water-unlimited yield estimate for the same crop and conditions.",
            "The linear relation is an empirical planning model and may be unreliable under severe water deficits.",
            "The calculation does not account for salinity, pests, nutrient limitations, heat stress, or crop-price effects.",
        ],
    }
