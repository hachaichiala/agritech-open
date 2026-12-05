"""Track borehole specific-capacity changes across repeated field tests."""

import math
from datetime import date


def _positive_finite(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{label} must be finite and positive.")
    return number


def assess_well_specific_capacity_trend(
    pumping_tests,
    change_threshold_percent=10.0,
    maximum_flow_variation_percent=5.0,
):
    """Compare specific capacity across dated tests at comparable flow rates.

    Each test requires an ISO date, pumping flow in m3/h, and drawdown in m.
    Flow rates must remain within the supplied variation band around their
    mean because specific capacity also varies with pumping rate.
    """
    if not isinstance(pumping_tests, (list, tuple)) or len(pumping_tests) < 2:
        raise ValueError("At least two dated pumping tests are required.")
    threshold = _positive_finite(change_threshold_percent, "Change threshold")
    flow_tolerance = _positive_finite(
        maximum_flow_variation_percent, "Maximum flow variation"
    )

    tests = []
    seen_dates = set()
    for index, item in enumerate(pumping_tests, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Pumping test {index} must be a dictionary.")
        date_text = item.get("date")
        if not isinstance(date_text, str):
            raise ValueError(f"Date for pumping test {index} must be an ISO date string.")
        try:
            parsed_date = date.fromisoformat(date_text)
        except ValueError:
            raise ValueError(f"Date for pumping test {index} must use YYYY-MM-DD format.") from None
        if parsed_date in seen_dates:
            raise ValueError("Pumping test dates must be unique.")
        seen_dates.add(parsed_date)
        flow = _positive_finite(item.get("flow_m3_h"), f"Flow for pumping test {index}")
        drawdown = _positive_finite(item.get("drawdown_m"), f"Drawdown for pumping test {index}")
        capacity = flow / drawdown
        if not math.isfinite(capacity):
            raise ValueError(f"Specific capacity for pumping test {index} must be finite.")
        tests.append({
            "date": parsed_date,
            "flow_m3_h": flow,
            "drawdown_m": drawdown,
            "specific_capacity_m3_h_per_m": capacity,
        })

    tests.sort(key=lambda item: item["date"])
    mean_flow = math.fsum(item["flow_m3_h"] for item in tests) / len(tests)
    maximum_variation = max(
        abs(item["flow_m3_h"] - mean_flow) / mean_flow * 100.0
        for item in tests
    )
    if not math.isfinite(maximum_variation) or maximum_variation > flow_tolerance:
        raise ValueError(
            "Pumping flow rates vary beyond the allowed comparison range."
        )

    first = tests[0]
    latest = tests[-1]
    change_percent = (
        (latest["specific_capacity_m3_h_per_m"] - first["specific_capacity_m3_h_per_m"])
        / first["specific_capacity_m3_h_per_m"] * 100.0
    )
    if not math.isfinite(change_percent):
        raise ValueError("Specific-capacity change must be finite.")
    if change_percent < -threshold:
        status = "declining_specific_capacity"
    elif change_percent > threshold:
        status = "improving_specific_capacity"
    else:
        status = "stable_within_threshold"

    return {
        "method": "dated_specific_capacity_comparison_at_comparable_pumping_rates",
        "tests": [
            {
                "date": item["date"].isoformat(),
                "flow_m3_h": item["flow_m3_h"],
                "drawdown_m": item["drawdown_m"],
                "specific_capacity_m3_h_per_m": item["specific_capacity_m3_h_per_m"],
            }
            for item in tests
        ],
        "comparison": {
            "first_test_date": first["date"].isoformat(),
            "latest_test_date": latest["date"].isoformat(),
            "first_specific_capacity_m3_h_per_m": first["specific_capacity_m3_h_per_m"],
            "latest_specific_capacity_m3_h_per_m": latest["specific_capacity_m3_h_per_m"],
            "change_percent": change_percent,
            "change_threshold_percent": threshold,
            "mean_test_flow_m3_h": mean_flow,
            "maximum_flow_variation_percent": maximum_variation,
            "allowed_flow_variation_percent": flow_tolerance,
            "status": status,
        },
        "limitations": [
            "Compare tests from the same well using the same reference datum and comparable pumping rates.",
            "Changes in aquifer levels, seasonal conditions, pump condition, well development, and measurement methods may affect specific capacity.",
            "A decline is a screening signal, not proof of well clogging or aquifer deterioration.",
            "The calculation does not estimate sustainable yield or replace repeat pumping tests under a controlled protocol.",
        ],
    }
