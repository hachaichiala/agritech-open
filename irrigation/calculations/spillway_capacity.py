"""Check spillway discharge capacity against a design inflow and margin."""

import math


def _finite(value, label, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return number


def assess_spillway_capacity(
    design_inflow_m3_s,
    spillway_capacity_m3_s,
    required_capacity_margin_percent=0.0,
):
    """Compare spillway capacity with design inflow and a user-set margin."""
    inflow = _finite(design_inflow_m3_s, "Design inflow", positive=True)
    capacity = _finite(spillway_capacity_m3_s, "Spillway capacity", positive=True)
    margin = _finite(
        required_capacity_margin_percent,
        "Required capacity margin",
    )

    required_capacity = inflow * (1.0 + margin / 100.0)
    actual_margin = (capacity - inflow) / inflow * 100.0
    capacity_ratio = capacity / inflow
    capacity_deficit = max(0.0, required_capacity - capacity)
    capacity_surplus = max(0.0, capacity - required_capacity)
    values = (
        required_capacity, actual_margin, capacity_ratio,
        capacity_deficit, capacity_surplus,
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Spillway capacity assessment must be finite.")

    adequate = capacity >= required_capacity or math.isclose(
        capacity, required_capacity, rel_tol=0.0, abs_tol=1e-12
    )
    return {
        "method": "spillway_capacity_compared_with_design_inflow_and_required_margin",
        "inputs": {
            "design_inflow_m3_s": inflow,
            "spillway_capacity_m3_s": capacity,
            "required_capacity_margin_percent": margin,
        },
        "assessment": {
            "required_spillway_capacity_m3_s": required_capacity,
            "actual_capacity_margin_percent": actual_margin,
            "capacity_to_inflow_ratio": capacity_ratio,
            "capacity_deficit_m3_s": capacity_deficit,
            "capacity_surplus_above_requirement_m3_s": capacity_surplus,
            "status": "capacity_adequate" if adequate else "capacity_insufficient",
        },
        "limitations": [
            "Design inflow must represent the selected design event and catchment response.",
            "Spillway capacity must be calculated for the actual geometry and design head.",
            "The assessment does not model routing, temporary storage, tailwater, debris blockage, or erosion.",
            "The required margin is user-supplied and must follow the applicable design criteria.",
        ],
    }
