"""Daily root-zone water balance using a simple soil-water bucket."""
import math

def _number(value, label, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    value = float(value)
    if not math.isfinite(value) or value < 0 or (positive and value <= 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return value

def calculate_daily_root_zone_water_balance(
    initial_vwc, field_capacity_vwc, wilting_point_vwc, root_depth_m,
    crop_et_mm, effective_rainfall_mm=0.0, net_irrigation_mm=0.0,
    irrigated_area_m2=None,
):
    """Update root-zone available water for one day.

    Rainfall and irrigation depths are effective water entering the root zone.
    Irrigation depth is net infiltrated depth, not gross applied depth.
    The bucket caps storage at field capacity and records excess as drainage.
    """
    fc = _number(field_capacity_vwc, "Field capacity")
    wp = _number(wilting_point_vwc, "Wilting point")
    initial = _number(initial_vwc, "Initial soil-water content")
    if fc > 1 or wp > 1 or initial > 1 or fc <= wp:
        raise ValueError("Soil-water contents must satisfy 0 <= wilting point < field capacity <= 1 and 0 <= initial content <= 1.")
    depth = _number(root_depth_m, "Root depth", positive=True)
    etc = _number(crop_et_mm, "Crop ET")
    rain = _number(effective_rainfall_mm, "Effective rainfall")
    irrigation = _number(net_irrigation_mm, "Net irrigation")
    area = None if irrigated_area_m2 is None else _number(irrigated_area_m2, "Irrigated area", positive=True)
    taw = (fc - wp) * depth * 1000.0
    initial_available = min(taw, max(0.0, (initial - wp) * depth * 1000.0))
    initial_excess = max(0.0, (initial - fc) * depth * 1000.0)
    balance_before_limits = initial_available + rain + irrigation - etc
    unmet_et = max(0.0, -balance_before_limits)
    available = min(taw, max(0.0, balance_before_limits))
    drainage = initial_excess + max(0.0, balance_before_limits - taw)
    depletion = taw - available
    final_vwc = wp + available / (depth * 1000.0)
    result = {
        "method": "daily_single_layer_root_zone_water_bucket",
        "soil_water": {
            "initial_vwc": initial, "final_vwc": final_vwc,
            "field_capacity_vwc": fc, "wilting_point_vwc": wp,
            "root_depth_m": depth, "total_available_water_mm": taw,
            "initial_available_water_mm": initial_available,
            "final_available_water_mm": available,
            "final_depletion_mm": depletion,
            "final_depletion_percent_of_TAW": 100.0 * depletion / taw,
        },
        "daily_fluxes": {
            "crop_et_mm": etc, "effective_rainfall_mm": rain,
            "net_irrigation_mm": irrigation,
            "drainage_below_root_zone_mm": drainage,
            "unmet_crop_et_mm": unmet_et,
        },
        "status": ("water_stress" if unmet_et > 0 else
                   "drainage_or_field_capacity_exceeded" if drainage > 0 else
                   "within_root_zone_storage"),
        "limitations": [
            "Single homogeneous root-zone bucket. Soil layering and spatial variability are not represented.",
            "Effective rainfall and net irrigation are assumed to enter the root zone uniformly.",
            "Drainage is estimated as water exceeding field capacity, not measured deep percolation.",
            "The model excludes capillary rise, runoff, groundwater, and changes in root depth.",
            "A daily bucket is a planning estimate and does not replace representative soil-moisture measurements.",
        ],
    }
    if area is not None:
        result["irrigated_area_m2"] = area
        result["daily_fluxes"]["effective_rainfall_volume_l"] = rain * area
        result["daily_fluxes"]["net_irrigation_volume_l"] = irrigation * area
        result["daily_fluxes"]["drainage_volume_l"] = drainage * area
        result["daily_fluxes"]["unmet_crop_et_volume_l"] = unmet_et * area
    numeric_outputs = [taw, initial_available, initial_excess, balance_before_limits, available, drainage, unmet_et, final_vwc]
    if not all(math.isfinite(value) for value in numeric_outputs):
        raise ValueError("Calculated water-balance values exceed the supported numeric range.")
    return result