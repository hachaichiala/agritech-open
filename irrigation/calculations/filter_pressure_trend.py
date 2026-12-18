"""Analyze filter differential-pressure history at comparable flow rates."""

import math
from datetime import date


def _positive_finite(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{label} must be finite and positive.")
    return number


def _finite_nonnegative(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"{label} must be finite and non-negative.")
    return number


def analyze_filter_pressure_drop_trend(
    measurements,
    cleaning_threshold_bar,
    maximum_flow_variation_percent=5.0,
):
    """Fit filter differential pressure over time and estimate threshold timing.

    Each measurement requires date, differential_pressure_bar, and flow_m3_h.
    At least three unique dates are required. Flow variation must stay within
    the supplied tolerance to make pressure-drop readings comparable.
    """
    if not isinstance(measurements, (list, tuple)) or len(measurements) < 3:
        raise ValueError("At least three dated filter measurements are required.")
    threshold = _positive_finite(cleaning_threshold_bar, "Cleaning threshold")
    flow_tolerance = _finite_nonnegative(
        maximum_flow_variation_percent, "Maximum flow variation"
    )

    records = []
    seen_dates = set()
    for index, item in enumerate(measurements, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Filter measurement {index} must be a dictionary.")
        date_text = item.get("date")
        if not isinstance(date_text, str):
            raise ValueError(f"Date for measurement {index} must be an ISO date string.")
        try:
            parsed_date = date.fromisoformat(date_text)
        except ValueError:
            raise ValueError(f"Date for measurement {index} must use YYYY-MM-DD format.") from None
        if parsed_date.isoformat() != date_text:
            raise ValueError(f"Date for measurement {index} must use YYYY-MM-DD format.")
        if parsed_date in seen_dates:
            raise ValueError("Filter measurement dates must be unique.")
        seen_dates.add(parsed_date)
        pressure_drop = _finite_nonnegative(
            item.get("differential_pressure_bar"),
            f"Differential pressure for measurement {index}",
        )
        flow = _positive_finite(item.get("flow_m3_h"), f"Flow for measurement {index}")
        records.append({
            "date": parsed_date,
            "pressure_drop": pressure_drop,
            "flow": flow,
        })

    records.sort(key=lambda item: item["date"])
    first_date = records[0]["date"]
    elapsed_days = [(item["date"] - first_date).days for item in records]
    mean_flow = math.fsum(item["flow"] / len(records) for item in records)
    maximum_flow_variation = max(
        abs(item["flow"] - mean_flow) / mean_flow * 100.0
        for item in records
    )
    if not math.isfinite(maximum_flow_variation) or maximum_flow_variation > flow_tolerance:
        raise ValueError("Filter flow rates vary beyond the allowed comparison range.")

    mean_days = math.fsum(value / len(records) for value in elapsed_days)
    mean_pressure = math.fsum(
        item["pressure_drop"] / len(records) for item in records
    )
    centered_days = [value - mean_days for value in elapsed_days]
    centered_pressure = [item["pressure_drop"] - mean_pressure for item in records]
    if any(abs(value) > 1e154 for value in centered_pressure):
        raise ValueError("Filter pressure trend exceeds the supported numeric range.")
    sum_xx = math.fsum(value * value for value in centered_days)
    sum_xy = math.fsum(
        x * y for x, y in zip(centered_days, centered_pressure)
    )
    if sum_xx <= 0 or not math.isfinite(sum_xx) or not math.isfinite(sum_xy):
        raise ValueError("Filter measurements do not support a valid trend.")

    slope = sum_xy / sum_xx
    latest = records[-1]
    latest_pressure = latest["pressure_drop"]
    if latest_pressure >= threshold:
        days_to_threshold = 0.0
        status = "cleaning_threshold_reached"
    elif slope > 0:
        days_to_threshold = (threshold - latest_pressure) / slope
        status = "increasing_pressure_drop"
    else:
        days_to_threshold = None
        status = "not_increasing"

    if days_to_threshold is not None and not math.isfinite(days_to_threshold):
        raise ValueError("Projected days to cleaning threshold must be finite.")

    residuals = [
        item["pressure_drop"] - (mean_pressure + slope * (elapsed - mean_days))
        for item, elapsed in zip(records, elapsed_days)
    ]
    sum_total = math.fsum(value * value for value in centered_pressure)
    sum_error = math.fsum(value * value for value in residuals)
    r_squared = 1.0 - sum_error / sum_total if sum_total > 0 else None
    if r_squared is not None and not math.isfinite(r_squared):
        raise ValueError("Filter pressure trend fit statistic must be finite.")

    return {
        "method": "linear_regression_of_filter_differential_pressure_at_comparable_flow",
        "measurements": [
            {
                "date": item["date"].isoformat(),
                "differential_pressure_bar": item["pressure_drop"],
                "flow_m3_h": item["flow"],
            }
            for item in records
        ],
        "trend": {
            "slope_bar_per_day": slope,
            "slope_bar_per_30_days": slope * 30.0,
            "r_squared": r_squared,
            "mean_flow_m3_h": mean_flow,
            "maximum_flow_variation_percent": maximum_flow_variation,
            "allowed_flow_variation_percent": flow_tolerance,
            "latest_differential_pressure_bar": latest_pressure,
            "cleaning_threshold_bar": threshold,
            "projected_days_to_cleaning_threshold": days_to_threshold,
            "status": status,
        },
        "limitations": [
            "Compare readings at stable and similar flow rates because filter differential pressure depends on flow.",
            "The linear projection assumes the observed fouling trend continues unchanged.",
            "Backwashing, source-water changes, filter media condition, and sensor drift may alter the trend.",
            "The estimate is a maintenance-planning indicator, not a substitute for manufacturer cleaning limits or inspection.",
        ],
    }
