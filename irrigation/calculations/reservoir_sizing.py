"""Size irrigation reservoir storage for a target autonomy period."""

import math


def _finite_nonnegative(value, label, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return number


def calculate_irrigation_reservoir_capacity(
    daily_irrigation_demand_l,
    autonomy_days,
    dead_storage_l=0.0,
    daily_evaporation_loss_l=0.0,
    daily_other_losses_l=0.0,
    reserve_margin_percent=0.0,
):
    """Estimate reservoir capacity for a specified number of supply days.

    The operating volume covers daily irrigation demand and user-entered daily
    losses over the autonomy period, increased by a reserve margin. Dead
    storage is added separately because it is unavailable for normal use.
    """
    demand = _finite_nonnegative(daily_irrigation_demand_l, "Daily irrigation demand")
    days = _finite_nonnegative(autonomy_days, "Autonomy period", positive=True)
    dead = _finite_nonnegative(dead_storage_l, "Dead storage")
    evaporation = _finite_nonnegative(daily_evaporation_loss_l, "Daily evaporation loss")
    other_losses = _finite_nonnegative(daily_other_losses_l, "Daily other losses")
    margin = _finite_nonnegative(reserve_margin_percent, "Reserve margin")

    daily_total = demand + evaporation + other_losses
    base_operating_volume = daily_total * days
    reserve_volume = base_operating_volume * margin / 100.0
    operating_volume = base_operating_volume + reserve_volume
    total_capacity = operating_volume + dead
    values = (
        daily_total, base_operating_volume, reserve_volume,
        operating_volume, total_capacity,
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Calculated reservoir capacity must be finite.")

    return {
        "method": "daily_demand_and_losses_times_autonomy_plus_reserve_and_dead_storage",
        "inputs": {
            "daily_irrigation_demand_l": demand,
            "autonomy_days": days,
            "dead_storage_l": dead,
            "daily_evaporation_loss_l": evaporation,
            "daily_other_losses_l": other_losses,
            "reserve_margin_percent": margin,
        },
        "sizing": {
            "daily_total_water_requirement_l": daily_total,
            "base_operating_storage_l": base_operating_volume,
            "reserve_margin_volume_l": reserve_volume,
            "required_usable_operating_storage_l": operating_volume,
            "dead_storage_l": dead,
            "minimum_total_reservoir_capacity_l": total_capacity,
            "minimum_total_reservoir_capacity_m3": total_capacity / 1000.0,
        },
        "limitations": [
            "Daily demand and losses are assumed constant throughout the autonomy period.",
            "The reserve margin is user-selected and is not a universal design factor.",
            "Dead storage is added to capacity but is unavailable for irrigation delivery.",
            "The calculation does not model inflow during the autonomy period, hourly pumping, changing demand, overflow, or reservoir geometry.",
            "Check the result against site-specific supply reliability, evaporation, water quality, and pump suction requirements.",
        ],
    }
