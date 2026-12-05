"""Estimate free-flow discharge over a rectangular sharp-crested weir."""

import math


def _positive_finite(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{label} must be finite and positive.")
    return number


def calculate_rectangular_spillway_flow(
    weir_width_m,
    head_over_crest_m,
    discharge_coefficient,
):
    """Estimate free discharge using Q = (2/3) Cd b sqrt(2g) H**1.5."""
    width = _positive_finite(weir_width_m, "Weir width")
    head = _positive_finite(head_over_crest_m, "Head over crest")
    coefficient = _positive_finite(discharge_coefficient, "Discharge coefficient")

    try:
        flow_m3_s = (
            (2.0 / 3.0)
            * coefficient
            * width
            * math.sqrt(2.0 * 9.80665)
            * head ** 1.5
        )
    except OverflowError:
        raise ValueError("Calculated spillway flow must be finite.") from None
    flow_m3_h = flow_m3_s * 3600.0
    flow_l_s = flow_m3_s * 1000.0
    if not all(math.isfinite(value) for value in (flow_m3_s, flow_m3_h, flow_l_s)):
        raise ValueError("Calculated spillway flow must be finite.")

    return {
        "method": "free_flow_rectangular_sharp_crested_weir",
        "equation": "Q = (2/3) * Cd * width * sqrt(2*g) * head**1.5",
        "inputs": {
            "weir_width_m": width,
            "head_over_crest_m": head,
            "discharge_coefficient": coefficient,
            "gravitational_acceleration_m_s2": 9.80665,
        },
        "discharge": {
            "flow_m3_s": flow_m3_s,
            "flow_m3_h": flow_m3_h,
            "flow_l_s": flow_l_s,
        },
        "limitations": [
            "The equation assumes free flow over a rectangular sharp-crested weir.",
            "The discharge coefficient must represent the actual crest geometry and approach conditions.",
            "Tailwater submergence, side contractions, approach velocity, debris, and sediment are not modeled.",
            "The estimate is not a substitute for site-specific hydraulic design and safe overflow routing.",
        ],
    }
