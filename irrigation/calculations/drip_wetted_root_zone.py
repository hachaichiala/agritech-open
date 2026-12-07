"""Diagnostic integration of drip wetted area and spatial root-zone sensors."""

import math

from .soil_water import assess_spatial_root_zone_sensor_distribution


def _positive_finite(value, label):
    if (
        not isinstance(value, (int, float))
        or isinstance(value, bool)
        or not math.isfinite(value)
        or value <= 0
    ):
        raise ValueError(f"{label} must be finite and positive.")
    return float(value)


def assess_drip_wetted_root_zone(
    total_represented_field_area_m2,
    wetted_fraction,
    effective_wetted_root_zone_volume_m3,
    sensor_readings,
    field_capacity_vwc,
    wilting_point_vwc,
):
    """Relate wetted ground area to an independently assessed sensor volume.

    The effective wetted root-zone volume must be assessed independently.
    This function does not infer volume from sensor spacing or nominal root
    depth, and does not issue an irrigation recommendation.
    """
    area = _positive_finite(
        total_represented_field_area_m2, "Total represented field area"
    )
    volume = _positive_finite(
        effective_wetted_root_zone_volume_m3,
        "Effective wetted root-zone volume",
    )
    if (
        not isinstance(wetted_fraction, (int, float))
        or isinstance(wetted_fraction, bool)
        or not math.isfinite(wetted_fraction)
        or not 0 < wetted_fraction <= 1
    ):
        raise ValueError("Wetted fraction must be finite and greater than 0 and at most 1.")

    fraction = float(wetted_fraction)
    wetted_area = area * fraction
    implied_mean_depth = volume / wetted_area
    if not all(math.isfinite(x) and x > 0 for x in (wetted_area, implied_mean_depth)):
        raise ValueError("Derived wetted area and implied mean depth must be finite and positive.")

    spatial_assessment = assess_spatial_root_zone_sensor_distribution(
        sensor_readings=sensor_readings,
        effective_root_zone_volume_m3=volume,
        field_capacity_vwc=field_capacity_vwc,
        wilting_point_vwc=wilting_point_vwc,
    )

    return {
        "method": "drip_wetted_area_and_independent_sensor_volume_diagnostic",
        "geometry": {
            "total_represented_field_area_m2": area,
            "wetted_fraction": fraction,
            "estimated_wetted_ground_area_m2": wetted_area,
            "effective_wetted_root_zone_volume_m3": volume,
            "implied_mean_wetted_root_zone_depth_m": implied_mean_depth,
            "depth_interpretation": "Implied volume-to-area depth for review, not a measured wetting-front depth.",
        },
        "spatial_sensor_assessment": spatial_assessment,
        "assessment": {
            "status": "diagnostic_only",
            "irrigation_decision": "not_assessed",
            "field_area_et_scaling_applied": False,
            "wetted_fraction_applied_to_etc_or_taw": False,
            "sensor_volume_matches_supplied_effective_volume": True,
        },
        "limitations": [
            "Wetted fraction describes ground area and does not by itself define three-dimensional root-zone volume.",
            "Effective wetted root-zone volume must be independently assessed; it is not inferred from sensor spacing.",
            "The implied mean depth is a geometry consistency indicator, not a measured wetting-front depth.",
            "The spatial sensor average represents only the supplied effective wetted root-zone volume, not the whole field.",
            "Do not scale field-area ETc, TAW, or irrigation demand by wetted fraction using this diagnostic.",
            "The diagnostic does not account for crop-specific root uptake, soil layering, drainage, salt redistribution, or overlapping bulbs.",
            "No irrigation runtime, refill volume, or irrigation decision is calculated.",
        ],
    }
