"""Analyze irrigation-water electrical-conductivity trends over time."""

import math
from datetime import date


def _positive_finite(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{label} must be finite and positive.")
    return number


def analyze_irrigation_water_ec_trend(
    measurements,
    change_threshold_percent=10.0,
):
    """Analyze dated EC measurements already corrected to 25 C.

    Each measurement requires an ISO date and positive ec25_ds_m. At least
    three unique dates are required. A linear trend is fitted against elapsed
    days, and first-to-last percentage change determines the status.
    """
    if not isinstance(measurements, (list, tuple)) or len(measurements) < 3:
        raise ValueError("At least three dated EC measurements are required.")
    threshold = _positive_finite(change_threshold_percent, "Change threshold")

    records = []
    seen_dates = set()
    for index, item in enumerate(measurements, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"EC measurement {index} must be a dictionary.")
        date_text = item.get("date")
        if not isinstance(date_text, str):
            raise ValueError(f"Date for EC measurement {index} must be an ISO date string.")
        try:
            parsed_date = date.fromisoformat(date_text)
        except ValueError:
            raise ValueError(f"Date for EC measurement {index} must use YYYY-MM-DD format.") from None
        if parsed_date.isoformat() != date_text:
            raise ValueError(f"Date for EC measurement {index} must use YYYY-MM-DD format.")
        if parsed_date in seen_dates:
            raise ValueError("EC measurement dates must be unique.")
        seen_dates.add(parsed_date)
        ec = _positive_finite(item.get("ec25_ds_m"), f"EC25 for measurement {index}")
        records.append({"date": parsed_date, "ec": ec})

    records.sort(key=lambda item: item["date"])
    first_date = records[0]["date"]
    elapsed_days = [(item["date"] - first_date).days for item in records]
    if elapsed_days[-1] <= 0:
        raise ValueError("EC measurements must span a positive time period.")

    mean_days = math.fsum(elapsed_days) / len(elapsed_days)
    mean_ec = math.fsum(item["ec"] / len(records) for item in records)
    centered_days = [value - mean_days for value in elapsed_days]
    centered_ec = [item["ec"] - mean_ec for item in records]
    if any(abs(value) > 1e154 for value in centered_ec):
        raise ValueError("EC trend values exceed the supported numeric range.")
    sum_xx = math.fsum(value * value for value in centered_days)
    sum_xy = math.fsum(
        x * y for x, y in zip(centered_days, centered_ec)
    )
    if sum_xx <= 0 or not math.isfinite(sum_xx) or not math.isfinite(sum_xy):
        raise ValueError("EC measurements do not support a valid time trend.")

    slope_per_day = sum_xy / sum_xx
    slope_per_30_days = slope_per_day * 30.0
    first_ec = records[0]["ec"]
    latest_ec = records[-1]["ec"]
    change_percent = (latest_ec - first_ec) / first_ec * 100.0
    values = (slope_per_day, slope_per_30_days, change_percent)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Calculated EC trend must be finite.")

    if change_percent > threshold:
        status = "increasing_ec"
    elif change_percent < -threshold:
        status = "decreasing_ec"
    else:
        status = "stable_within_threshold"

    sum_total_squares = math.fsum(value * value for value in centered_ec)
    residuals = [
        item["ec"] - (mean_ec + slope_per_day * (elapsed - mean_days))
        for item, elapsed in zip(records, elapsed_days)
    ]
    sum_error = math.fsum(value * value for value in residuals)
    r_squared = (
        1.0 - sum_error / sum_total_squares
        if sum_total_squares > 0 else None
    )
    if r_squared is not None and not math.isfinite(r_squared):
        raise ValueError("EC trend fit statistic must be finite.")

    return {
        "method": "linear_regression_of_EC25_against_elapsed_days",
        "measurements": [
            {"date": item["date"].isoformat(), "ec25_ds_m": item["ec"]}
            for item in records
        ],
        "trend": {
            "first_ec25_ds_m": first_ec,
            "latest_ec25_ds_m": latest_ec,
            "change_percent": change_percent,
            "change_threshold_percent": threshold,
            "slope_ds_m_per_day": slope_per_day,
            "slope_ds_m_per_30_days": slope_per_30_days,
            "r_squared": r_squared,
            "status": status,
        },
        "limitations": [
            "All EC readings must be corrected to the same reference temperature of 25 C.",
            "Use the same water source, sampling point, meter, and measurement procedure.",
            "A linear trend is a screening summary and does not forecast future salinity.",
            "Seasonal pumping changes, blending, rainfall recharge, and source switching may explain observed changes.",
            "EC trend does not replace laboratory ion analysis, SAR assessment, or soil salinity monitoring.",
        ],
    }
