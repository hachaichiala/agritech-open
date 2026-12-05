"""Estimate reservoir evaporation from pan evaporation measurements."""

import math


def _finite_nonnegative(value, label, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return number


def estimate_reservoir_evaporation(
    pan_evaporation_mm_day,
    reservoir_pan_coefficient,
    reservoir_surface_area_m2,
):
    """Estimate daily reservoir evaporation depth and volume.

    Reservoir evaporation depth is pan evaporation multiplied by a
    user-supplied coefficient representative of the pan and reservoir
    exposure conditions.
    """
    pan_evaporation = _finite_nonnegative(
        pan_evaporation_mm_day, "Pan evaporation"
    )
    coefficient = _finite_nonnegative(
        reservoir_pan_coefficient, "Reservoir pan coefficient", positive=True
    )
    area = _finite_nonnegative(
        reservoir_surface_area_m2, "Reservoir surface area", positive=True
    )

    evaporation_depth = pan_evaporation * coefficient
    evaporation_volume = evaporation_depth * area / 1000.0
    evaporation_volume_l = evaporation_volume * 1000.0
    if not all(math.isfinite(value) for value in (evaporation_depth, evaporation_volume, evaporation_volume_l)):
        raise ValueError("Calculated reservoir evaporation must be finite.")

    return {
        "method": "pan_evaporation_times_user_supplied_reservoir_coefficient",
        "inputs": {
            "pan_evaporation_mm_day": pan_evaporation,
            "reservoir_pan_coefficient": coefficient,
            "reservoir_surface_area_m2": area,
        },
        "evaporation": {
            "estimated_reservoir_evaporation_mm_day": evaporation_depth,
            "estimated_reservoir_evaporation_volume_m3_day": evaporation_volume,
            "estimated_reservoir_evaporation_volume_l_day": evaporation_volume_l,
        },
        "limitations": [
            "The coefficient must represent the pan type, exposure, wind, humidity, and reservoir conditions.",
            "A coefficient from a different site or pan installation should not be transferred without validation.",
            "The estimate assumes constant reservoir surface area over the daily period.",
            "The calculation does not account for seepage, leakage, rainfall onto the reservoir, or changes in water level.",
        ],
    }
