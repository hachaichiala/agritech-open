"""Calculate operationally usable reservoir storage after excluded volumes."""

import math


def _finite_nonnegative(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"{label} must be finite and non-negative.")
    return number


def calculate_reservoir_usable_storage(
    total_reservoir_capacity_m3,
    sediment_volume_m3=0.0,
    dead_storage_m3=0.0,
    operational_reserve_m3=0.0,
):
    """Subtract sediment, dead storage, and operational reserve from capacity.

    Dead storage represents water below the minimum usable outlet level and
    must exclude the sediment volume already entered separately.
    """
    capacity = _finite_nonnegative(
        total_reservoir_capacity_m3, "Total reservoir capacity"
    )
    sediment = _finite_nonnegative(sediment_volume_m3, "Sediment volume")
    dead = _finite_nonnegative(dead_storage_m3, "Dead storage")
    reserve = _finite_nonnegative(
        operational_reserve_m3, "Operational reserve"
    )

    excluded_volume = sediment + dead + reserve
    if not math.isfinite(excluded_volume):
        raise ValueError("Total excluded reservoir volume must be finite.")
    if excluded_volume > capacity:
        raise ValueError("Sediment, dead storage, and reserve must not exceed total capacity.")

    usable = capacity - excluded_volume
    usable_l = usable * 1000.0
    usable_percent = usable / capacity * 100.0 if capacity > 0 else 0.0
    values = (usable, usable_l, usable_percent)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Calculated usable reservoir storage must be finite.")

    return {
        "method": "total_capacity_minus_sediment_dead_storage_and_operational_reserve",
        "inputs": {
            "total_reservoir_capacity_m3": capacity,
            "sediment_volume_m3": sediment,
            "dead_storage_m3": dead,
            "operational_reserve_m3": reserve,
        },
        "storage": {
            "total_excluded_volume_m3": excluded_volume,
            "usable_storage_m3": usable,
            "usable_storage_l": usable_l,
            "usable_storage_percent_of_total": usable_percent,
        },
        "limitations": [
            "Sediment volume must be excluded separately from dead storage to avoid double counting.",
            "Dead storage represents water below the minimum usable intake or outlet level.",
            "Operational reserve is a user-defined volume retained for operational or contingency needs.",
            "The calculation does not account for evaporation, seepage, inflow, or daily water demand.",
        ],
    }
