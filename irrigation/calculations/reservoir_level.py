"""Convert measured water level into stored reservoir volume."""

import math


def _positive_finite(value, label, allow_zero=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or (number < 0 if allow_zero else number <= 0):
        qualifier = "non-negative" if allow_zero else "positive"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return number


def calculate_reservoir_volume_from_level(
    reservoir_shape,
    water_level_m,
    reservoir_height_m,
    diameter_m=None,
    length_m=None,
    width_m=None,
):
    """Calculate stored volume for a vertical cylinder or rectangular tank.

    Water level is measured vertically from the tank bottom. Dimensions are
    internal dimensions. The model assumes straight vertical walls and a
    horizontal bottom.
    """
    if reservoir_shape not in ("vertical_cylinder", "rectangular"):
        raise ValueError("Reservoir shape must be 'vertical_cylinder' or 'rectangular'.")
    level = _positive_finite(water_level_m, "Water level", allow_zero=True)
    height = _positive_finite(reservoir_height_m, "Reservoir height")
    if level > height:
        raise ValueError("Water level must not exceed reservoir height.")

    if reservoir_shape == "vertical_cylinder":
        if diameter_m is None or length_m is not None or width_m is not None:
            raise ValueError("A vertical cylinder requires diameter only.")
        diameter = _positive_finite(diameter_m, "Internal diameter")
        cross_section_area = math.pi * (diameter / 2.0) ** 2
    else:
        if diameter_m is not None or length_m is None or width_m is None:
            raise ValueError("A rectangular reservoir requires length and width only.")
        length = _positive_finite(length_m, "Internal length")
        width = _positive_finite(width_m, "Internal width")
        cross_section_area = length * width

    volume_m3 = cross_section_area * level
    capacity_m3 = cross_section_area * height
    capacity_l = capacity_m3 * 1000.0
    volume_l = volume_m3 * 1000.0
    remaining_m3 = capacity_m3 - volume_m3
    remaining_l = remaining_m3 * 1000.0
    fill_percent = level / height * 100.0
    if not all(math.isfinite(value) for value in (
        volume_m3, capacity_m3, capacity_l, volume_l, remaining_m3, remaining_l, fill_percent
    )):
        raise ValueError("Calculated reservoir volume must be finite.")

    return {
        "method": f"{reservoir_shape}_internal_geometry",
        "geometry": {
            "reservoir_shape": reservoir_shape,
            "reservoir_height_m": height,
            "measured_water_level_m": level,
            "cross_section_area_m2": cross_section_area,
            "capacity_m3": capacity_m3,
            "capacity_l": capacity_l,
        },
        "storage": {
            "stored_volume_m3": volume_m3,
            "stored_volume_l": volume_l,
            "fill_percent": fill_percent,
            "remaining_capacity_m3": remaining_m3,
            "remaining_capacity_l": remaining_l,
        },
        "limitations": [
            "Dimensions must be internal dimensions and water level must be measured from the internal bottom.",
            "The calculation assumes vertical walls, a horizontal bottom, and a uniform cross-section.",
            "Pipework, fittings, dead storage, sloped walls, and irregular tank shapes are not included.",
            "Use a calibrated level measurement. For irregular reservoirs, use a measured level-volume calibration table.",
        ],
    }
