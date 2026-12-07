"""Calculate delivered nutrient concentration from measured fertigation flows."""

import math


def _finite_nonnegative(value, label, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return number


def calculate_actual_fertigation_concentration(
    stock_nutrient_concentration_mg_l,
    measured_injector_flow_lph,
    irrigation_flow_m3_h,
    source_nutrient_concentration_mg_l=0.0,
):
    """Calculate nutrient concentration delivered from measured stock injection.

    Added concentration equals stock nutrient concentration multiplied by
    injector flow divided by irrigation-water flow in matching L/h units.
    Source nutrient concentration is added to calculate the final total.
    """
    stock_concentration = _finite_nonnegative(
        stock_nutrient_concentration_mg_l,
        "Stock nutrient concentration",
    )
    injector_flow = _finite_nonnegative(
        measured_injector_flow_lph,
        "Measured injector flow",
        positive=True,
    )
    irrigation_flow = _finite_nonnegative(
        irrigation_flow_m3_h,
        "Irrigation flow",
        positive=True,
    )
    source_concentration = _finite_nonnegative(
        source_nutrient_concentration_mg_l,
        "Source nutrient concentration",
    )

    irrigation_flow_lph = irrigation_flow * 1000.0
    added_concentration = (
        stock_concentration * injector_flow / irrigation_flow_lph
    )
    final_concentration = source_concentration + added_concentration
    values = (irrigation_flow_lph, added_concentration, final_concentration)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Calculated fertigation concentration must be finite.")

    return {
        "method": "stock_nutrient_concentration_times_injector_to_irrigation_flow_ratio",
        "inputs": {
            "stock_nutrient_concentration_mg_l": stock_concentration,
            "measured_injector_flow_lph": injector_flow,
            "irrigation_flow_m3_h": irrigation_flow,
            "source_nutrient_concentration_mg_l": source_concentration,
        },
        "delivered_concentration": {
            "irrigation_flow_lph": irrigation_flow_lph,
            "added_nutrient_concentration_mg_l": added_concentration,
            "source_nutrient_concentration_mg_l": source_concentration,
            "final_nutrient_concentration_mg_l": final_concentration,
        },
        "limitations": [
            "Stock nutrient concentration must represent the dissolved nutrient concentration in the injected solution.",
            "Injector and irrigation flows must be measured during the same stable operating period.",
            "The calculation assumes complete mixing and no nutrient precipitation, adsorption, or reaction in the irrigation line.",
            "The result does not assess crop nutrient requirements, fertilizer compatibility, or salinity effects.",
        ],
    }
