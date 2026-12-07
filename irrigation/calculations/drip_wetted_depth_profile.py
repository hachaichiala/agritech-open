"""Depth-resolved diagnostics for measured drip-irrigated root-zone moisture."""

import math


def _positive_finite(value, label, allow_zero=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or (number < 0 if allow_zero else number <= 0):
        qualifier = "non-negative" if allow_zero else "positive"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return number


def assess_depth_resolved_wetted_root_zone(
    sensor_readings,
    effective_wetted_root_zone_volume_m3,
    field_capacity_vwc,
    wilting_point_vwc,
):
    """Classify measured moisture by explicit depth bands and sensor positions.

    Each reading represents a non-overlapping control volume with an explicit
    top and bottom depth. The caller supplies its represented soil volume.
    Depth bands are grouped only when their supplied boundaries match exactly.
    No wetting-front depth, root uptake, or irrigation decision is inferred.
    """
    root_volume = _positive_finite(
        effective_wetted_root_zone_volume_m3,
        "Effective wetted root-zone volume",
    )
    fc = _positive_finite(field_capacity_vwc, "Field capacity", allow_zero=True)
    wp = _positive_finite(wilting_point_vwc, "Wilting point", allow_zero=True)
    if fc > 1 or wp > 1 or fc <= wp:
        raise ValueError(
            "Soil water contents must satisfy 0 <= wilting point < field capacity <= 1."
        )
    if not isinstance(sensor_readings, (list, tuple)) or not sensor_readings:
        raise ValueError("Depth-resolved sensor readings must be a non-empty list or tuple.")

    required = {
        "position", "depth_top_m", "depth_bottom_m",
        "measured_vwc", "represented_volume_m3",
    }
    normalized = []
    position_bands = {}
    for index, reading in enumerate(sensor_readings):
        if not isinstance(reading, dict) or not required.issubset(reading):
            raise ValueError(
                f"Sensor reading {index} must include position, depth_top_m, "
                "depth_bottom_m, measured_vwc, and represented_volume_m3."
            )
        position = reading["position"]
        if not isinstance(position, str) or not position.strip():
            raise ValueError(f"Sensor reading {index} position must be a non-empty string.")
        top = _positive_finite(
            reading["depth_top_m"], f"Sensor reading {index} depth top", allow_zero=True
        )
        bottom = _positive_finite(
            reading["depth_bottom_m"], f"Sensor reading {index} depth bottom"
        )
        if bottom <= top:
            raise ValueError(f"Sensor reading {index} bottom depth must exceed top depth.")
        vwc = _positive_finite(
            reading["measured_vwc"], f"Sensor reading {index} VWC", allow_zero=True
        )
        if vwc > 1:
            raise ValueError(f"Sensor reading {index} VWC must not exceed 1.")
        volume = _positive_finite(
            reading["represented_volume_m3"],
            f"Sensor reading {index} represented volume",
        )
        position = position.strip()
        band = (top, bottom)
        position_bands.setdefault(position, []).append(band)
        normalized.append({
            "position": position,
            "depth_top_m": top,
            "depth_bottom_m": bottom,
            "measured_vwc": vwc,
            "represented_volume_m3": volume,
        })

    reference_bands = None
    for position, bands in position_bands.items():
        ordered = sorted(bands)
        for previous, current in zip(ordered, ordered[1:]):
            if current[0] < previous[1] - 1e-12:
                raise ValueError(
                    f"Depth intervals overlap at sensor position '{position}'."
                )
        if reference_bands is None:
            reference_bands = set(ordered)
        elif set(ordered) != reference_bands:
            raise ValueError(
                "Each sensor position must use the same explicit depth bands."
            )

    total_volume = sum(item["represented_volume_m3"] for item in normalized)
    tolerance = max(1e-9, root_volume * 1e-6)
    if not math.isclose(total_volume, root_volume, rel_tol=0.0, abs_tol=tolerance):
        raise ValueError(
            "Sensor represented volumes must sum to the effective wetted root-zone "
            "volume within 1e-6 relative tolerance."
        )

    depth_bands = []
    for top, bottom in sorted(reference_bands):
        readings = [
            item for item in normalized
            if item["depth_top_m"] == top and item["depth_bottom_m"] == bottom
        ]
        band_volume = sum(item["represented_volume_m3"] for item in readings)
        mean_vwc = sum(
            item["measured_vwc"] * item["represented_volume_m3"]
            for item in readings
        ) / band_volume
        conditions = []
        for item in readings:
            measured = item["measured_vwc"]
            condition = (
                "above_field_capacity" if measured > fc
                else "at_or_below_wilting_point" if measured <= wp
                else "within_available_water"
            )
            conditions.append({
                "position": item["position"],
                "measured_vwc": measured,
                "represented_volume_m3": item["represented_volume_m3"],
                "condition": condition,
            })
        mean_condition = (
            "above_field_capacity" if mean_vwc > fc
            else "at_or_below_wilting_point" if mean_vwc <= wp
            else "within_available_water"
        )
        depth_bands.append({
            "depth_top_m": top,
            "depth_bottom_m": bottom,
            "layer_thickness_m": bottom - top,
            "represented_volume_m3": band_volume,
            "volume_weighted_mean_vwc": mean_vwc,
            "mean_condition": mean_condition,
            "minimum_sensor_vwc": min(x["measured_vwc"] for x in readings),
            "maximum_sensor_vwc": max(x["measured_vwc"] for x in readings),
            "position_readings": conditions,
            "mixed_local_conditions": len({x["condition"] for x in conditions}) > 1,
        })

    return {
        "method": "measured_depth_band_and_position_moisture_diagnostic",
        "effective_wetted_root_zone_volume_m3": root_volume,
        "represented_volume_m3": total_volume,
        "field_capacity_vwc": fc,
        "wilting_point_vwc": wp,
        "depth_bands": depth_bands,
        "assessment": {
            "status": "diagnostic_only",
            "irrigation_decision": "not_assessed",
            "wetting_front_depth_estimated": False,
            "root_uptake_weighting_applied": False,
            "spatial_or_depth_review_required": (
                len({band["mean_condition"] for band in depth_bands}) > 1
                or any(band["mixed_local_conditions"] for band in depth_bands)
                or any(band["mean_condition"] != "within_available_water"
                       for band in depth_bands)
            ),
        },
        "limitations": [
            "Depth intervals and represented control volumes must be established independently from field measurements.",
            "Sensor values must represent their assigned non-overlapping control volumes.",
            "The diagnostic classifies measured moisture; it does not estimate a wetting-front depth from sensor spacing or surface wetted width.",
            "A sensor response threshold for detecting a wetting front is not defined by this function.",
            "No crop-specific root uptake weighting, water balance, irrigation runtime, or irrigation decision is calculated.",
        ],
    }
