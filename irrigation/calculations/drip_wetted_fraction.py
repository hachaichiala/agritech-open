"""Estimate drip-irrigated wetted soil fraction from field-measured strip width."""

import math


def _positive_finite(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{label} must be finite and positive.")
    return number


def calculate_drip_wetted_fraction(
    measured_wetted_strip_width_m,
    crop_row_spacing_m,
):
    """Estimate wetted fraction as wetted strip width divided by row spacing.

    The ratio is capped at 1 because adjacent wetted strips overlap when
    measured width exceeds row spacing. The method represents a continuous
    wetted strip and is not intended for isolated point-source wetting bulbs.
    """
    width = _positive_finite(measured_wetted_strip_width_m, "Measured wetted strip width")
    spacing = _positive_finite(crop_row_spacing_m, "Crop row spacing")
    raw_fraction = width / spacing
    if not math.isfinite(raw_fraction):
        raise ValueError("Calculated wetted fraction must be finite.")
    fraction = min(1.0, raw_fraction)

    return {
        "method": "measured_wetted_strip_width_divided_by_crop_row_spacing",
        "inputs": {
            "measured_wetted_strip_width_m": width,
            "crop_row_spacing_m": spacing,
        },
        "wetted_area": {
            "unbounded_width_to_spacing_ratio": raw_fraction,
            "estimated_wetted_fraction": fraction,
            "estimated_wetted_percent": fraction * 100.0,
            "wetted_strips_overlap": width > spacing,
        },
        "limitations": [
            "The method assumes a continuous wetted strip along each crop row.",
            "Measure wetted width at a depth relevant to active roots and after a representative irrigation event.",
            "Surface width does not necessarily represent wetted fraction throughout the root zone.",
            "The method does not represent isolated emitter bulbs, overlapping circular wetting patterns, soil layering, or non-uniform emitter spacing.",
        ],
    }
