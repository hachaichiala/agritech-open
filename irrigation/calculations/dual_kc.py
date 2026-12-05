"""Calculate crop evapotranspiration using the FAO-56 dual-Kc approach."""

import math


def _finite_nonnegative(value, label, maximum=None):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"{label} must be finite and non-negative.")
    if maximum is not None and number > maximum:
        raise ValueError(f"{label} must not exceed {maximum}.")
    return number


def calculate_fao56_dual_kc_crop_et(
    et0_mm_day,
    basal_crop_coefficient_kcb,
    soil_water_stress_coefficient_ks=1.0,
    soil_evaporation_coefficient_ke=0.0,
):
    """Calculate ETc = (Ks × Kcb + Ke) × ET0.

    Kcb represents crop transpiration under standard conditions, Ks adjusts
    transpiration for root-zone water stress, and Ke represents soil
    evaporation. All coefficients are supplied by the caller.
    """
    et0 = _finite_nonnegative(et0_mm_day, "Reference ET0")
    kcb = _finite_nonnegative(basal_crop_coefficient_kcb, "Basal crop coefficient")
    ks = _finite_nonnegative(
        soil_water_stress_coefficient_ks,
        "Soil-water stress coefficient",
        maximum=1.0,
    )
    ke = _finite_nonnegative(soil_evaporation_coefficient_ke, "Soil evaporation coefficient")

    transpiration_coefficient = ks * kcb
    total_coefficient = transpiration_coefficient + ke
    transpiration_et = transpiration_coefficient * et0
    soil_evaporation_et = ke * et0
    total_etc = total_coefficient * et0
    values = (
        transpiration_coefficient, total_coefficient,
        transpiration_et, soil_evaporation_et, total_etc,
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Dual-Kc crop ET results must be finite.")

    return {
        "method": "FAO56_dual_Kc_ETc_equals_Ks_times_Kcb_plus_Ke_times_ET0",
        "inputs": {
            "et0_mm_day": et0,
            "basal_crop_coefficient_kcb": kcb,
            "soil_water_stress_coefficient_ks": ks,
            "soil_evaporation_coefficient_ke": ke,
        },
        "crop_et": {
            "stress_adjusted_transpiration_coefficient": transpiration_coefficient,
            "total_crop_coefficient": total_coefficient,
            "transpiration_component_mm_day": transpiration_et,
            "soil_evaporation_component_mm_day": soil_evaporation_et,
            "total_adjusted_crop_et_mm_day": total_etc,
        },
        "limitations": [
            "Kcb, Ks, and Ke must represent the crop, soil surface, irrigation method, and current conditions.",
            "Ke is supplied by the user. The function does not calculate exposed and wetted soil fractions or evaporation-layer depletion.",
            "Ks should represent root-zone water stress only and must not include salinity stress.",
            "The calculation does not estimate rainfall, leaching, or changes in soil-water storage.",
        ],
    }
