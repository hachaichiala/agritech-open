"""Calculate the FAO-56 soil-water stress coefficient for crop ET."""

import math


def _finite_nonnegative(value, label, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return number


def calculate_fao56_water_stress_coefficient(
    total_available_water_mm,
    readily_available_water_mm,
    current_root_zone_depletion_mm,
    et0_mm_day,
    crop_coefficient_kc,
):
    """Calculate Ks and adjust potential crop ET for root-zone water stress.

    FAO-56 relation: Ks = 1 when Dr <= RAW, otherwise
    Ks = (TAW - Dr) / (TAW - RAW), bounded from zero to one.
    Actual crop ET is Ks × Kc × ET0.
    """
    taw = _finite_nonnegative(total_available_water_mm, "Total available water", positive=True)
    raw = _finite_nonnegative(readily_available_water_mm, "Readily available water", positive=True)
    depletion = _finite_nonnegative(
        current_root_zone_depletion_mm, "Current root-zone depletion"
    )
    et0 = _finite_nonnegative(et0_mm_day, "Reference ET0")
    kc = _finite_nonnegative(crop_coefficient_kc, "Crop coefficient")

    if raw > taw:
        raise ValueError("Readily available water must not exceed total available water.")

    if depletion <= raw:
        ks = 1.0
        status = "no_water_stress"
    elif depletion >= taw:
        ks = 0.0
        status = "maximum_water_stress"
    else:
        ks = (taw - depletion) / (taw - raw)
        status = "water_stress"

    potential_etc = kc * et0
    adjusted_etc = ks * potential_etc
    depletion_fraction = depletion / taw
    if not all(math.isfinite(value) for value in (ks, potential_etc, adjusted_etc, depletion_fraction)):
        raise ValueError("Calculated crop water-stress results must be finite.")

    return {
        "method": "FAO56_Ks_linear_reduction_between_RAW_and_TAW",
        "soil_water": {
            "total_available_water_mm": taw,
            "readily_available_water_mm": raw,
            "current_root_zone_depletion_mm": depletion,
            "depletion_fraction_of_TAW": depletion_fraction,
        },
        "crop_water": {
            "et0_mm_day": et0,
            "crop_coefficient_kc": kc,
            "potential_crop_et_mm_day": potential_etc,
            "water_stress_coefficient_ks": ks,
            "adjusted_crop_et_mm_day": adjusted_etc,
            "stress_status": status,
        },
        "limitations": [
            "TAW and RAW must represent the crop, soil, and effective root depth at the current growth stage.",
            "Current depletion must represent the root-zone average, not an uncalibrated point sensor reading.",
            "The FAO-56 Ks relation is a simplified root-zone stress adjustment and does not model crop-specific hydraulic response.",
            "Salinity stress, waterlogging, nutrient stress, and atmospheric stress are not included.",
        ],
    }
