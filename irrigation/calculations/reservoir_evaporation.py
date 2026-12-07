"""Estimate irrigation reservoir evaporation from reference ET."""

import math


def _finite_nonnegative(value, label, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return number


def calculate_reservoir_evaporation_loss(
    et0_mm_day,
    water_surface_area_m2,
    reservoir_evaporation_coefficient,
):
    """Estimate daily open-water evaporation volume.

    Evaporation depth is ET0 multiplied by a user-supplied reservoir
    coefficient. The coefficient must be appropriate for the reservoir
    exposure and local conditions. Since 1 mm over 1 m2 equals 1 litre,
    the depth converts directly to a daily volume.
    """
    et0 = _finite_nonnegative(et0_mm_day, "Reference ET0")
    area = _finite_nonnegative(water_surface_area_m2, "Water surface area", positive=True)
    coefficient = _finite_nonnegative(
        reservoir_evaporation_coefficient,
        "Reservoir evaporation coefficient",
    )

    evaporation_depth = et0 * coefficient
    volume_l = evaporation_depth * area
    if not math.isfinite(evaporation_depth) or not math.isfinite(volume_l):
        raise ValueError("Calculated reservoir evaporation loss must be finite.")

    return {
        "method": "reference_ET0_times_user_supplied_reservoir_coefficient",
        "inputs": {
            "et0_mm_day": et0,
            "water_surface_area_m2": area,
            "reservoir_evaporation_coefficient": coefficient,
        },
        "evaporation": {
            "estimated_depth_mm_day": evaporation_depth,
            "estimated_volume_l_day": volume_l,
            "estimated_volume_m3_day": volume_l / 1000.0,
        },
        "limitations": [
            "The coefficient is user-supplied and must represent the reservoir surface and local exposure.",
            "A constant surface area is assumed for the daily estimate.",
            "The estimate does not model wind shelter, humidity, water temperature, changing water level, seepage, or rainfall.",
            "ET0 is supplied by the user and is not calculated by this function.",
        ],
    }
