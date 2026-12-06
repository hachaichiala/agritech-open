"""Daily water balance for an irrigation storage reservoir."""

import math


def _finite_nonnegative(value, label, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return number


def simulate_irrigation_reservoir_balance(
    daily_operations,
    reservoir_capacity_l,
    initial_storage_l,
):
    """Simulate daily inflow, overflow, evaporation, delivery, and unmet demand.

    Each daily operation requires inflow_l and irrigation_demand_l. The
    optional evaporation_loss_l defaults to zero. Inflow enters first,
    overflow is spilled above reservoir capacity, evaporation is deducted
    from stored water, and the remaining water serves irrigation demand.
    """
    capacity = _finite_nonnegative(reservoir_capacity_l, "Reservoir capacity", positive=True)
    initial = _finite_nonnegative(initial_storage_l, "Initial storage")
    if initial > capacity:
        raise ValueError("Initial storage must not exceed reservoir capacity.")
    if not isinstance(daily_operations, (list, tuple)) or not daily_operations:
        raise ValueError("Daily operations must be a non-empty list or tuple.")

    storage = initial
    rows = []
    total_inflow = 0.0
    total_demand = 0.0
    total_delivered = 0.0
    total_unmet = 0.0
    total_overflow = 0.0
    total_evaporation = 0.0
    minimum_storage = initial
    maximum_storage = initial

    for index, operation in enumerate(daily_operations, start=1):
        if not isinstance(operation, dict):
            raise ValueError(f"Day {index} must be a dictionary.")
        label = operation.get("day", index)
        if not isinstance(label, (str, int)) or isinstance(label, bool):
            raise ValueError(f"Day {index} label must be a string or integer.")
        inflow = _finite_nonnegative(operation.get("inflow_l"), f"Inflow for day {label}")
        demand = _finite_nonnegative(operation.get("irrigation_demand_l"), f"Irrigation demand for day {label}")
        evaporation = _finite_nonnegative(operation.get("evaporation_loss_l", 0.0), f"Evaporation loss for day {label}")

        storage_start = storage
        water_before_spill = storage_start + inflow
        if not math.isfinite(water_before_spill):
            raise ValueError(f"Available water for day {label} must be finite.")
        overflow = max(0.0, water_before_spill - capacity)
        storage_after_spill = min(capacity, water_before_spill)
        actual_evaporation = min(evaporation, storage_after_spill)
        storage_after_evaporation = storage_after_spill - actual_evaporation
        delivered = min(demand, storage_after_evaporation)
        unmet = demand - delivered
        storage = storage_after_evaporation - delivered

        values = (overflow, actual_evaporation, delivered, unmet, storage)
        if not all(math.isfinite(value) for value in values):
            raise ValueError(f"Water balance for day {label} produced a non-finite result.")

        rows.append({
            "day": label,
            "opening_storage_l": storage_start,
            "inflow_l": inflow,
            "water_before_overflow_l": water_before_spill,
            "overflow_l": overflow,
            "evaporation_loss_requested_l": evaporation,
            "evaporation_loss_actual_l": actual_evaporation,
            "irrigation_demand_l": demand,
            "irrigation_delivered_l": delivered,
            "unmet_irrigation_demand_l": unmet,
            "closing_storage_l": storage,
            "demand_fully_met": unmet == 0.0,
        })

        total_inflow += inflow
        total_demand += demand
        total_delivered += delivered
        total_unmet += unmet
        total_overflow += overflow
        total_evaporation += actual_evaporation
        minimum_storage = min(minimum_storage, storage)
        maximum_storage = max(maximum_storage, storage_after_spill)

    totals = (
        total_inflow, total_demand, total_delivered, total_unmet,
        total_overflow, total_evaporation, storage,
    )
    if not all(math.isfinite(value) for value in totals):
        raise ValueError("Reservoir balance summary must contain finite values.")

    return {
        "method": "daily_reservoir_mass_balance_inflow_overflow_evaporation_delivery",
        "reservoir_capacity_l": capacity,
        "initial_storage_l": initial,
        "daily_balance": rows,
        "summary": {
            "days_simulated": len(rows),
            "total_inflow_l": total_inflow,
            "total_irrigation_demand_l": total_demand,
            "total_irrigation_delivered_l": total_delivered,
            "total_unmet_irrigation_demand_l": total_unmet,
            "total_overflow_l": total_overflow,
            "total_evaporation_loss_l": total_evaporation,
            "final_storage_l": storage,
            "minimum_closing_storage_l": minimum_storage,
            "maximum_storage_l": maximum_storage,
            "all_daily_demands_met": total_unmet == 0.0,
        },
        "limitations": [
            "The calculation uses daily totals and does not model hourly inflow, pumping, or irrigation timing.",
            "Overflow occurs before evaporation and irrigation delivery within each daily step.",
            "Evaporation loss is supplied by the user. Seepage, leakage, rainfall on the reservoir, and water-quality constraints are not modeled.",
            "The model treats the reservoir as a well-mixed storage volume and does not calculate pump suction limits or dead storage.",
        ],
    }
