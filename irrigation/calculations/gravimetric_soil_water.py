"""Estimate plant-available soil water from gravimetric lab measurements."""

import math


def _finite(value, label, minimum=0.0, maximum=None, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < minimum or (positive and number == 0):
        qualifier = "positive" if positive else f"at least {minimum}"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    if maximum is not None and number > maximum:
        raise ValueError(f"{label} must not exceed {maximum}.")
    return number


def calculate_available_soil_water_from_gravimetric(
    field_capacity_gravimetric_kg_kg,
    wilting_point_gravimetric_kg_kg,
    dry_bulk_density_kg_m3,
    root_depth_m,
    depletion_fraction,
    water_density_kg_m3=1000.0,
    irrigated_area_m2=None,
    porosity_fraction=None,
):
    """Convert gravimetric FC and WP to volumetric storage and RAW.

    VWC = gravimetric water content × dry bulk density / water density.
    TAW = 1000 × (FC_vwc - WP_vwc) × root depth in mm.
    RAW = depletion fraction × TAW.
    """
    fc_g = _finite(field_capacity_gravimetric_kg_kg, "Gravimetric field capacity")
    wp_g = _finite(wilting_point_gravimetric_kg_kg, "Gravimetric wilting point")
    if fc_g <= wp_g:
        raise ValueError("Gravimetric field capacity must exceed gravimetric wilting point.")
    bulk = _finite(dry_bulk_density_kg_m3, "Dry bulk density", positive=True)
    water_density = _finite(water_density_kg_m3, "Water density", positive=True)
    root_depth = _finite(root_depth_m, "Root depth", positive=True)
    depletion = _finite(depletion_fraction, "Depletion fraction", maximum=1.0)
    area = None
    if irrigated_area_m2 is not None:
        area = _finite(irrigated_area_m2, "Irrigated area", positive=True)
    porosity = None
    if porosity_fraction is not None:
        porosity = _finite(porosity_fraction, "Porosity fraction", maximum=1.0)

    fc_vwc = fc_g * bulk / water_density
    wp_vwc = wp_g * bulk / water_density
    if not all(math.isfinite(value) for value in (fc_vwc, wp_vwc)):
        raise ValueError("Converted volumetric water contents must be finite.")
    if fc_vwc > 1.0 or wp_vwc > 1.0:
        raise ValueError("Converted volumetric water content must not exceed 1.")
    if porosity is not None and fc_vwc > porosity:
        raise ValueError("Converted field capacity exceeds supplied soil porosity.")

    taw_mm = 1000.0 * (fc_vwc - wp_vwc) * root_depth
    raw_mm = depletion * taw_mm
    if not math.isfinite(taw_mm) or not math.isfinite(raw_mm):
        raise ValueError("Calculated soil-water storage depths must be finite.")

    taw_volume = raw_mm_volume = None
    if area is not None:
        taw_volume = taw_mm * area
        raw_volume = raw_mm * area
        if not math.isfinite(taw_volume) or not math.isfinite(raw_volume):
            raise ValueError("Calculated soil-water storage volumes must be finite.")
        taw_volume, raw_volume = taw_volume, raw_volume

    return {
        "method": "gravimetric_to_volumetric_FAO56_TAW_RAW",
        "soil_water": {
            "field_capacity_gravimetric_kg_kg": fc_g,
            "wilting_point_gravimetric_kg_kg": wp_g,
            "field_capacity_vwc_m3_m3": fc_vwc,
            "wilting_point_vwc_m3_m3": wp_vwc,
            "available_water_capacity_m3_m3": fc_vwc - wp_vwc,
            "dry_bulk_density_kg_m3": bulk,
            "water_density_kg_m3": water_density,
            "porosity_fraction": porosity,
            "root_depth_m": root_depth,
            "total_available_water_mm": taw_mm,
            "depletion_fraction": depletion,
            "readily_available_water_mm": raw_mm,
        },
        "storage_volumes": {
            "irrigated_area_m2": area,
            "total_available_water_l": taw_volume,
            "readily_available_water_l": raw_volume,
        },
        "limitations": [
            "Gravimetric field capacity and wilting point must be measured using suitable methods for the sampled soil.",
            "Dry bulk density must represent the same soil layer and sampling location.",
            "Root depth and depletion fraction must reflect the crop and growth stage.",
            "The calculation assumes uniform soil properties and root distribution and does not account for the wetted fraction under drip irrigation.",
            "The estimate does not include rainfall, groundwater contribution, salinity, or layered soil profiles.",
        ],
    }
