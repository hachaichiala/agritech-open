"""Allocate a limited daily irrigation supply across sectors."""

import math


def _finite(value, label, minimum=0.0, strict=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or (number <= minimum if strict else number < minimum):
        qualifier = "greater than" if strict else "at least"
        raise ValueError(f"{label} must be finite and {qualifier} {minimum}.")
    return number


def allocate_limited_irrigation_water(
    sectors,
    available_supply_l,
    allocation_tolerance_l=1e-9,
):
    """Allocate available water by weighted fair sharing, capped at demand.

    Each sector requires a unique name, positive requested_volume_l, and an
    optional positive priority_weight (default 1). At each iteration, the
    remaining supply is shared in proportion to weights among sectors with
    unmet demand. Sectors whose demand is met leave the pool and unused
    shares are redistributed. Weights express relative allocation priority,
    not crop sensitivity or a scientifically derived urgency score.
    """
    supply = _finite(available_supply_l, "Available water supply")
    tolerance = _finite(allocation_tolerance_l, "Allocation tolerance")
    if not isinstance(sectors, (list, tuple)) or not sectors:
        raise ValueError("Sectors must be a non-empty list or tuple.")

    normalized = []
    names = set()
    total_demand = 0.0
    for index, sector in enumerate(sectors, start=1):
        if not isinstance(sector, dict):
            raise ValueError(f"Sector {index} must be a dictionary.")
        name = sector.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"Sector {index} must have a non-empty name.")
        if name in names:
            raise ValueError(f"Duplicate sector name: {name}.")
        names.add(name)
        demand = _finite(sector.get("requested_volume_l"), f"Requested volume for '{name}'")
        weight = _finite(sector.get("priority_weight", 1.0), f"Priority weight for '{name}'", strict=True)
        total_demand += demand
        if not math.isfinite(total_demand):
            raise ValueError("Total requested water volume must be finite.")
        normalized.append({"name": name, "demand": demand, "weight": weight})

    allocations = {item["name"]: 0.0 for item in normalized}
    remaining = min(supply, total_demand)
    active = [item for item in normalized if item["demand"] > 0.0]

    while active and remaining > tolerance:
        total_weight = math.fsum(item["weight"] for item in active)
        if not math.isfinite(total_weight) or total_weight <= 0:
            raise ValueError("Total active priority weight must be finite and positive.")
        share_unit = remaining / total_weight
        if not math.isfinite(share_unit):
            raise ValueError("Calculated allocation share must be finite.")

        capped = [
            item for item in active
            if item["demand"] - allocations[item["name"]] <= share_unit * item["weight"]
        ]
        if not capped:
            for item in active:
                allocations[item["name"]] += share_unit * item["weight"]
            remaining = 0.0
            break

        capped_names = {item["name"] for item in capped}
        for item in capped:
            unmet = item["demand"] - allocations[item["name"]]
            allocations[item["name"]] += unmet
            remaining -= unmet
        active = [item for item in active if item["name"] not in capped_names]
        if remaining < 0 and abs(remaining) <= tolerance:
            remaining = 0.0

    if remaining > 0 and remaining <= tolerance:
        remaining = 0.0

    results = []
    allocated_total = 0.0
    unmet_total = 0.0
    for item in normalized:
        allocated = min(item["demand"], max(0.0, allocations[item["name"]]))
        unmet = max(0.0, item["demand"] - allocated)
        coverage = 100.0 if item["demand"] == 0 else allocated / item["demand"] * 100.0
        allocated_total += allocated
        unmet_total += unmet
        results.append({
            "name": item["name"],
            "requested_volume_l": item["demand"],
            "priority_weight": item["weight"],
            "allocated_volume_l": allocated,
            "unmet_volume_l": unmet,
            "demand_coverage_percent": coverage,
            "status": "fully_supplied" if unmet <= tolerance else "partially_supplied" if allocated > tolerance else "not_supplied",
        })

    if not all(math.isfinite(value) for value in (allocated_total, unmet_total)):
        raise ValueError("Allocation summary must contain finite values.")
    return {
        "method": "iterative_weighted_fair_allocation_capped_at_sector_demand",
        "available_supply_l": supply,
        "total_requested_volume_l": total_demand,
        "total_allocated_volume_l": allocated_total,
        "total_unmet_volume_l": unmet_total,
        "unused_supply_volume_l": max(0.0, supply - allocated_total),
        "supply_sufficient": total_demand <= supply + tolerance,
        "sectors": results,
        "limitations": [
            "Priority weights are user-defined relative preferences and do not represent crop-specific stress thresholds.",
            "The allocation is a volume plan. It does not schedule operating times or verify sector flow, pressure, or pump capacity.",
            "Water quality, leaching requirements, application efficiency, and soil-water storage must be reflected in the requested sector volumes before allocation.",
            "A partial allocation does not establish whether a crop can safely tolerate the resulting deficit.",
        ],
    }
