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
    """Calculate volume for vertical cylinders, horizontal cylinders, or boxes.

    Water level is measured vertically from the internal bottom. Dimensions
    are internal dimensions. Cylinders have circular cross-sections and the
    rectangular tank has straight vertical walls and a horizontal bottom.
    For a horizontal cylinder, reservoir_height_m must equal its diameter.
    """
    supported = ("vertical_cylinder", "horizontal_cylinder", "rectangular")
    if reservoir_shape not in supported:
        raise ValueError(f"Reservoir shape must be one of {supported}.")
    level = _positive_finite(water_level_m, "Water level", allow_zero=True)
    height = _positive_finite(reservoir_height_m, "Reservoir height")
    if level > height:
        raise ValueError("Water level must not exceed reservoir height.")

    if reservoir_shape == "vertical_cylinder":
        if diameter_m is None or length_m is not None or width_m is not None:
            raise ValueError("A vertical cylinder requires diameter only.")
        diameter = _positive_finite(diameter_m, "Internal diameter")
        capacity_area = math.pi * (diameter / 2.0) ** 2
        volume_m3 = capacity_area * level
        capacity_m3 = capacity_area * height
        fill_percent = level / height * 100.0
    elif reservoir_shape == "horizontal_cylinder":
        if diameter_m is None or length_m is None or width_m is not None:
            raise ValueError("A horizontal cylinder requires diameter and length only.")
        diameter = _positive_finite(diameter_m, "Internal diameter")
        length = _positive_finite(length_m, "Internal length")
        if not math.isclose(height, diameter, rel_tol=0.0, abs_tol=1e-9):
            raise ValueError("Horizontal cylinder height must equal its internal diameter.")
        radius = diameter / 2.0
        segment_height = level
        radicand = max(0.0, 2.0 * radius * segment_height - segment_height ** 2)
        segment_area = (
            radius ** 2 * math.acos((radius - segment_height) / radius)
            - (radius - segment_height) * math.sqrt(radicand)
        )
        capacity_area = math.pi * radius ** 2
        volume_m3 = segment_area * length
        capacity_m3 = capacity_area * length
        fill_percent = volume_m3 / capacity_m3 * 100.0
    else:
        if diameter_m is not None or length_m is None or width_m is None:
            raise ValueError("A rectangular reservoir requires length and width only.")
        length = _positive_finite(length_m, "Internal length")
        width = _positive_finite(width_m, "Internal width")
        capacity_area = length * width
        volume_m3 = capacity_area * level
        capacity_m3 = capacity_area * height
        fill_percent = level / height * 100.0

    capacity_l = capacity_m3 * 1000.0
    volume_l = volume_m3 * 1000.0
    remaining_m3 = capacity_m3 - volume_m3
    remaining_l = remaining_m3 * 1000.0
    if not all(math.isfinite(value) for value in (
        capacity_area, volume_m3, capacity_m3, capacity_l, volume_l,
        remaining_m3, remaining_l, fill_percent,
    )):
        raise ValueError("Calculated reservoir volume must be finite.")

    return {
        "method": f"{reservoir_shape}_internal_geometry",
        "geometry": {
            "reservoir_shape": reservoir_shape,
            "reservoir_height_m": height,
            "measured_water_level_m": level,
            "capacity_cross_section_area_m2": capacity_area,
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
            "The calculation assumes a horizontal cylinder or vertical walls and a horizontal bottom for other shapes.",
            "Pipework, fittings, dead storage, sloped walls, and irregular tank shapes are not included.",
            "Use a calibrated level measurement. For irregular reservoirs, use a measured level-volume calibration table.",
        ],
    }
