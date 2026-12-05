"""Aggregate catchment runoff coefficients across rainfall events."""

import math
from statistics import median


def _finite(value, label, minimum=0.0, maximum=None, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < minimum or (positive and number == 0):
        qualifier = "positive" if positive else f"at least {minimum}"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    if maximum is not None and number > maximum:
        raise ValueError(f"{label} must not exceed {maximum}.")
    return number


def analyze_catchment_runoff_events(events):
    """Calculate event and rainfall-volume-weighted runoff coefficients.

    Each event requires rainfall_mm, catchment_area_m2, and
    measured_collected_volume_l. collection_efficiency_percent is optional
    and defaults to 100. The weighted coefficient is total estimated gross
    runoff divided by total rainfall volume across all events.
    """
    if not isinstance(events, (list, tuple)) or len(events) < 2:
        raise ValueError("At least two rainfall events are required.")

    results = []
    total_rainfall_volume = 0.0
    total_gross_runoff = 0.0
    coefficients = []
    for index, event in enumerate(events, start=1):
        if not isinstance(event, dict):
            raise ValueError(f"Event {index} must be a dictionary.")
        rainfall = _finite(event.get("rainfall_mm"), f"Rainfall for event {index}", positive=True)
        area = _finite(event.get("catchment_area_m2"), f"Catchment area for event {index}", positive=True)
        collected = _finite(event.get("measured_collected_volume_l"), f"Collected volume for event {index}")
        efficiency = _finite(
            event.get("collection_efficiency_percent", 100.0),
            f"Collection efficiency for event {index}",
            maximum=100.0,
            positive=True,
        )
        rainfall_volume = rainfall * area
        gross_runoff = collected / (efficiency / 100.0)
        if not math.isfinite(rainfall_volume) or not math.isfinite(gross_runoff):
            raise ValueError(f"Calculated volumes for event {index} must be finite.")
        coefficient = gross_runoff / rainfall_volume
        if not math.isfinite(coefficient) or coefficient > 1.0 + 1e-9:
            raise ValueError(
                f"Runoff coefficient for event {index} is outside the physical 0 to 1 range."
            )
        coefficient = min(1.0, coefficient)
        total_rainfall_volume += rainfall_volume
        total_gross_runoff += gross_runoff
        if not math.isfinite(total_rainfall_volume) or not math.isfinite(total_gross_runoff):
            raise ValueError("Aggregated event volumes must be finite.")
        coefficients.append(coefficient)
        results.append({
            "event": event.get("name", index),
            "rainfall_mm": rainfall,
            "catchment_area_m2": area,
            "measured_collected_volume_l": collected,
            "collection_efficiency_percent": efficiency,
            "rainfall_volume_l": rainfall_volume,
            "estimated_gross_runoff_l": gross_runoff,
            "runoff_coefficient": coefficient,
        })

    weighted = total_gross_runoff / total_rainfall_volume
    arithmetic_mean = math.fsum(coefficients) / len(coefficients)
    values = (weighted, arithmetic_mean)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Aggregated runoff coefficients must be finite.")

    return {
        "method": "rainfall_volume_weighted_aggregation_of_event_runoff_coefficients",
        "events": results,
        "summary": {
            "event_count": len(results),
            "total_rainfall_volume_l": total_rainfall_volume,
            "total_estimated_gross_runoff_l": total_gross_runoff,
            "rainfall_volume_weighted_runoff_coefficient": weighted,
            "arithmetic_mean_event_coefficient": arithmetic_mean,
            "median_event_coefficient": median(coefficients),
            "minimum_event_coefficient": min(coefficients),
            "maximum_event_coefficient": max(coefficients),
        },
        "limitations": [
            "The weighted coefficient is specific to the supplied events and catchment data.",
            "Events must use a consistent catchment boundary and representative rainfall measurements.",
            "Collection efficiency must be independently estimated for each event when losses differ.",
            "Seasonal surface changes, antecedent wetness, rainfall intensity, and measurement uncertainty are not modeled.",
            "Do not treat a short event record as a long-term design coefficient without local validation.",
        ],
    }
