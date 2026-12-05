"""Summarize field measurements from a constant-rate borehole pumping test."""

import math


def _finite_nonnegative(value, label, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return number


def assess_borehole_pumping_test(
    static_water_level_depth_m,
    pumping_water_level_depth_m,
    pumping_flow_m3_h,
    pumping_duration_hours,
    recovery_water_level_depth_m=None,
    recovery_time_hours=None,
):
    """Calculate drawdown, specific capacity, pumped volume, and recovery.

    Water-level depths are measured downward from the same fixed reference
    point. Pumping flow is assumed constant over the stated test duration.
    Recovery measurements must be taken after pumping stops.
    """
    static = _finite_nonnegative(static_water_level_depth_m, "Static water level")
    pumping = _finite_nonnegative(pumping_water_level_depth_m, "Pumping water level")
    flow = _finite_nonnegative(pumping_flow_m3_h, "Pumping flow", positive=True)
    duration = _finite_nonnegative(pumping_duration_hours, "Pumping duration", positive=True)
    drawdown = pumping - static
    if drawdown <= 0:
        raise ValueError("Pumping water-level depth must exceed static water-level depth.")

    pumped_volume = flow * duration
    specific_capacity = flow / drawdown
    if not math.isfinite(pumped_volume) or not math.isfinite(specific_capacity):
        raise ValueError("Pumping test results must be finite.")

    recovery = None
    if recovery_water_level_depth_m is not None or recovery_time_hours is not None:
        if recovery_water_level_depth_m is None or recovery_time_hours is None:
            raise ValueError("Recovery water level and recovery time must be supplied together.")
        recovery_level = _finite_nonnegative(
            recovery_water_level_depth_m, "Recovery water level"
        )
        recovery_time = _finite_nonnegative(
            recovery_time_hours, "Recovery time", positive=True
        )
        residual_drawdown = recovery_level - static
        recovered_drawdown = pumping - recovery_level
        recovery_percent = recovered_drawdown / drawdown * 100.0
        recovery_rate = recovered_drawdown / recovery_time
        if not all(math.isfinite(value) for value in (
            residual_drawdown, recovered_drawdown, recovery_percent, recovery_rate
        )):
            raise ValueError("Recovery assessment results must be finite.")
        if residual_drawdown <= 1e-9:
            recovery_status = (
                "recovered_to_or_above_static_level"
                if residual_drawdown < -1e-9
                else "recovered_to_static_level"
            )
        elif recovered_drawdown > 0:
            recovery_status = "partially_recovered"
        else:
            recovery_status = "no_recovery_observed"
        recovery = {
            "recovery_water_level_depth_m": recovery_level,
            "recovery_time_hours": recovery_time,
            "residual_drawdown_m": residual_drawdown,
            "recovered_drawdown_m": recovered_drawdown,
            "recovery_percent": recovery_percent,
            "average_recovery_rate_m_h": recovery_rate,
            "status": recovery_status,
        }

    return {
        "method": "constant_rate_borehole_pumping_test_field_summary",
        "pumping": {
            "static_water_level_depth_m": static,
            "pumping_water_level_depth_m": pumping,
            "drawdown_m": drawdown,
            "pumping_flow_m3_h": flow,
            "pumping_duration_hours": duration,
            "estimated_pumped_volume_m3": pumped_volume,
            "specific_capacity_m3_h_per_m": specific_capacity,
        },
        "recovery": recovery,
        "limitations": [
            "All water-level depths must use the same stable reference datum.",
            "Specific capacity is the observed pumping rate divided by drawdown for this test, not a guaranteed sustainable well yield.",
            "Aquifer transmissivity, storage coefficient, well losses, boundary effects, and long-term interference are not estimated.",
            "The calculation assumes constant pumping flow and does not correct for seasonal groundwater changes.",
            "Use a suitable pumping-test protocol and qualified hydrogeological interpretation for well design or licensing decisions.",
        ],
    }
