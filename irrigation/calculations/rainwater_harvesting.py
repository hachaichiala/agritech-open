"""Estimate rainwater harvesting yield from a rainfall event."""

import math


def _finite(value, label, minimum=0.0, maximum=None, strict=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{label} must be a finite number.")
    if number < minimum or (strict and number <= minimum):
        qualifier = "greater than" if strict else "at least"
        raise ValueError(f"{label} must be {qualifier} {minimum}.")
    if maximum is not None and number > maximum:
        raise ValueError(f"{label} must not exceed {maximum}.")
    return number


def estimate_rainwater_harvesting_yield(
    rainfall_mm,
    catchment_area_m2,
    runoff_coefficient,
    collection_efficiency_percent=100.0,
    storage_capacity_l=None,
):
    """Estimate collectable runoff from a rainfall event.

    Gross runoff is rainfall depth × catchment area × runoff coefficient.
    Since 1 mm over 1 m2 equals 1 litre, the result is directly in litres.
    Collection efficiency accounts for conveyance and first-flush losses
    after runoff is generated. Storage overflow is assessed separately.
    """
    rainfall = _finite(rainfall_mm, "Rainfall")
    area = _finite(catchment_area_m2, "Catchment area", strict=True)
    runoff = _finite(runoff_coefficient, "Runoff coefficient", maximum=1.0)
    efficiency = _finite(
        collection_efficiency_percent,
        "Collection efficiency",
        maximum=100.0,
    )
    capacity = None
    if storage_capacity_l is not None:
        capacity = _finite(storage_capacity_l, "Storage capacity")

    gross_runoff_l = rainfall * area * runoff
    collected_l = gross_runoff_l * (efficiency / 100.0)
    if not math.isfinite(gross_runoff_l) or not math.isfinite(collected_l):
        raise ValueError("Calculated rainwater harvesting volume must be finite.")

    if capacity is None:
        stored_l = collected_l
        overflow_l = None
    else:
        stored_l = min(collected_l, capacity)
        overflow_l = max(0.0, collected_l - capacity)

    return {
        "method": "rainfall_depth_times_catchment_area_times_runoff_and_collection_factors",
        "inputs": {
            "rainfall_mm": rainfall,
            "catchment_area_m2": area,
            "runoff_coefficient": runoff,
            "collection_efficiency_percent": efficiency,
            "storage_capacity_l": capacity,
        },
        "harvesting": {
            "gross_runoff_volume_l": gross_runoff_l,
            "collectable_volume_l": collected_l,
            "stored_volume_l": stored_l,
            "stored_volume_m3": stored_l / 1000.0,
            "storage_overflow_l": overflow_l,
            "storage_capacity_l": capacity,
        },
        "limitations": [
            "The runoff coefficient must reflect catchment surface type, slope, and wetness.",
            "Collection efficiency is user-supplied and represents losses after runoff generation.",
            "The estimate uses event rainfall depth and does not model rainfall intensity, infiltration dynamics, or runoff hydrographs.",
            "Water quality, first-flush diversion design, sediment control, and safe storage are not assessed.",
        ],
    }


"""Estimate captured rainwater volume from a measured catchment."""

import math


def _finite_nonnegative(value, label, maximum=None, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    if maximum is not None and number > maximum:
        raise ValueError(f"{label} must not exceed {maximum}.")
    return number


def calculate_rainwater_harvesting_inflow(
    rainfall_mm,
    catchment_area_m2,
    runoff_coefficient,
    collection_efficiency_percent=100.0,
):
    """Estimate runoff and captured inflow from a rainfall event.

    Gross runoff volume equals rainfall depth × catchment area × runoff
    coefficient. Captured volume applies a separate collection-efficiency
    factor for conveyance and first-flush losses.
    """
    rainfall = _finite_nonnegative(rainfall_mm, "Rainfall depth")
    area = _finite_nonnegative(catchment_area_m2, "Catchment area", positive=True)
    runoff = _finite_nonnegative(
        runoff_coefficient, "Runoff coefficient", maximum=1.0
    )
    efficiency = _finite_nonnegative(
        collection_efficiency_percent,
        "Collection efficiency",
        maximum=100.0,
    )

    rainfall_volume_m3 = rainfall * area / 1000.0
    gross_runoff_m3 = rainfall_volume_m3 * runoff
    captured_volume_m3 = gross_runoff_m3 * efficiency / 100.0
    values = (rainfall_volume_m3, gross_runoff_m3, captured_volume_m3)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Calculated rainwater harvesting volume must be finite.")

    return {
        "method": "rainfall_depth_times_catchment_area_adjusted_for_runoff_and_collection",
        "inputs": {
            "rainfall_mm": rainfall,
            "catchment_area_m2": area,
            "runoff_coefficient": runoff,
            "collection_efficiency_percent": efficiency,
        },
        "harvesting": {
            "rainfall_volume_on_catchment_m3": rainfall_volume_m3,
            "estimated_gross_runoff_m3": gross_runoff_m3,
            "estimated_captured_inflow_m3": captured_volume_m3,
            "estimated_captured_inflow_l": captured_volume_m3 * 1000.0,
            "uncaptured_runoff_m3": gross_runoff_m3 - captured_volume_m3,
        },
        "limitations": [
            "The runoff coefficient must represent the catchment surface and event conditions.",
            "Collection efficiency represents conveyance, first-flush, and other capture losses and is separate from the runoff coefficient.",
            "The estimate does not model rainfall intensity, infiltration dynamics, overflow timing, or sediment losses.",
            "The captured volume is an estimated inflow and must be checked against reservoir capacity and actual event measurements.",
        ],
    }
