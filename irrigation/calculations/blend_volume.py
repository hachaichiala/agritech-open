"""Volume planning for a two-source irrigation-water blend."""

import math


def _positive_finite(value, name):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{name} must be a finite positive number.")
    try:
        number = float(value)
    except (OverflowError, TypeError, ValueError):
        raise ValueError(f"{name} must be a finite positive number.") from None
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{name} must be a finite positive number.")
    return number


def calculate_irrigation_blend_volumes(
    low_ecw_ds_m,
    high_ecw_ds_m,
    target_ecw_ds_m,
    total_blend_volume_m3,
):
    """Calculate source volumes for a target ECw using linear mixing.

    ECw is in dS/m at 25 C. The result is a planning estimate and should be
    confirmed by laboratory analysis of the prepared blend.
    """
    low = _positive_finite(low_ecw_ds_m, "Low-source ECw")
    high = _positive_finite(high_ecw_ds_m, "High-source ECw")
    target = _positive_finite(target_ecw_ds_m, "Target ECw")
    total = _positive_finite(total_blend_volume_m3, "Total blend volume")

    if low >= high:
        raise ValueError("Low-source ECw must be lower than high-source ECw.")
    if target < low or target > high:
        raise ValueError("Target ECw must lie between the two source ECw values.")

    low_fraction = (high - target) / (high - low)
    high_fraction = 1.0 - low_fraction
    low_volume = total * low_fraction
    high_volume = total - low_volume

    return {
        "method": "linear_two_source_ecw_blend_volume_plan",
        "target_ecw_ds_m_at_25_c": target,
        "total_blend_volume_m3": total,
        "low_source_ecw_ds_m_at_25_c": low,
        "high_source_ecw_ds_m_at_25_c": high,
        "low_source_volume_fraction": low_fraction,
        "high_source_volume_fraction": high_fraction,
        "low_source_volume_m3": low_volume,
        "high_source_volume_m3": high_volume,
        "estimated_blended_ecw_ds_m_at_25_c": (
            low_fraction * low + high_fraction * high
        ),
        "limitations": [
            "Linear ECw mixing is an approximation and does not model ionic interactions or precipitation.",
            "The calculation does not assess SAR, residual sodium carbonate, chloride, boron, or crop-specific tolerance.",
            "Confirm the prepared blend with laboratory analysis before irrigation.",
        ],
    }
