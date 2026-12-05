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
