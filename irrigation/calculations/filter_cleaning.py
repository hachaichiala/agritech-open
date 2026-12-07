"""Assess filter cleaning effectiveness from differential-pressure readings."""

import math


def _finite_nonnegative(value, label, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return number


def assess_filter_cleaning_effectiveness(
    pre_cleaning_pressure_drop_bar,
    post_cleaning_pressure_drop_bar,
    acceptable_post_cleaning_pressure_drop_bar,
):
    """Compare filter differential pressure before and after cleaning.

    Readings must be taken at comparable stable flow rates. Cleaning is
    considered effective when the post-cleaning differential pressure is
    at or below the user-supplied acceptable clean-filter threshold.
    """
    before = _finite_nonnegative(
        pre_cleaning_pressure_drop_bar,
        "Pre-cleaning differential pressure",
        positive=True,
    )
    after = _finite_nonnegative(
        post_cleaning_pressure_drop_bar,
        "Post-cleaning differential pressure",
    )
    threshold = _finite_nonnegative(
        acceptable_post_cleaning_pressure_drop_bar,
        "Acceptable post-cleaning differential pressure",
    )

    reduction = before - after
    reduction_percent = reduction / before * 100.0
    residual_percent = after / before * 100.0
    values = (reduction, reduction_percent, residual_percent)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Filter cleaning assessment must be finite.")

    if after <= threshold:
        status = "cleaning_effective"
    elif after > before:
        status = "pressure_drop_increased_after_cleaning"
    else:
        status = "cleaning_incomplete"

    return {
        "method": "pre_and_post_cleaning_filter_differential_pressure_comparison",
        "measurements": {
            "pre_cleaning_pressure_drop_bar": before,
            "post_cleaning_pressure_drop_bar": after,
            "acceptable_post_cleaning_pressure_drop_bar": threshold,
        },
        "assessment": {
            "pressure_drop_reduction_bar": reduction,
            "pressure_drop_reduction_percent": reduction_percent,
            "residual_pressure_drop_percent_of_pre_cleaning": residual_percent,
            "cleaning_status": status,
        },
        "limitations": [
            "Pre- and post-cleaning readings must be measured at comparable stable flow rates.",
            "The acceptable clean-filter pressure drop must come from manufacturer data or a validated maintenance baseline.",
            "A pressure-drop change does not identify the type or location of retained material.",
            "The assessment does not replace inspection of filter elements, seals, valves, or backwash equipment.",
        ],
    }
