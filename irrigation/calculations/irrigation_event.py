"""Field assessment of a metered irrigation event."""

import math


def _finite_positive(value, label, allow_zero=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or (number < 0 if allow_zero else number <= 0):
        qualifier = "finite and non-negative" if allow_zero else "finite and positive"
        raise ValueError(f"{label} must be {qualifier}.")
    return number


def assess_metered_irrigation_event(
    target_volume_m3,
    meter_start_m3,
    meter_end_m3,
    duration_minutes,
    planned_sector_flow_m3_h=None,
    acceptable_deviation_percent=10.0,
):
    """Compare a planned irrigation volume with a water-meter reading.

    Meter readings are cumulative m3 readings. The measured event volume is
    their difference. Runtime correction assumes the measured average flow
    stays constant and is a planning estimate, not an automatic controller.
    """
    target = _finite_positive(target_volume_m3, "Target volume")
    start = _finite_positive(meter_start_m3, "Starting meter reading", allow_zero=True)
    end = _finite_positive(meter_end_m3, "Ending meter reading", allow_zero=True)
    if end < start:
        raise ValueError("Ending meter reading must not be below starting reading.")
    duration = _finite_positive(duration_minutes, "Irrigation duration")
    tolerance = _finite_positive(
        acceptable_deviation_percent, "Acceptable deviation", allow_zero=True
    )
    planned_flow = None
    if planned_sector_flow_m3_h is not None:
        planned_flow = _finite_positive(planned_sector_flow_m3_h, "Planned sector flow")

    actual = end - start
    if actual <= 0:
        raise ValueError("Measured irrigation volume must be greater than zero.")
    actual_flow = actual / (duration / 60.0)
    deviation = actual - target
    deviation_percent = deviation / target * 100.0
    corrected_runtime = target / actual_flow * 60.0
    if deviation_percent < -tolerance and not math.isclose(deviation_percent, -tolerance, rel_tol=0.0, abs_tol=1e-9):
        status = "under_applied"
    elif deviation_percent > tolerance and not math.isclose(deviation_percent, tolerance, rel_tol=0.0, abs_tol=1e-9):
        status = "over_applied"
    else:
        status = "within_tolerance"

    result_values = (actual_flow, deviation, deviation_percent, corrected_runtime)
    if not all(math.isfinite(value) for value in result_values):
        raise ValueError("Metered irrigation assessment produced a non-finite result.")

    flow_comparison = None
    if planned_flow is not None:
        flow_difference_percent = (actual_flow - planned_flow) / planned_flow * 100.0
        if not math.isfinite(flow_difference_percent):
            raise ValueError("Measured flow comparison produced a non-finite result.")
        flow_comparison = {
            "planned_sector_flow_m3_h": planned_flow,
            "measured_average_flow_m3_h": actual_flow,
            "flow_difference_percent": flow_difference_percent,
        }

    return {
        "method": "cumulative_water_meter_volume_and_elapsed_runtime",
        "meter": {
            "starting_reading_m3": start,
            "ending_reading_m3": end,
            "measured_event_volume_m3": actual,
        },
        "operation": {
            "duration_minutes": duration,
            "measured_average_flow_m3_h": actual_flow,
            "planned_target_volume_m3": target,
            "volume_difference_m3": deviation,
            "volume_deviation_percent": deviation_percent,
            "acceptable_deviation_percent": tolerance,
            "status": status,
        },
        "runtime_adjustment": {
            "estimated_total_runtime_at_measured_flow_minutes": corrected_runtime,
            "additional_runtime_minutes": max(0.0, corrected_runtime - duration),
            "runtime_reduction_minutes": max(0.0, duration - corrected_runtime),
            "basis": "measured average flow assumed constant",
        },
        "flow_comparison": flow_comparison,
        "limitations": [
            "Meter readings must use the same calibrated meter and volume unit.",
            "The event volume includes all water passing through the meter, including leakage or unintended flows downstream.",
            "A single event average does not reveal pressure variation or flow changes during irrigation.",
            "Runtime correction assumes measured average flow remains constant and does not adjust for distribution uniformity, application efficiency, rainfall, or leaching.",
            "Investigate unexpected deviations before changing scheduled runtimes.",
        ],
    }
