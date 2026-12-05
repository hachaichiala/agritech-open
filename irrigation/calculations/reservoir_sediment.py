"""Estimate reservoir storage loss from representative sediment-depth samples."""

import math
from statistics import median


def _finite_nonnegative(value, label, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return number


def estimate_reservoir_sediment_capacity_loss(
    total_reservoir_capacity_m3,
    reservoir_surface_area_m2,
    sediment_depth_measurements_m,
):
    """Estimate sediment volume from the mean of spatial depth samples.

    The mean sediment depth is multiplied by reservoir plan area. Samples
    should cover a representative grid of the reservoir bed.
    """
    capacity = _finite_nonnegative(
        total_reservoir_capacity_m3, "Total reservoir capacity", positive=True
    )
    area = _finite_nonnegative(
        reservoir_surface_area_m2, "Reservoir surface area", positive=True
    )
    if (
        not isinstance(sediment_depth_measurements_m, (list, tuple))
        or len(sediment_depth_measurements_m) < 3
    ):
        raise ValueError("At least three sediment-depth measurements are required.")

    depths = [
        _finite_nonnegative(value, f"Sediment depth measurement {index}")
        for index, value in enumerate(sediment_depth_measurements_m, start=1)
    ]
    mean_depth = math.fsum(value / len(depths) for value in depths)
    median_depth = median(depths)
    sediment_volume = mean_depth * area
    capacity_loss_percent = sediment_volume / capacity * 100.0
    if not all(math.isfinite(value) for value in (
        mean_depth, median_depth, sediment_volume, capacity_loss_percent
    )):
        raise ValueError("Estimated sediment storage loss must be finite.")

    exceeds_capacity = sediment_volume > capacity
    remaining_capacity = max(0.0, capacity - sediment_volume)
    return {
        "method": "mean_representative_sediment_depth_times_reservoir_plan_area",
        "measurements": {
            "sediment_depth_measurements_m": depths,
            "sample_count": len(depths),
            "mean_sediment_depth_m": mean_depth,
            "median_sediment_depth_m": median_depth,
            "minimum_sediment_depth_m": min(depths),
            "maximum_sediment_depth_m": max(depths),
        },
        "capacity_assessment": {
            "total_reservoir_capacity_m3": capacity,
            "reservoir_surface_area_m2": area,
            "estimated_sediment_volume_m3": sediment_volume,
            "estimated_capacity_loss_percent": capacity_loss_percent,
            "estimated_remaining_capacity_m3": remaining_capacity,
            "status": (
                "sediment_estimate_exceeds_total_capacity"
                if exceeds_capacity else "sediment_capacity_loss_estimated"
            ),
        },
        "limitations": [
            "Sediment-depth samples must cover a representative spatial grid of the reservoir bed.",
            "Multiplying mean depth by plan area assumes the sampled mean represents the whole reservoir.",
            "The estimate does not model sediment density, compaction, submerged volume effects, or sediment movement.",
            "If estimated sediment volume exceeds total capacity, review sampling, area, and capacity measurements.",
        ],
    }
