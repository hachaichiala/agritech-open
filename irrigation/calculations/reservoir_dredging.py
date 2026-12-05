"""Estimate reservoir sediment removal volumes and user-priced costs."""

import math


def _finite_nonnegative(value, label, maximum=None, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    if maximum is not None and number > maximum:
        raise ValueError(f"{label} must not exceed {maximum}.")
    return number


def estimate_reservoir_dredging_cost(
    estimated_sediment_volume_m3,
    removal_fraction,
    bulking_factor,
    dredging_cost_per_in_situ_m3,
    disposal_cost_per_loose_m3=0.0,
    mobilization_cost=0.0,
):
    """Estimate sediment removal volume and budget using user-supplied rates.

    Dredging cost is applied to in-situ sediment volume. Disposal cost is
    applied to the estimated loose volume after bulking.
    """
    sediment = _finite_nonnegative(
        estimated_sediment_volume_m3, "Estimated sediment volume"
    )
    fraction = _finite_nonnegative(
        removal_fraction, "Removal fraction", maximum=1.0
    )
    bulking = _finite_nonnegative(
        bulking_factor, "Bulking factor", positive=True
    )
    dredging_rate = _finite_nonnegative(
        dredging_cost_per_in_situ_m3, "Dredging cost per in-situ cubic metre"
    )
    disposal_rate = _finite_nonnegative(
        disposal_cost_per_loose_m3, "Disposal cost per loose cubic metre"
    )
    mobilization = _finite_nonnegative(mobilization_cost, "Mobilization cost")

    in_situ_volume = sediment * fraction
    loose_volume = in_situ_volume * bulking
    dredging_cost = in_situ_volume * dredging_rate
    disposal_cost = loose_volume * disposal_rate
    total_cost = dredging_cost + disposal_cost + mobilization
    values = (
        in_situ_volume, loose_volume, dredging_cost,
        disposal_cost, total_cost,
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Dredging volume and cost estimates must be finite.")

    return {
        "method": "sediment_removal_fraction_with_bulking_and_user_supplied_unit_costs",
        "inputs": {
            "estimated_sediment_volume_m3": sediment,
            "removal_fraction": fraction,
            "bulking_factor": bulking,
            "dredging_cost_per_in_situ_m3": dredging_rate,
            "disposal_cost_per_loose_m3": disposal_rate,
            "mobilization_cost": mobilization,
        },
        "dredging": {
            "estimated_in_situ_volume_removed_m3": in_situ_volume,
            "estimated_loose_disposal_volume_m3": loose_volume,
            "estimated_remaining_sediment_volume_m3": sediment - in_situ_volume,
        },
        "cost_estimate": {
            "dredging_cost": dredging_cost,
            "disposal_cost": disposal_cost,
            "mobilization_cost": mobilization,
            "estimated_total_cost": total_cost,
        },
        "limitations": [
            "Unit costs and mobilization cost must use the same currency.",
            "The bulking factor must represent the sediment and removal method.",
            "Dredging cost is applied to in-situ volume, while disposal cost is applied to loose volume.",
            "The estimate excludes dewatering, access works, environmental testing, permits, transport beyond the supplied disposal rate, and taxes.",
        ],
    }
