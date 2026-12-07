"""Estimate wetted area fraction for measured, isolated point-emitter bulbs."""

import math


def _positive_finite(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{label} must be finite and positive.")
    return number


def calculate_isolated_emitter_bulb_wetted_fraction(
    measured_bulb_width_m,
    measured_bulb_length_m,
    emitter_spacing_m,
    crop_row_spacing_m,
):
    """Estimate wetted fraction for non-overlapping, approximately elliptical bulbs.

    Width is measured perpendicular to the crop row and length parallel to it.
    Both dimensions must be measured at a representative active-root depth.
    Bounding-box dimensions must not exceed emitter or row spacing. Cases with
    overlapping bulbs are rejected rather than approximated by summing areas.
    """
    width = _positive_finite(measured_bulb_width_m, "Measured bulb width")
    length = _positive_finite(measured_bulb_length_m, "Measured bulb length")
    emitter_spacing = _positive_finite(emitter_spacing_m, "Emitter spacing")
    row_spacing = _positive_finite(crop_row_spacing_m, "Crop row spacing")

    if width > row_spacing:
        raise ValueError(
            "Measured bulb width exceeds crop row spacing; adjacent rows may overlap. "
            "Measure the combined wetted area and use a suitable area method."
        )
    if length > emitter_spacing:
        raise ValueError(
            "Measured bulb length exceeds emitter spacing; adjacent emitters may overlap. "
            "Measure the combined wetted area and use a suitable area method."
        )

    ellipse_area = math.pi * width * length / 4.0
    represented_ground_area = emitter_spacing * row_spacing
    fraction = ellipse_area / represented_ground_area
    if not math.isfinite(fraction) or not 0 < fraction <= 1:
        raise ValueError("Calculated isolated-emitter wetted fraction is invalid.")

    return {
        "method": "isolated_elliptical_emitter_bulb_area_over_emitter_grid_area",
        "inputs": {
            "measured_bulb_width_m": width,
            "measured_bulb_length_m": length,
            "emitter_spacing_m": emitter_spacing,
            "crop_row_spacing_m": row_spacing,
        },
        "wetted_area": {
            "estimated_bulb_area_m2": ellipse_area,
            "ground_area_per_emitter_m2": represented_ground_area,
            "estimated_wetted_fraction": fraction,
            "estimated_wetted_percent": fraction * 100.0,
            "bulb_shape_assumption": "ellipse",
            "bulbs_overlap": False,
        },
        "limitations": [
            "The method assumes an approximately elliptical, isolated wetted bulb.",
            "Measure bulb width and length at a depth representative of active roots and after a representative irrigation event.",
            "The calculation assumes one emitter represents a ground-area cell equal to emitter spacing multiplied by crop row spacing.",
            "The method rejects bulb dimensions exceeding the emitter grid spacing and does not calculate the union area of overlapping bulbs.",
            "Soil layering, anisotropy, root distribution, capillary movement, and changes in bulb shape with irrigation duration are not modeled.",
        ],
    }
