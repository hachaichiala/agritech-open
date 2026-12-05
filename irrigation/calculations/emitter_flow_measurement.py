"""Calculate emitter discharge from collected volume and elapsed time."""

import math


def _positive_finite(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{label} must be finite and positive.")
    return number


def calculate_emitter_flow_from_collected_volume(
    collected_volume_ml,
    collection_duration_minutes,
):
    """Convert collected emitter water volume and duration into L/h."""
    volume_ml = _positive_finite(collected_volume_ml, "Collected water volume")
    duration = _positive_finite(
        collection_duration_minutes, "Collection duration"
    )
    flow_lph = volume_ml * 0.06 / duration
    flow_ml_min = volume_ml / duration
    volume_l = volume_ml / 1000.0
    if not all(math.isfinite(value) for value in (flow_lph, flow_ml_min, volume_l)):
        raise ValueError("Calculated emitter flow must be finite.")

    return {
        "method": "collected_volume_divided_by_collection_duration",
        "inputs": {
            "collected_volume_ml": volume_ml,
            "collection_duration_minutes": duration,
        },
        "measurement": {
            "collected_volume_l": volume_l,
            "collection_duration_minutes": duration,
            "calculated_emitter_flow_lph": flow_lph,
            "calculated_emitter_flow_ml_min": flow_ml_min,
        },
        "limitations": [
            "Collect water from one emitter over a measured duration using a calibrated container.",
            "Keep operating pressure stable during collection and use the same duration for all sampled emitters.",
            "The result represents the emitter under the measured pressure and does not correct for pressure changes.",
            "Avoid evaporation, splashing, leakage, and incomplete collection during the measurement.",
        ],
    }
