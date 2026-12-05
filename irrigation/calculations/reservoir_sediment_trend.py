"""Analyze reservoir sediment accumulation and estimate threshold timing."""

import math


def _finite_nonnegative(value, label, positive=False, maximum=None):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    if maximum is not None and number > maximum:
        raise ValueError(f"{label} must not exceed {maximum}.")
    return number


def analyze_reservoir_sediment_accumulation(
    previous_sediment_volume_m3,
    current_sediment_volume_m3,
    elapsed_years,
    total_reservoir_capacity_m3,
    maintenance_threshold_capacity_loss_percent,
):
    """Estimate annual sediment accumulation and time to a capacity-loss threshold."""
    previous = _finite_nonnegative(
        previous_sediment_volume_m3, "Previous sediment volume"
    )
    current = _finite_nonnegative(
        current_sediment_volume_m3, "Current sediment volume"
    )
    years = _finite_nonnegative(elapsed_years, "Elapsed years", positive=True)
    capacity = _finite_nonnegative(
        total_reservoir_capacity_m3, "Total reservoir capacity", positive=True
    )
    threshold_percent = _finite_nonnegative(
        maintenance_threshold_capacity_loss_percent,
        "Maintenance threshold",
        positive=True,
        maximum=100.0,
    )
    if current < previous:
        raise ValueError("Current sediment volume must not be below previous volume.")

    accumulation = current - previous
    annual_rate = accumulation / years
    annual_capacity_loss_percent = annual_rate / capacity * 100.0
    current_loss_percent = current / capacity * 100.0
    threshold_volume = capacity * (threshold_percent / 100.0)
    if current >= threshold_volume:
        years_to_threshold = 0.0
        status = "maintenance_threshold_reached"
    elif annual_rate > 0:
        years_to_threshold = (threshold_volume - current) / annual_rate
        status = "sediment_accumulating"
    else:
        years_to_threshold = None
        status = "no_measured_accumulation"

    values = (
        accumulation, annual_rate, annual_capacity_loss_percent,
        current_loss_percent, threshold_volume,
    )
    if years_to_threshold is not None:
        values += (years_to_threshold,)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Reservoir sediment trend results must be finite.")

    return {
        "method": "linear_sediment_volume_change_over_elapsed_years",
        "inputs": {
            "previous_sediment_volume_m3": previous,
            "current_sediment_volume_m3": current,
            "elapsed_years": years,
            "total_reservoir_capacity_m3": capacity,
            "maintenance_threshold_capacity_loss_percent": threshold_percent,
        },
        "sediment_trend": {
            "accumulated_sediment_volume_m3": accumulation,
            "annual_sediment_accumulation_m3_year": annual_rate,
            "annual_capacity_loss_percent": annual_capacity_loss_percent,
            "current_capacity_loss_percent": current_loss_percent,
            "maintenance_threshold_sediment_volume_m3": threshold_volume,
            "projected_years_to_maintenance_threshold": years_to_threshold,
            "status": status,
        },
        "limitations": [
            "Sediment volumes must be measured using comparable methods and reservoir boundaries.",
            "The projection assumes the measured annual accumulation rate remains constant.",
            "Sediment transport varies with rainfall, catchment disturbance, erosion control, and reservoir operation.",
            "The estimate does not determine sediment density, dredging cost, or the preferred maintenance method.",
        ],
    }
