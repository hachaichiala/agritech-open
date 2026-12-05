"""Calculate crop water productivity from harvest, irrigation, and ET."""

import math


def _finite_nonnegative(value, label, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return number


def calculate_crop_water_productivity(
    harvested_yield_kg,
    irrigation_volume_m3,
    actual_crop_et_mm,
    cultivated_area_m2,
):
    """Calculate yield per irrigation volume and per actual ET volume.

    Actual ET volume is actual ET depth multiplied by cultivated area.
    One millimetre over one square metre equals one litre.
    """
    yield_kg = _finite_nonnegative(harvested_yield_kg, "Harvested yield")
    irrigation_volume = _finite_nonnegative(
        irrigation_volume_m3, "Irrigation volume", positive=True
    )
    et_depth = _finite_nonnegative(actual_crop_et_mm, "Actual crop ET", positive=True)
    area = _finite_nonnegative(cultivated_area_m2, "Cultivated area", positive=True)

    et_volume_m3 = et_depth * area / 1000.0
    irrigation_depth_mm = irrigation_volume * 1000.0 / area
    irrigation_productivity = yield_kg / irrigation_volume
    et_productivity = yield_kg / et_volume_m3
    yield_t_ha = yield_kg / area * 10.0
    values = (
        et_volume_m3, irrigation_depth_mm, irrigation_productivity,
        et_productivity, yield_t_ha,
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Calculated crop water productivity must be finite.")

    return {
        "method": "harvested_yield_per_irrigation_and_actual_ET_water_volumes",
        "inputs": {
            "harvested_yield_kg": yield_kg,
            "irrigation_volume_m3": irrigation_volume,
            "actual_crop_et_mm": et_depth,
            "cultivated_area_m2": area,
        },
        "water_balance": {
            "irrigation_application_depth_mm": irrigation_depth_mm,
            "actual_crop_et_volume_m3": et_volume_m3,
        },
        "productivity": {
            "irrigation_water_productivity_kg_m3": irrigation_productivity,
            "actual_ET_water_productivity_kg_m3": et_productivity,
            "harvested_yield_t_ha": yield_t_ha,
        },
        "limitations": [
            "Harvested yield and water volumes must refer to the same crop area and production period.",
            "Irrigation water productivity uses irrigation volume only and does not account for rainfall or groundwater contributions.",
            "Actual-ET water productivity uses total crop ET depth and does not identify the source of water consumed.",
            "The calculation does not adjust yield for quality, crop moisture content, or marketable fraction.",
        ],
    }
