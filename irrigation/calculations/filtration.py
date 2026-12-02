"""
Filtration-unit capacity planning for drip irrigation systems.
"""

import math


def _is_finite_number(value) -> bool:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def calculate_filter_capacity_requirement(
    design_flow_lph: float,
    rated_filter_flow_lph: float,
    safety_factor: float = 1.2,
) -> dict:
    """
    Estimate the number of identical filters required in parallel.

    The manufacturer's rated flow must apply to the selected filtration
    grade and the actual water quality. The safety factor is a design
    allowance supplied by the user, not a universal standard.
    """
    for name, value in (
        ("Design flow", design_flow_lph),
        ("Rated filter flow", rated_filter_flow_lph),
        ("Safety factor", safety_factor),
    ):
        if not _is_finite_number(value):
            raise ValueError(f"{name} must be a finite number.")

    if design_flow_lph <= 0:
        raise ValueError("Design flow must be positive.")
    if rated_filter_flow_lph <= 0:
        raise ValueError("Rated filter flow must be positive.")
    if safety_factor < 1:
        raise ValueError("Safety factor must be at least 1.")

    required_design_capacity_lph = design_flow_lph * safety_factor
    if not _is_finite_number(required_design_capacity_lph):
        raise ValueError("Required filter capacity must be finite.")

    required_filter_count = (
        required_design_capacity_lph / rated_filter_flow_lph
    )
    if not _is_finite_number(required_filter_count):
        raise ValueError("Required filter count must be finite.")
    number_of_filters = math.ceil(required_filter_count)
    total_rated_capacity_lph = number_of_filters * rated_filter_flow_lph
    flow_per_filter_lph = design_flow_lph / number_of_filters
    actual_capacity_utilization_percent = (
        design_flow_lph / total_rated_capacity_lph * 100.0
    )
    design_capacity_utilization_percent = (
        required_design_capacity_lph / total_rated_capacity_lph * 100.0
    )

    return {
        "design_flow_lph": design_flow_lph,
        "rated_filter_flow_lph": rated_filter_flow_lph,
        "safety_factor": safety_factor,
        "required_design_capacity_lph": required_design_capacity_lph,
        "recommended_number_of_filters": number_of_filters,
        "flow_per_filter_lph": flow_per_filter_lph,
        "total_rated_capacity_lph": total_rated_capacity_lph,
        "spare_rated_capacity_lph": (
            total_rated_capacity_lph - design_flow_lph
        ),
        "actual_capacity_utilization_percent": (
            actual_capacity_utilization_percent
        ),
        "design_capacity_utilization_percent": (
            design_capacity_utilization_percent
        ),
        "arrangement": "parallel",
        "limitations": [
            "Uses the manufacturer's rated flow for the selected filtration grade.",
            "Does not calculate clean or dirty filter pressure loss.",
            "Does not determine screen or disc mesh, media depth, or backwash demand.",
            "Verify the filter manufacturer's flow limits and operating conditions.",
        ],
    }
