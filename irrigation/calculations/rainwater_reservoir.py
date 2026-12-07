"""Simulate rainwater catchment inflow and daily reservoir irrigation supply."""

import math


def _finite(value, label, positive=False, maximum=None):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    if maximum is not None and number > maximum:
        raise ValueError(f"{label} must not exceed {maximum}.")
    return number


def simulate_rainwater_reservoir_supply(
    reservoir_capacity_m3,
    initial_storage_m3,
    catchments,
    daily_operations,
):
    """Combine rainfall capture from multiple catchments with reservoir operation.

    Each catchment requires area_m2, runoff_coefficient, and
    collection_efficiency_percent. Each day requires rainfall_mm,
    irrigation_demand_m3, reservoir_evaporation_depth_mm, and
    reservoir_surface_area_m2. other_losses_m3 is optional.
    """
    capacity = _finite(reservoir_capacity_m3, "Reservoir capacity", positive=True)
    storage = _finite(initial_storage_m3, "Initial storage")
    if storage > capacity:
        raise ValueError("Initial storage must not exceed reservoir capacity.")
    if not isinstance(catchments, (list, tuple)) or not catchments:
        raise ValueError("At least one rainwater catchment is required.")
    if not isinstance(daily_operations, (list, tuple)) or not daily_operations:
        raise ValueError("Daily operations must be a non-empty list or tuple.")

    validated_catchments = []
    for index, catchment in enumerate(catchments, start=1):
        if not isinstance(catchment, dict):
            raise ValueError(f"Catchment {index} must be a dictionary.")
        validated_catchments.append({
            "name": catchment.get("name", f"catchment_{index}"),
            "area_m2": _finite(
                catchment.get("area_m2"), f"Catchment {index} area", positive=True
            ),
            "runoff_coefficient": _finite(
                catchment.get("runoff_coefficient"),
                f"Catchment {index} runoff coefficient",
                maximum=1.0,
            ),
            "collection_efficiency_percent": _finite(
                catchment.get("collection_efficiency_percent"),
                f"Catchment {index} collection efficiency",
                maximum=100.0,
            ),
        })

    daily_results = []
    totals = {
        "captured_rainwater_inflow_m3": 0.0,
        "overflow_m3": 0.0,
        "evaporation_loss_m3": 0.0,
        "other_losses_m3": 0.0,
        "irrigation_demand_m3": 0.0,
        "irrigation_supplied_m3": 0.0,
        "unmet_irrigation_m3": 0.0,
    }
    storage_values = [storage]

    for day_index, operation in enumerate(daily_operations, start=1):
        if not isinstance(operation, dict):
            raise ValueError(f"Daily operation {day_index} must be a dictionary.")
        rainfall = _finite(
            operation.get("rainfall_mm"), f"Rainfall for day {day_index}"
        )
        demand = _finite(
            operation.get("irrigation_demand_m3"),
            f"Irrigation demand for day {day_index}",
        )
        evaporation_depth = _finite(
            operation.get("reservoir_evaporation_depth_mm"),
            f"Reservoir evaporation depth for day {day_index}",
        )
        surface_area = _finite(
            operation.get("reservoir_surface_area_m2"),
            f"Reservoir surface area for day {day_index}",
            positive=True,
        )
        other_loss_demand = _finite(
            operation.get("other_losses_m3", 0.0),
            f"Other losses for day {day_index}",
        )

        catchment_results = []
        captured_inflow = 0.0
        for catchment in validated_catchments:
            rainfall_volume = rainfall * catchment["area_m2"] / 1000.0
            gross_runoff = rainfall_volume * catchment["runoff_coefficient"]
            captured = (
                gross_runoff
                * catchment["collection_efficiency_percent"]
                / 100.0
            )
            if not all(math.isfinite(value) for value in (
                rainfall_volume, gross_runoff, captured
            )):
                raise ValueError(f"Rainwater inflow for day {day_index} must be finite.")
            captured_inflow += captured
            catchment_results.append({
                "name": catchment["name"],
                "rainfall_volume_m3": rainfall_volume,
                "gross_runoff_m3": gross_runoff,
                "captured_inflow_m3": captured,
            })

        if not math.isfinite(captured_inflow):
            raise ValueError(f"Total captured inflow for day {day_index} must be finite.")
        available = storage + captured_inflow
        if not math.isfinite(available):
            raise ValueError(f"Reservoir availability for day {day_index} must be finite.")
        overflow = max(0.0, available - capacity)
        storage_after_inflow = min(capacity, available)
        storage_values.append(storage_after_inflow)

        evaporation_demand = evaporation_depth * surface_area / 1000.0
        if not math.isfinite(evaporation_demand):
            raise ValueError(f"Evaporation demand for day {day_index} must be finite.")
        evaporation_loss = min(evaporation_demand, storage_after_inflow)
        after_evaporation = storage_after_inflow - evaporation_loss
        other_loss = min(other_loss_demand, after_evaporation)
        unmet_other_losses = other_loss_demand - other_loss
        after_other_losses = after_evaporation - other_loss
        irrigation_supplied = min(demand, after_other_losses)
        unmet_irrigation = demand - irrigation_supplied
        ending_storage = after_other_losses - irrigation_supplied

        values = (
            overflow, evaporation_loss, other_loss, unmet_other_losses,
            irrigation_supplied, unmet_irrigation, ending_storage,
        )
        if not all(math.isfinite(value) for value in values):
            raise ValueError(f"Reservoir balance for day {day_index} must be finite.")

        daily_results.append({
            "day": day_index,
            "rainfall_mm": rainfall,
            "catchments": catchment_results,
            "captured_rainwater_inflow_m3": captured_inflow,
            "starting_storage_m3": storage,
            "overflow_m3": overflow,
            "storage_after_inflow_m3": storage_after_inflow,
            "evaporation_demand_m3": evaporation_demand,
            "evaporation_loss_m3": evaporation_loss,
            "other_losses_m3": other_loss,
            "unmet_other_losses_m3": unmet_other_losses,
            "irrigation_demand_m3": demand,
            "irrigation_supplied_m3": irrigation_supplied,
            "unmet_irrigation_m3": unmet_irrigation,
            "ending_storage_m3": ending_storage,
        })

        totals["captured_rainwater_inflow_m3"] += captured_inflow
        totals["overflow_m3"] += overflow
        totals["evaporation_loss_m3"] += evaporation_loss
        totals["other_losses_m3"] += other_loss
        totals["irrigation_demand_m3"] += demand
        totals["irrigation_supplied_m3"] += irrigation_supplied
        totals["unmet_irrigation_m3"] += unmet_irrigation
        storage = ending_storage
        storage_values.append(storage)

    if not all(math.isfinite(value) for value in totals.values()):
        raise ValueError("Aggregated rainwater reservoir balance must be finite.")

    return {
        "method": "daily_multi_catchment_rainwater_capture_and_reservoir_supply_balance",
        "reservoir": {
            "capacity_m3": capacity,
            "initial_storage_m3": storage_values[0],
            "final_storage_m3": storage,
            "minimum_storage_m3": min(storage_values),
            "maximum_storage_m3": max(storage_values),
        },
        "catchments": validated_catchments,
        "daily_results": daily_results,
        "summary": {
            **totals,
            "days_simulated": len(daily_results),
            "days_with_unmet_irrigation": sum(
                1 for item in daily_results if item["unmet_irrigation_m3"] > 0
            ),
        },
        "limitations": [
            "Catchment runoff and collection coefficients must represent local surfaces and event conditions.",
            "Daily inflow overflow is applied before evaporation and withdrawals.",
            "Reservoir surface area is supplied per day and is not derived from water level.",
            "The model does not simulate rainfall intensity, within-day timing, infiltration, or catchment sediment loads.",
            "Unmet irrigation is a reservoir supply shortfall and does not calculate crop stress or yield loss.",
        ],
    }
