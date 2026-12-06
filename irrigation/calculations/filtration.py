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


def assess_filter_pressure_drop(
    inlet_pressure_bar: float,
    outlet_pressure_bar: float,
    cleaning_threshold_bar: float,
    maximum_differential_pressure_bar: float | None = None,
) -> dict:
    """
    Assess measured filter differential pressure against user-supplied
    manufacturer or maintenance thresholds.
    """
    values = (
        ("Inlet pressure", inlet_pressure_bar),
        ("Outlet pressure", outlet_pressure_bar),
        ("Cleaning threshold", cleaning_threshold_bar),
    )
    for name, value in values:
        if not _is_finite_number(value):
            raise ValueError(f"{name} must be a finite number.")
        if value < 0:
            raise ValueError(f"{name} must be non-negative.")

    if outlet_pressure_bar > inlet_pressure_bar:
        raise ValueError("Outlet pressure cannot exceed inlet pressure.")
    if cleaning_threshold_bar <= 0:
        raise ValueError("Cleaning threshold must be positive.")

    if maximum_differential_pressure_bar is not None:
        if not _is_finite_number(maximum_differential_pressure_bar):
            raise ValueError("Maximum differential pressure must be finite.")
        if maximum_differential_pressure_bar <= cleaning_threshold_bar:
            raise ValueError(
                "Maximum differential pressure must exceed cleaning threshold."
            )

    differential_pressure_bar = inlet_pressure_bar - outlet_pressure_bar
    if (
        maximum_differential_pressure_bar is not None
        and differential_pressure_bar >= maximum_differential_pressure_bar
    ):
        status = "maximum_limit_reached"
        action = "Stop and inspect the filtration unit before continued operation."
    elif differential_pressure_bar >= cleaning_threshold_bar:
        status = "cleaning_required"
        action = "Clean or backwash the filter according to manufacturer instructions."
    else:
        status = "within_threshold"
        action = "Continue operation and monitor differential pressure."

    return {
        "inlet_pressure_bar": inlet_pressure_bar,
        "outlet_pressure_bar": outlet_pressure_bar,
        "differential_pressure_bar": differential_pressure_bar,
        "cleaning_threshold_bar": cleaning_threshold_bar,
        "maximum_differential_pressure_bar": maximum_differential_pressure_bar,
        "status": status,
        "recommended_action": action,
        "limitations": [
            "Thresholds must come from the filter manufacturer or the approved maintenance procedure.",
            "Pressure readings must be taken simultaneously under a stable operating flow.",
            "This assessment does not identify the cause of pressure loss or replace filter inspection.",
        ],
    }


def calculate_filter_backwash_water_demand(
    backwash_flow_per_filter_lph,
    backwash_duration_minutes,
    number_of_filters,
    backwash_mode="sequential",
    cycles_per_day=1,
    available_makeup_flow_lph=None,
):
    """Estimate filter backwash water demand from manufacturer-specified data."""
    values = (
        ("Backwash flow per filter", backwash_flow_per_filter_lph),
        ("Backwash duration", backwash_duration_minutes),
        ("Cycles per day", cycles_per_day),
    )
    for name, value in values:
        if not _is_finite_number(value) or value <= 0:
            raise ValueError(f"{name} must be a finite positive number.")
    if not isinstance(number_of_filters, int) or isinstance(number_of_filters, bool) or number_of_filters <= 0:
        raise ValueError("Number of filters must be a positive integer.")
    if backwash_mode not in ("sequential", "simultaneous"):
        raise ValueError("Backwash mode must be 'sequential' or 'simultaneous'.")

    makeup_flow = None
    if available_makeup_flow_lph is not None:
        if not _is_finite_number(available_makeup_flow_lph) or available_makeup_flow_lph <= 0:
            raise ValueError("Available makeup flow must be finite and positive.")
        makeup_flow = float(available_makeup_flow_lph)

    per_filter_volume_l = float(backwash_flow_per_filter_lph) * float(backwash_duration_minutes) / 60.0
    cycle_volume_l = per_filter_volume_l * number_of_filters
    daily_volume_l = cycle_volume_l * float(cycles_per_day)
    if backwash_mode == "sequential":
        peak_flow_lph = float(backwash_flow_per_filter_lph)
        elapsed_minutes = float(backwash_duration_minutes) * number_of_filters
    else:
        peak_flow_lph = float(backwash_flow_per_filter_lph) * number_of_filters
        elapsed_minutes = float(backwash_duration_minutes)

    outputs = (per_filter_volume_l, cycle_volume_l, daily_volume_l, peak_flow_lph, elapsed_minutes)
    if not all(math.isfinite(value) for value in outputs):
        raise ValueError("Backwash demand calculation produced a non-finite result.")

    return {
        "method": "manufacturer_backwash_flow_and_duration",
        "inputs": {
            "backwash_flow_per_filter_lph": float(backwash_flow_per_filter_lph),
            "backwash_duration_minutes": float(backwash_duration_minutes),
            "number_of_filters": number_of_filters,
            "backwash_mode": backwash_mode,
            "cycles_per_day": float(cycles_per_day),
            "available_makeup_flow_lph": makeup_flow,
        },
        "per_filter": {"backwash_water_volume_l": per_filter_volume_l},
        "per_cycle": {
            "total_backwash_water_volume_l": cycle_volume_l,
            "peak_backwash_flow_lph": peak_flow_lph,
            "elapsed_backwash_time_minutes": elapsed_minutes,
        },
        "daily": {
            "backwash_water_volume_l": daily_volume_l,
            "backwash_water_volume_m3": daily_volume_l / 1000.0,
        },
        "makeup_supply": None if makeup_flow is None else {
            "available_makeup_flow_lph": makeup_flow,
            "estimated_refill_time_minutes": daily_volume_l / makeup_flow * 60.0,
            "basis": "daily backwash volume divided by available makeup flow",
        },
        "limitations": [
            "Use the filter manufacturer's backwash flow and duration at the actual operating pressure.",
            "Assumes every filter completes the stated duration on every cycle.",
            "Does not estimate backwash trigger frequency, waste-water treatment, or storage losses.",
            "The makeup refill estimate assumes a constant available flow and does not model concurrent irrigation demand.",
        ],
    }
