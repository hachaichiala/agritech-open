"""Calculate irrigation application rate over the wetted area."""

import math


def _positive_finite(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{label} must be finite and positive.")
    return number


def calculate_irrigation_application_rate(
    sector_flow_lph,
    wetted_area_m2,
    soil_infiltration_rate_mm_h=None,
):
    """Convert sector flow into an average application depth rate.

    Since 1 litre spread over 1 square metre equals 1 millimetre, the
    application rate in mm/h is sector flow in L/h divided by wetted area.
    The wetted area must represent the actual area receiving the flow.
    """
    flow = _positive_finite(sector_flow_lph, "Sector flow")
    area = _positive_finite(wetted_area_m2, "Wetted area")
    rate = flow / area
    if not math.isfinite(rate):
        raise ValueError("Calculated irrigation application rate must be finite.")

    comparison = None
    if soil_infiltration_rate_mm_h is not None:
        infiltration = _positive_finite(
            soil_infiltration_rate_mm_h,
            "Soil infiltration rate",
        )
        comparison = {
            "soil_infiltration_rate_mm_h": infiltration,
            "application_to_infiltration_ratio": rate / infiltration,
            "application_exceeds_infiltration_rate": rate > infiltration,
            "status": (
                "potential_surface_accumulation"
                if rate > infiltration
                else "application_rate_within_infiltration_rate"
            ),
        }
        if not math.isfinite(comparison["application_to_infiltration_ratio"]):
            raise ValueError("Application-to-infiltration ratio must be finite.")

    return {
        "method": "sector_flow_divided_by_wetted_area",
        "inputs": {
            "sector_flow_lph": flow,
            "wetted_area_m2": area,
        },
        "application": {
            "average_application_rate_mm_h": rate,
            "equivalent_application_depth_mm_per_hour": rate,
        },
        "infiltration_comparison": comparison,
        "limitations": [
            "Wetted area must represent the area receiving the sector flow, not automatically the entire plot area.",
            "The result is an average rate and does not describe local emitter wetting patterns or overlapping wetting bulbs.",
            "Comparison with a field infiltration test is a screening indicator and does not model soil layering, slope, runoff, or three-dimensional drip wetting.",
        ],
    }
