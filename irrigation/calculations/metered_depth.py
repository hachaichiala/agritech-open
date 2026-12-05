"""Assess applied irrigation depth from a metered event volume."""

import math


def _finite(value, label, minimum=0.0, maximum=None, strict=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{label} must be a finite number.")
    if number < minimum or (strict and number <= minimum):
        qualifier = "greater than" if strict else f"at least {minimum}"
        raise ValueError(f"{label} must be {qualifier}.")
    if maximum is not None and number > maximum:
        raise ValueError(f"{label} must not exceed {maximum}.")
    return number


def assess_metered_irrigation_depth(
    measured_volume_m3,
    irrigated_area_m2,
    target_net_depth_mm,
    application_efficiency_percent=100.0,
    acceptable_deviation_percent=10.0,
):
    """Convert metered volume to gross and estimated net application depth.

    Gross depth is measured volume in litres divided by irrigated area.
    Estimated net depth applies the user-supplied field application efficiency.
    The target is interpreted as a net depth at the root-zone boundary.
    """
    volume = _finite(measured_volume_m3, "Measured irrigation volume", strict=True)
    area = _finite(irrigated_area_m2, "Irrigated area", strict=True)
    target = _finite(target_net_depth_mm, "Target net depth", strict=True)
    efficiency = _finite(
        application_efficiency_percent,
        "Application efficiency",
        minimum=0.0,
        maximum=100.0,
        strict=True,
    )
    tolerance = _finite(acceptable_deviation_percent, "Acceptable deviation")

    gross_depth = volume * 1000.0 / area
    net_depth = gross_depth * efficiency / 100.0
    difference = net_depth - target
    deviation_percent = difference / target * 100.0
    values = (gross_depth, net_depth, difference, deviation_percent)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Calculated irrigation depth assessment must be finite.")

    if deviation_percent < -tolerance and not math.isclose(
        deviation_percent, -tolerance, rel_tol=0.0, abs_tol=1e-9
    ):
        status = "under_applied"
    elif deviation_percent > tolerance and not math.isclose(
        deviation_percent, tolerance, rel_tol=0.0, abs_tol=1e-9
    ):
        status = "over_applied"
    else:
        status = "within_tolerance"

    return {
        "method": "metered_volume_divided_by_area_adjusted_for_application_efficiency",
        "inputs": {
            "measured_volume_m3": volume,
            "irrigated_area_m2": area,
            "target_net_depth_mm": target,
            "application_efficiency_percent": efficiency,
            "acceptable_deviation_percent": tolerance,
        },
        "application": {
            "gross_applied_depth_mm": gross_depth,
            "estimated_net_depth_mm": net_depth,
            "target_net_depth_mm": target,
            "net_depth_difference_mm": difference,
            "net_depth_deviation_percent": deviation_percent,
            "status": status,
        },
        "limitations": [
            "The target depth is interpreted as net water reaching the root-zone boundary.",
            "Estimated net depth depends directly on the supplied application-efficiency estimate.",
            "The calculation assumes uniform application over the entered area and does not measure distribution uniformity.",
            "Runoff, deep percolation, local drip wetting geometry, rainfall, and soil-water storage are not modeled.",
        ],
    }
