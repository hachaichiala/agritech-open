"""Estimate a catchment runoff coefficient from a measured event."""

import math


def _finite(value, label, minimum=0.0, maximum=None, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < minimum or (positive and number == 0):
        qualifier = "positive" if positive else f"at least {minimum}"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    if maximum is not None and number > maximum:
        raise ValueError(f"{label} must not exceed {maximum}.")
    return number


def estimate_catchment_runoff_coefficient(
    rainfall_mm,
    catchment_area_m2,
    measured_collected_volume_l,
    collection_efficiency_percent=100.0,
):
    """Infer event runoff coefficient from collected runoff volume.

    The collected volume is corrected for the user-supplied collection
    efficiency before estimating gross runoff. The runoff coefficient is
    gross runoff divided by rainfall volume over the catchment. The result
    must lie between zero and one for the supplied event data.
    """
    rainfall = _finite(rainfall_mm, "Rainfall", positive=True)
    area = _finite(catchment_area_m2, "Catchment area", positive=True)
    collected = _finite(measured_collected_volume_l, "Measured collected volume")
    efficiency = _finite(
        collection_efficiency_percent,
        "Collection efficiency",
        maximum=100.0,
        positive=True,
    )

    rainfall_volume_l = rainfall * area
    estimated_gross_runoff_l = collected / (efficiency / 100.0)
    if not math.isfinite(rainfall_volume_l) or not math.isfinite(estimated_gross_runoff_l):
        raise ValueError("Calculated event water volume must be finite.")
    coefficient = estimated_gross_runoff_l / rainfall_volume_l
    if not math.isfinite(coefficient):
        raise ValueError("Estimated runoff coefficient must be finite.")
    if coefficient > 1.0 and math.isclose(coefficient, 1.0, rel_tol=0.0, abs_tol=1e-9):
        coefficient = 1.0
    if coefficient > 1.0:
        raise ValueError(
            "Estimated runoff coefficient exceeds 1. Check rainfall, catchment area, measured volume, and collection efficiency."
        )

    return {
        "method": "measured_collected_runoff_corrected_for_collection_efficiency",
        "inputs": {
            "rainfall_mm": rainfall,
            "catchment_area_m2": area,
            "measured_collected_volume_l": collected,
            "collection_efficiency_percent": efficiency,
        },
        "calibration": {
            "rainfall_volume_over_catchment_l": rainfall_volume_l,
            "estimated_gross_runoff_volume_l": estimated_gross_runoff_l,
            "estimated_runoff_coefficient": coefficient,
        },
        "limitations": [
            "Rainfall must represent the catchment event and be measured with a representative gauge.",
            "Collected volume must originate from the stated catchment and event only.",
            "Collection efficiency must be independently estimated. Otherwise the result combines runoff and conveyance losses.",
            "The coefficient is event-specific and may vary with rainfall intensity, antecedent wetness, surface condition, and season.",
            "A value inferred from one event should not be treated as a universal catchment coefficient.",
        ],
    }
