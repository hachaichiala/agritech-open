"""Field-measured irrigation event application efficiency."""

import math


def _finite_number(value, name):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{name} must be a finite number.")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"{name} must be a finite number.") from None
    if not math.isfinite(result):
        raise ValueError(f"{name} must be a finite number.")
    return result


def assess_field_irrigation_application(
    applied_volume_m3,
    irrigated_area_m2,
    soil_layers,
):
    """Compare applied irrigation with measured root-zone water storage gain.

    Each soil layer is a mapping with:
      - depth_m: layer thickness in metres
      - moisture_before_m3_m3: volumetric water content before irrigation
      - moisture_after_m3_m3: volumetric water content after irrigation

    Applied volume is measured or estimated at the field inlet. The reported
    efficiency is an event-scale apparent storage efficiency, not conveyance
    efficiency or a direct estimate of deep percolation.
    """
    volume = _finite_number(applied_volume_m3, "Applied volume")
    area = _finite_number(irrigated_area_m2, "Irrigated area")
    if volume <= 0:
        raise ValueError("Applied volume must be greater than zero.")
    if area <= 0:
        raise ValueError("Irrigated area must be greater than zero.")
    if not isinstance(soil_layers, (list, tuple)) or not soil_layers:
        raise ValueError("Soil layers must be a non-empty list or tuple.")

    applied_depth_mm = volume / area * 1000.0
    if not math.isfinite(applied_depth_mm):
        raise ValueError("Applied irrigation depth is not finite.")

    layer_results = []
    stored_depth_mm = 0.0
    for index, layer in enumerate(soil_layers, start=1):
        if not isinstance(layer, dict):
            raise ValueError(f"Soil layer {index} must be a mapping.")
        depth = _finite_number(layer.get("depth_m"), f"Layer {index} depth")
        before = _finite_number(
            layer.get("moisture_before_m3_m3"),
            f"Layer {index} initial moisture",
        )
        after = _finite_number(
            layer.get("moisture_after_m3_m3"),
            f"Layer {index} final moisture",
        )
        if depth <= 0:
            raise ValueError(f"Layer {index} depth must be greater than zero.")
        if not 0 <= before <= 1 or not 0 <= after <= 1:
            raise ValueError(
                f"Layer {index} moisture values must be between 0 and 1 m³/m³."
            )
        if after < before:
            raise ValueError(
                f"Layer {index} final moisture cannot be lower than initial moisture."
            )

        gain_mm = (after - before) * depth * 1000.0
        if not math.isfinite(gain_mm):
            raise ValueError(f"Layer {index} stored water depth is not finite.")
        stored_depth_mm += gain_mm
        layer_results.append({
            "layer_number": index,
            "depth_m": depth,
            "moisture_before_m3_m3": before,
            "moisture_after_m3_m3": after,
            "stored_water_depth_mm": gain_mm,
        })

    if not math.isfinite(stored_depth_mm):
        raise ValueError("Total stored water depth is not finite.")

    stored_volume_m3 = stored_depth_mm * area / 1000.0
    unaccounted_depth_mm = applied_depth_mm - stored_depth_mm
    unaccounted_volume_m3 = volume - stored_volume_m3
    efficiency = stored_depth_mm / applied_depth_mm * 100.0
    if not all(math.isfinite(value) for value in (
        stored_volume_m3, unaccounted_depth_mm,
        unaccounted_volume_m3, efficiency,
    )):
        raise ValueError("Calculated irrigation balance is not finite.")

    return {
        "applied_volume_m3": volume,
        "irrigated_area_m2": area,
        "applied_water_depth_mm": applied_depth_mm,
        "root_zone_stored_water_depth_mm": stored_depth_mm,
        "root_zone_stored_water_volume_m3": stored_volume_m3,
        "apparent_application_efficiency_percentage": efficiency,
        "unaccounted_water_depth_mm": unaccounted_depth_mm,
        "unaccounted_water_volume_m3": unaccounted_volume_m3,
        "storage_exceeds_applied_water": stored_depth_mm > applied_depth_mm,
        "soil_layers": layer_results,
        "interpretation": (
            "Measured root-zone storage gain exceeds applied irrigation. "
            "Review sampling, rainfall, and volume measurements."
            if stored_depth_mm > applied_depth_mm
            else "Unaccounted water includes all water not measured as root-zone storage gain; "
                 "it is not a direct measurement of deep percolation or runoff."
        ),
    }
