"""Analyze cumulative soil infiltration measurements over time."""

import math


def _finite_nonnegative(value, label, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return number


def analyze_soil_infiltration_test(
    measurements,
    steady_state_intervals=2,
    irrigation_application_rate_mm_h=None,
):
    """Calculate interval infiltration rates and a late-test mean rate.

    Measurements must start at time zero with zero cumulative infiltration.
    steady_state_intervals selects the number of final intervals averaged as
    a late-test rate. This averaging window does not prove true steady state.
    """
    if not isinstance(measurements, (list, tuple)) or len(measurements) < 3:
        raise ValueError("At least three infiltration measurements are required.")
    if (
        not isinstance(steady_state_intervals, int)
        or isinstance(steady_state_intervals, bool)
        or steady_state_intervals < 1
        or steady_state_intervals > len(measurements) - 1
    ):
        raise ValueError("Steady-state interval count must be an integer within the available intervals.")

    times = []
    depths = []
    for index, item in enumerate(measurements, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Measurement {index} must be a dictionary.")
        times.append(_finite_nonnegative(item.get("time_hours"), f"Time for measurement {index}"))
        depths.append(_finite_nonnegative(
            item.get("cumulative_infiltration_mm"),
            f"Cumulative infiltration for measurement {index}",
        ))

    if times[0] != 0.0 or depths[0] != 0.0:
        raise ValueError("The first measurement must be at time zero with zero cumulative infiltration.")
    if any(later <= earlier for earlier, later in zip(times, times[1:])):
        raise ValueError("Measurement times must be strictly increasing.")
    if any(later < earlier for earlier, later in zip(depths, depths[1:])):
        raise ValueError("Cumulative infiltration must not decrease.")

    interval_results = []
    rates = []
    for index in range(1, len(times)):
        duration = times[index] - times[index - 1]
        depth_change = depths[index] - depths[index - 1]
        rate = depth_change / duration
        if not math.isfinite(rate):
            raise ValueError("Calculated infiltration rate must be finite.")
        rates.append(rate)
        interval_results.append({
            "start_time_hours": times[index - 1],
            "end_time_hours": times[index],
            "duration_hours": duration,
            "infiltration_increment_mm": depth_change,
            "average_infiltration_rate_mm_h": rate,
        })

    late_rates = rates[-steady_state_intervals:]
    late_rate = math.fsum(late_rates) / len(late_rates)
    if not math.isfinite(late_rate):
        raise ValueError("Late-test infiltration rate must be finite.")

    application_assessment = None
    if irrigation_application_rate_mm_h is not None:
        application_rate = _finite_nonnegative(
            irrigation_application_rate_mm_h,
            "Irrigation application rate",
            positive=True,
        )
        application_assessment = {
            "irrigation_application_rate_mm_h": application_rate,
            "late_test_infiltration_rate_mm_h": late_rate,
            "application_exceeds_late_test_infiltration_rate": application_rate > late_rate,
            "status": (
                "potential_surface_accumulation"
                if application_rate > late_rate
                else "application_rate_within_late_test_rate"
            ),
        }

    return {
        "method": "cumulative_infiltration_interval_rate_analysis",
        "measurements": [
            {"time_hours": time, "cumulative_infiltration_mm": depth}
            for time, depth in zip(times, depths)
        ],
        "intervals": interval_results,
        "summary": {
            "total_test_duration_hours": times[-1],
            "total_cumulative_infiltration_mm": depths[-1],
            "initial_interval_infiltration_rate_mm_h": rates[0],
            "late_test_average_infiltration_rate_mm_h": late_rate,
            "steady_state_intervals_averaged": steady_state_intervals,
            "minimum_interval_rate_mm_h": min(rates),
            "maximum_interval_rate_mm_h": max(rates),
        },
        "application_assessment": application_assessment,
        "limitations": [
            "The late-test average is based on the selected final intervals and does not establish true steady state by itself.",
            "Results represent the test location and soil condition. Repeat measurements across representative field zones.",
            "Ring infiltration measurements may not represent the three-dimensional wetting pattern under drip emitters.",
            "The application-rate comparison is a screening indicator and does not model slope, surface sealing, runoff, or soil layering.",
        ],
    }
