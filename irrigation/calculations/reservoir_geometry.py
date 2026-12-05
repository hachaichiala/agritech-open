"""Calculate reservoir water volume from bottom dimensions and side slopes."""

import math


def _finite_nonnegative(value, label, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return number


def _frustum_volume(length, width, depth, side_slope):
    if depth == 0:
        return 0.0, length, width
    top_length = length + 2.0 * side_slope * depth
    top_width = width + 2.0 * side_slope * depth
    bottom_area = length * width
    top_area = top_length * top_width
    geometric_mean_area = math.sqrt(bottom_area) * math.sqrt(top_area)
    volume = depth / 3.0 * (bottom_area + top_area + geometric_mean_area)
    values = (top_length, top_width, bottom_area, top_area, volume)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Calculated reservoir geometry must be finite.")
    return volume, top_length, top_width


def calculate_reservoir_volume_from_geometry(
    bottom_length_m,
    bottom_width_m,
    current_water_depth_m,
    side_slope_horizontal_to_vertical=0.0,
    freeboard_m=0.0,
):
    """Calculate current storage and full capacity for a rectangular or sloped basin.

    A side slope of zero represents vertical rectangular walls. A positive
    value represents horizontal side run per one unit of vertical rise.
    The basin is modeled as a rectangular frustum with the same slope on
    all four sides.
    """
    length = _finite_nonnegative(bottom_length_m, "Bottom length", positive=True)
    width = _finite_nonnegative(bottom_width_m, "Bottom width", positive=True)
    depth = _finite_nonnegative(current_water_depth_m, "Current water depth")
    slope = _finite_nonnegative(
        side_slope_horizontal_to_vertical, "Side slope"
    )
    freeboard = _finite_nonnegative(freeboard_m, "Freeboard")
    full_depth = depth + freeboard
    if not math.isfinite(full_depth):
        raise ValueError("Full reservoir depth must be finite.")

    current_volume, current_top_length, current_top_width = _frustum_volume(
        length, width, depth, slope
    )
    capacity, full_top_length, full_top_width = _frustum_volume(
        length, width, full_depth, slope
    )
    current_surface_area = current_top_length * current_top_width
    full_surface_area = full_top_length * full_top_width
    current_volume_l = current_volume * 1000.0
    capacity_l = capacity * 1000.0
    values = (current_surface_area, full_surface_area, current_volume_l, capacity_l)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Calculated reservoir surface area must be finite.")

    return {
        "method": (
            "rectangular_prism" if slope == 0
            else "rectangular_frustum_with_uniform_linear_side_slope"
        ),
        "inputs": {
            "bottom_length_m": length,
            "bottom_width_m": width,
            "current_water_depth_m": depth,
            "side_slope_horizontal_to_vertical": slope,
            "freeboard_m": freeboard,
        },
        "geometry": {
            "current_water_surface_length_m": current_top_length,
            "current_water_surface_width_m": current_top_width,
            "full_water_surface_length_m": full_top_length,
            "full_water_surface_width_m": full_top_width,
            "current_water_surface_area_m2": current_surface_area,
            "full_water_surface_area_m2": full_surface_area,
        },
        "storage": {
            "current_water_volume_m3": current_volume,
            "current_water_volume_l": current_volume_l,
            "full_reservoir_capacity_m3": capacity,
            "full_reservoir_capacity_l": capacity_l,
            "freeboard_m": freeboard,
            "full_water_depth_m": full_depth,
        },
        "limitations": [
            "The model assumes a rectangular bottom and identical straight side slopes on all four sides.",
            "Irregular earth ponds, curved banks, benches, sediment accumulation, and uneven bottoms are not represented.",
            "Measurements must use internal dimensions and the actual water depth.",
            "The calculation does not include dead storage, seepage, evaporation, or operational reserve unless separately accounted for.",
        ],
    }
