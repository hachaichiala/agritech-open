"""Calculate irrigation runtime from a target net application depth."""

import math


def _positive_finite(value, label, maximum=None):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{label} must be finite and positive.")
    if maximum is not None and number > maximum:
        raise ValueError(f"{label} must not exceed {maximum}.")
    return number


def calculate_irrigation_runtime_from_target_depth(
    target_net_depth_mm,
    irrigated_area_m2,
    application_efficiency_percent,
    sector_flow_lph,
):
    """Convert target net depth into gross volume and sector runtime.

    One millimetre over one square metre equals one litre. Gross application
    volume is net volume divided by application efficiency as a fraction.
    Runtime assumes the sector maintains the supplied design flow.
    """
    depth = _positive_finite(target_net_depth_mm, "Target net depth")
    area = _positive_finite(irrigated_area_m2, "Irrigated area")
    efficiency = _positive_finite(
        application_efficiency_percent,
        "Application efficiency",
        maximum=100.0,
    )
    flow = _positive_finite(sector_flow_lph, "Sector flow")

    net_volume_l = depth * area
    gross_volume_l = net_volume_l / (efficiency / 100.0)
    runtime_hours = gross_volume_l / flow
    runtime_minutes = runtime_hours * 60.0
    gross_volume_m3 = gross_volume_l / 1000.0
    values = (net_volume_l, gross_volume_l, gross_volume_m3, runtime_hours, runtime_minutes)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Calculated irrigation runtime results must be finite.")

    return {
        "method": "target_net_depth_times_area_adjusted_for_application_efficiency",
        "inputs": {
            "target_net_depth_mm": depth,
            "irrigated_area_m2": area,
            "application_efficiency_percent": efficiency,
            "sector_flow_lph": flow,
        },
        "irrigation": {
            "target_net_depth_mm": depth,
            "net_refill_volume_l": net_volume_l,
            "gross_application_volume_l": gross_volume_l,
            "gross_application_volume_m3": gross_volume_m3,
            "sector_flow_lph": flow,
            "estimated_runtime_hours": runtime_hours,
            "estimated_runtime_minutes": runtime_minutes,
        },
        "limitations": [
            "The target depth is net water required at the root-zone boundary.",
            "Application efficiency must represent the installed system and must not count intentional leaching twice.",
            "Runtime assumes the sector operates continuously at the supplied flow.",
            "The calculation does not assess pump capacity, pressure uniformity, soil-water storage, rainfall, or salinity leaching.",
        ],
    }
