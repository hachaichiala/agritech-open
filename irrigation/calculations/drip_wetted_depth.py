"""Estimate irrigation depth within the wetted fraction of a drip field."""

import math


def _positive_finite(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{label} must be finite and positive.")
    return number


def calculate_drip_wetted_zone_application_depth(
    net_irrigation_volume_l,
    total_field_area_m2,
    wetted_fraction,
):
    """Convert net irrigation volume into field-average and wetted-zone depth.

    The wetted fraction is a ratio from 0 to 1. The same net water volume is
    concentrated over the estimated wetted area, so wetted-zone depth equals
    field-average depth divided by wetted fraction.
    """
    volume = _positive_finite(net_irrigation_volume_l, "Net irrigation volume")
    area = _positive_finite(total_field_area_m2, "Total field area")
    if (
        not isinstance(wetted_fraction, (int, float))
        or isinstance(wetted_fraction, bool)
        or not math.isfinite(wetted_fraction)
        or not 0 < wetted_fraction <= 1
    ):
        raise ValueError("Wetted fraction must be finite and greater than 0 and at most 1.")

    wetted_area = area * float(wetted_fraction)
    field_depth = volume / area
    wetted_depth = volume / wetted_area
    values = (wetted_area, field_depth, wetted_depth)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Calculated drip application depths must be finite.")

    return {
        "method": "net_volume_divided_by_field_area_and_wetted_area",
        "inputs": {
            "net_irrigation_volume_l": volume,
            "total_field_area_m2": area,
            "wetted_fraction": float(wetted_fraction),
        },
        "application": {
            "estimated_wetted_area_m2": wetted_area,
            "field_average_net_depth_mm": field_depth,
            "estimated_wetted_zone_net_depth_mm": wetted_depth,
            "wetted_zone_depth_to_field_average_ratio": wetted_depth / field_depth,
        },
        "limitations": [
            "The wetted fraction must represent the root-zone area receiving the applied water.",
            "The calculation assumes uniform water distribution within the estimated wetted area.",
            "The result does not model three-dimensional wetting bulbs, soil layering, capillary movement, or overlap between individual emitters.",
            "Use a field-measured wetted fraction at a representative depth and irrigation duration.",
        ],
    }
