"""Monthly irrigation planning using the USDA-SCS effective-rainfall estimate."""
import math

def _finite(value, label, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    value = float(value)
    if not math.isfinite(value) or value < 0 or (positive and value <= 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return value

def estimate_monthly_effective_rainfall(rainfall_mm):
    """Estimate effective monthly rainfall using the USDA-SCS formula."""
    rainfall = _finite(rainfall_mm, "Rainfall")
    if rainfall <= 250.0:
        effective = rainfall * (125.0 - 0.2 * rainfall) / 125.0
    else:
        effective = 125.0 + 0.1 * rainfall
    return {"method": "USDA_SCS_monthly_effective_rainfall",
            "rainfall_mm": rainfall, "effective_rainfall_mm": effective,
            "ineffective_rainfall_mm": rainfall - effective}

def calculate_monthly_irrigation_from_rainfall(months, irrigated_area_m2, application_efficiency_percent=90.0):
    """Calculate monthly irrigation after subtracting estimated effective rain.

    Each month has a unique name, rainfall_mm, and crop_et_mm. Depths are mm.
    """
    area = _finite(irrigated_area_m2, "Irrigated area", positive=True)
    efficiency = _finite(application_efficiency_percent, "Application efficiency", positive=True)
    if efficiency > 100.0:
        raise ValueError("Application efficiency must not exceed 100 percent.")
    if not isinstance(months, (list, tuple)) or not months:
        raise ValueError("Months must be a non-empty list or tuple.")
    seen, results = set(), []
    totals = {key: 0.0 for key in ("rainfall_mm", "effective_rainfall_mm", "crop_et_mm", "net_irrigation_mm", "gross_irrigation_mm", "net_irrigation_l", "gross_irrigation_l")}
    for index, month in enumerate(months, start=1):
        if not isinstance(month, dict):
            raise ValueError(f"Month {index} must be a dictionary.")
        name = month.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"Month {index} must have a non-empty name.")
        if name in seen:
            raise ValueError(f"Duplicate month name: {name}.")
        seen.add(name)
        rain = estimate_monthly_effective_rainfall(month.get("rainfall_mm"))
        etc = _finite(month.get("crop_et_mm"), f"Crop ET for {name}")
        net = max(etc - rain["effective_rainfall_mm"], 0.0)
        gross = net / (efficiency / 100.0)
        row = {"name": name, **rain, "crop_et_mm": etc,
               "net_irrigation_mm": net, "gross_irrigation_mm": gross,
               "net_irrigation_l": net * area, "gross_irrigation_l": gross * area,
               "gross_irrigation_m3": gross * area / 1000.0}
        results.append(row)
        for key in totals:
            if key in row:
                totals[key] += row[key]
    return {"method": "monthly_crop_ETc_minus_USDA_SCS_effective_rainfall",
            "application_efficiency_percent": efficiency, "irrigated_area_m2": area,
            "months": results, "summary": {**totals,
            "net_irrigation_m3": totals["net_irrigation_l"] / 1000.0,
            "gross_irrigation_m3": totals["gross_irrigation_l"] / 1000.0},
            "limitations": [
                "USDA-SCS effective rainfall is an empirical monthly estimate, not a storm-scale infiltration model.",
                "Use measured monthly rainfall totals and crop ETc for the same period.",
                "The method does not model runoff, soil-water storage, root depth, groundwater, or rainfall timing.",
                "The estimate is not a substitute for drip-wetted-area or daily soil-moisture scheduling.",
                "Application efficiency is user-supplied and applied to the net monthly irrigation depth."]}