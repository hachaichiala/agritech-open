"""Simulate daily reservoir storage, evaporation, losses, and irrigation supply."""

import math


def _finite_nonnegative(value, label, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return number


def simulate_reservoir_daily_operation(
    reservoir_capacity_m3,
    initial_storage_m3,
    daily_operations,
):
    """Run a daily reservoir water balance over supplied operating days.

    Each day requires inflow_m3, irrigation_demand_m3, evaporation_depth_mm,
    and reservoir_surface_area_m2. other_losses_m3 is optional. Inflow
    overflow is calculated before daily evaporation, other losses, and
    irrigation withdrawal.
    """
    capacity = _finite_nonnegative(reservoir_capacity_m3, "Reservoir capacity", positive=True)
    storage = _finite_nonnegative(initial_storage_m3, "Initial storage")
    if storage > capacity:
        raise ValueError("Initial storage must not exceed reservoir capacity.")
    if not isinstance(daily_operations, (list, tuple)) or not daily_operations:
        raise ValueError("Daily operations must be a non-empty list or tuple.")

    daily_results = []
    totals = {
        "inflow_m3": 0.0,
        "overflow_m3": 0.0,
        "evaporation_loss_m3": 0.0,
        "other_losses_m3": 0.0,
        "irrigation_demand_m3": 0.0,
        "irrigation_supplied_m3": 0.0,
        "unmet_irrigation_m3": 0.0,
    }
    storage_values = [storage]

    for index, operation in enumerate(daily_operations, start=1):
        if not isinstance(operation, dict):
            raise ValueError(f"Daily operation {index} must be a dictionary.")
        inflow = _finite_nonnegative(operation.get("inflow_m3"), f"Inflow for day {index}")
        demand = _finite_nonnegative(
            operation.get("irrigation_demand_m3"),
            f"Irrigation demand for day {index}",
        )
        evaporation_depth = _finite_nonnegative(
            operation.get("evaporation_depth_mm"),
            f"Evaporation depth for day {index}",
        )
        surface_area = _finite_nonnegative(
            operation.get("reservoir_surface_area_m2"),
            f"Reservoir surface area for day {index}",
            positive=True,
        )
        other_loss_demand = _finite_nonnegative(
            operation.get("other_losses_m3", 0.0),
            f"Other losses for day {index}",
        )

        available_after_inflow = storage + inflow
        if not math.isfinite(available_after_inflow):
            raise ValueError(f"Available reservoir water for day {index} must be finite.")
        overflow = max(0.0, available_after_inflow - capacity)
        storage_after_inflow = min(capacity, available_after_inflow)
        storage_values.append(storage_after_inflow)

        evaporation_demand = evaporation_depth * surface_area / 1000.0
        if not math.isfinite(evaporation_demand):
            raise ValueError(f"Evaporation demand for day {index} must be finite.")
        evaporation_actual = min(evaporation_demand, storage_after_inflow)
        after_evaporation = storage_after_inflow - evaporation_actual

        other_losses_actual = min(other_loss_demand, after_evaporation)
        unmet_other_losses = other_loss_demand - other_losses_actual
        after_other_losses = after_evaporation - other_losses_actual

        irrigation_supplied = min(demand, after_other_losses)
        unmet_irrigation = demand - irrigation_supplied
        ending_storage = after_other_losses - irrigation_supplied
        values = (
            overflow, evaporation_actual, other_losses_actual,
            unmet_other_losses, irrigation_supplied, unmet_irrigation,
            ending_storage,
        )
        if not all(math.isfinite(value) for value in values):
            raise ValueError(f"Reservoir balance results for day {index} must be finite.")

        daily_results.append({
            "day": index,
            "starting_storage_m3": storage,
            "inflow_m3": inflow,
            "storage_after_inflow_before_overflow_m3": available_after_inflow,
            "overflow_m3": overflow,
            "storage_after_inflow_m3": storage_after_inflow,
            "evaporation_demand_m3": evaporation_demand,
            "evaporation_loss_m3": evaporation_actual,
            "other_losses_demand_m3": other_loss_demand,
            "other_losses_m3": other_losses_actual,
            "unmet_other_losses_m3": unmet_other_losses,
            "irrigation_demand_m3": demand,
            "irrigation_supplied_m3": irrigation_supplied,
            "unmet_irrigation_m3": unmet_irrigation,
            "ending_storage_m3": ending_storage,
        })

        totals["inflow_m3"] += inflow
        totals["overflow_m3"] += overflow
        totals["evaporation_loss_m3"] += evaporation_actual
        totals["other_losses_m3"] += other_losses_actual
        totals["irrigation_demand_m3"] += demand
        totals["irrigation_supplied_m3"] += irrigation_supplied
        totals["unmet_irrigation_m3"] += unmet_irrigation
        storage = ending_storage
        storage_values.append(storage)

    if not all(math.isfinite(value) for value in totals.values()):
        raise ValueError("Aggregated reservoir balance must be finite.")

    return {
        "method": "daily_reservoir_storage_balance_with_inflow_evaporation_and_irrigation",
        "reservoir": {
            "capacity_m3": capacity,
            "initial_storage_m3": storage_values[0],
            "final_storage_m3": storage,
            "minimum_storage_m3": min(storage_values),
            "maximum_storage_m3": max(storage_values),
        },
        "daily_results": daily_results,
        "summary": {
            **totals,
            "days_simulated": len(daily_results),
            "days_with_unmet_irrigation": sum(
                1 for item in daily_results if item["unmet_irrigation_m3"] > 0
            ),
            "total_unmet_other_losses_m3": math.fsum(
                item["unmet_other_losses_m3"] for item in daily_results
            ),
        },
        "limitations": [
            "Inflow overflow is applied before evaporation and withdrawals within each daily time step.",
            "Reservoir surface area is supplied per day and is not derived from water level or reservoir geometry.",
            "Evaporation and other losses are limited by available stored water before irrigation supply.",
            "The model uses daily totals and does not simulate hourly inflow, pumping, rainfall timing, or operational scheduling.",
            "Unmet irrigation volume is a supply shortfall and does not calculate crop stress or yield loss.",
        ],
    }
