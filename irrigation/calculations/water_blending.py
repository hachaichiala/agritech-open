"""Two-source irrigation-water blending screening by volume fraction.

The calculation uses a linear ECw mixing approximation. It is a preliminary
screen only; verify blended water by laboratory analysis before irrigation.
"""

import math


def _finite_non_negative(value, name):
    if (
        not isinstance(value, (int, float))
        or isinstance(value, bool)
    ):
        raise ValueError(f"{name} must be a finite non-negative number.")
    try:
        number = float(value)
    except (OverflowError, TypeError, ValueError):
        raise ValueError(f"{name} must be a finite non-negative number.") from None
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"{name} must be a finite non-negative number.")
    return number


def calculate_irrigation_water_blend(
    low_ecw_ds_m,
    high_ecw_ds_m,
    low_salinity_volume_fraction,
    target_ecw_ds_m,
):
    """Estimate ECw and the minimum low-salinity share for a two-source blend.

    Volume fractions refer to the low-salinity source and range from 0 to 1.
    ECw values are in dS/m at 25 C. Linear mixing is an approximation.
    """
    low_ecw = _finite_non_negative(low_ecw_ds_m, "Low-source ECw")
    high_ecw = _finite_non_negative(high_ecw_ds_m, "High-source ECw")
    fraction = _finite_non_negative(
        low_salinity_volume_fraction, "Low-salinity volume fraction"
    )
    target = _finite_non_negative(target_ecw_ds_m, "Target ECw")

    if low_ecw >= high_ecw:
        raise ValueError("Low-source ECw must be lower than high-source ECw.")
    if fraction > 1.0:
        raise ValueError("Low-salinity volume fraction must not exceed 1.")

    blended_ecw = fraction * low_ecw + (1.0 - fraction) * high_ecw
    if target >= high_ecw:
        required_fraction = 0.0
        status = "target_met_by_high_salinity_source"
    elif target < low_ecw:
        required_fraction = None
        status = "target_below_low_salinity_source"
    else:
        required_fraction = (high_ecw - target) / (high_ecw - low_ecw)
        status = (
            "target_met_by_current_blend"
            if blended_ecw <= target
            else "increase_low_salinity_source_fraction"
        )

    return {
        "method": "linear_two_source_ecw_blending_screen",
        "low_source_ecw_ds_m_at_25_c": low_ecw,
        "high_source_ecw_ds_m_at_25_c": high_ecw,
        "low_salinity_volume_fraction": fraction,
        "high_salinity_volume_fraction": 1.0 - fraction,
        "estimated_blended_ecw_ds_m_at_25_c": blended_ecw,
        "target_ecw_ds_m_at_25_c": target,
        "minimum_low_salinity_volume_fraction": required_fraction,
        "minimum_low_salinity_percent": (
            None if required_fraction is None else required_fraction * 100.0
        ),
        "status": status,
        "limitations": [
            "Linear ECw mixing is an approximation and does not model ionic interactions or precipitation.",
            "The calculation does not assess SAR, residual sodium carbonate, chloride, boron, or crop-specific tolerance.",
            "Analyze the blended water in a laboratory before using the result for irrigation decisions.",
        ],
    }
