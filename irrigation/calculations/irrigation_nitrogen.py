"""Estimate nitrogen delivered with irrigation water from nitrate-N analysis.

Concentrations are expressed as mg/L of nitrogen (NO3-N), not mg/L of
nitrate ion (NO3-). The estimate is a nutrient-accounting aid, not a
prediction of plant-available nitrogen.
"""

import math


def _finite_non_negative(value, name):
    if (
        not isinstance(value, (int, float))
        or isinstance(value, bool)
        or not math.isfinite(value)
        or value < 0
    ):
        raise ValueError(f"{name} must be a finite non-negative number.")
    return float(value)


def calculate_irrigation_nitrogen_contribution(
    nitrate_n_mg_l,
    irrigation_depth_mm,
    irrigated_area_m2,
):
    """Estimate nitrogen mass applied in irrigation water.

    Args:
        nitrate_n_mg_l: Laboratory concentration reported as NO3-N, in mg/L.
        irrigation_depth_mm: Cumulative gross irrigation depth, in mm.
            Zero is valid when no irrigation water was applied.
        irrigated_area_m2: Irrigated area receiving that depth, in m².

    Returns:
        Applied water volume in m³, nitrogen mass in kg, and contribution
        in kg/ha.
    """
    concentration = _finite_non_negative(nitrate_n_mg_l, "Nitrate-N")
    depth = _finite_non_negative(irrigation_depth_mm, "Irrigation depth")
    area = _finite_non_negative(irrigated_area_m2, "Irrigated area")
    if area == 0:
        raise ValueError("Irrigated area must be greater than zero.")

    water_volume_m3 = depth * area / 1000.0
    nitrogen_mass_kg = concentration * water_volume_m3 / 1000.0
    nitrogen_kg_ha = nitrogen_mass_kg * 10000.0 / area
    if not all(
        math.isfinite(value)
        for value in (water_volume_m3, nitrogen_mass_kg, nitrogen_kg_ha)
    ):
        raise ValueError("Calculated irrigation volume or nitrogen mass exceeds the supported numeric range.")

    return {
        "nitrate_n_mg_l": concentration,
        "irrigation_depth_mm": depth,
        "irrigated_area_m2": area,
        "irrigation_water_volume_m3": water_volume_m3,
        "nitrogen_applied_kg": nitrogen_mass_kg,
        "nitrogen_applied_kg_ha": nitrogen_kg_ha,
        "concentration_basis": "nitrate_n_as_nitrogen",
        "method": "nitrate_n_concentration_times_applied_irrigation_volume",
        "limitations": [
            "Input concentration must be reported as nitrate-N (NO3-N), not nitrate ion (NO3-).",
            "The estimate assumes the measured concentration represents all irrigation water applied over the stated depth.",
            "Applied nitrogen is not equal to plant-available nitrogen; account for soil processes, drainage, uptake, and other nitrogen sources separately.",
            "Do not add this amount to a fertilizer plan without accounting for the crop nitrogen budget and local recommendations.",
        ],
    }


def convert_nitrate_ion_to_nitrate_n(nitrate_ion_mg_l):
    """Convert nitrate ion (NO3-) mg/L to nitrate-N (NO3-N) mg/L."""
    nitrate = _finite_non_negative(nitrate_ion_mg_l, "Nitrate ion")
    result = nitrate * (14.0 / 62.0)
    if not math.isfinite(result):
        raise ValueError("Converted nitrate-N concentration exceeds the supported numeric range.")
    return result
