"""Estimate reservoir seepage from a corrected water-level drawdown test."""

import math


def _finite_nonnegative(value, label, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return number


def estimate_reservoir_seepage_loss(
    observed_water_level_drop_mm,
    evaporation_depth_mm,
    rainfall_depth_mm,
    reservoir_surface_area_m2,
    test_duration_days,
):
    """Estimate seepage as observed drawdown minus evaporation plus rainfall.

    The test assumes no inflow, irrigation withdrawal, pumping, or other
    water transfers during the observation period.
    """
    observed_drop = _finite_nonnegative(
        observed_water_level_drop_mm, "Observed water-level drop"
    )
    evaporation = _finite_nonnegative(evaporation_depth_mm, "Evaporation depth")
    rainfall = _finite_nonnegative(rainfall_depth_mm, "Rainfall depth")
    area = _finite_nonnegative(
        reservoir_surface_area_m2, "Reservoir surface area", positive=True
    )
    duration = _finite_nonnegative(
        test_duration_days, "Test duration", positive=True
    )

    residual_depth = observed_drop - evaporation + rainfall
    seepage_depth = max(0.0, residual_depth)
    seepage_volume = seepage_depth * area / 1000.0
    seepage_volume_l = seepage_volume * 1000.0
    seepage_rate = seepage_depth / duration
    values = (residual_depth, seepage_depth, seepage_volume, seepage_volume_l, seepage_rate)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Calculated reservoir seepage results must be finite.")

    status = (
        "positive_seepage_residual"
        if residual_depth > 0
        else "non_positive_residual_check_measurements"
    )
    return {
        "method": "observed_drawdown_minus_evaporation_plus_rainfall",
        "inputs": {
            "observed_water_level_drop_mm": observed_drop,
            "evaporation_depth_mm": evaporation,
            "rainfall_depth_mm": rainfall,
            "reservoir_surface_area_m2": area,
            "test_duration_days": duration,
        },
        "seepage_assessment": {
            "uncorrected_water_balance_residual_mm": residual_depth,
            "estimated_seepage_loss_depth_mm": seepage_depth,
            "estimated_seepage_loss_volume_m3": seepage_volume,
            "estimated_seepage_loss_l": seepage_volume_l,
            "average_seepage_rate_mm_day": seepage_rate,
            "status": status,
        },
        "limitations": [
            "The test requires no inflow, pumping, irrigation withdrawal, or other water transfers during the observation period.",
            "Evaporation must be estimated for the reservoir surface and test period.",
            "Reservoir surface area is assumed constant during the test.",
            "A non-positive residual indicates that measurement uncertainty or unaccounted inflows and losses should be checked.",
            "The result is a field screening estimate and does not locate leaks or distinguish seepage through the bed from bank leakage.",
        ],
    }
