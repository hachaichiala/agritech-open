"""Size a rectangular sharp-crested spillway for a target free-flow discharge."""

import math


def _positive_finite(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{label} must be finite and positive.")
    return number


def calculate_required_rectangular_spillway_width(
    target_discharge_m3_s,
    design_head_over_crest_m,
    discharge_coefficient,
):
    """Calculate width from Q = (2/3) Cd b sqrt(2g) H**1.5."""
    target_flow = _positive_finite(target_discharge_m3_s, "Target spillway discharge")
    head = _positive_finite(design_head_over_crest_m, "Design head over crest")
    coefficient = _positive_finite(discharge_coefficient, "Discharge coefficient")

    try:
        denominator = (
            (2.0 / 3.0)
            * coefficient
            * math.sqrt(2.0 * 9.80665)
            * head ** 1.5
        )
    except OverflowError:
        raise ValueError("Spillway discharge factor must be finite and positive.") from None
    if not math.isfinite(denominator) or denominator <= 0:
        raise ValueError("Spillway discharge factor must be finite and positive.")
    required_width = target_flow / denominator
    target_flow_m3_h = target_flow * 3600.0
    target_flow_l_s = target_flow * 1000.0
    if not all(math.isfinite(value) for value in (required_width, target_flow_m3_h, target_flow_l_s)) or required_width <= 0:
        raise ValueError("Calculated spillway width must be finite and positive.")

    return {
        "method": "inverse_free_flow_rectangular_sharp_crested_weir_equation",
        "equation": "width = Q / ((2/3) * Cd * sqrt(2*g) * head**1.5)",
        "inputs": {
            "target_discharge_m3_s": target_flow,
            "design_head_over_crest_m": head,
            "discharge_coefficient": coefficient,
            "gravitational_acceleration_m_s2": 9.80665,
        },
        "design": {
            "required_clear_weir_width_m": required_width,
            "target_discharge_m3_h": target_flow_m3_h,
            "target_discharge_l_s": target_flow_l_s,
        },
        "limitations": [
            "The equation assumes free, unsubmerged flow over a rectangular sharp-crested weir.",
            "The discharge coefficient must match crest geometry and approach conditions.",
            "The estimate does not include blockage allowance, debris, sediment, side contractions, or tailwater submergence.",
            "Provide a suitable safety margin and verify safe overflow routing through site-specific hydraulic design.",
        ],
    }
