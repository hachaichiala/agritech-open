"""Fertigation nutrient dosing and stock-solution injection calculations."""
import math

def _finite(value, label, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    value = float(value)
    if not math.isfinite(value) or value < 0 or (positive and value <= 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return value

def calculate_fertigation_injection_rate(
    target_nutrient_mg_l, irrigation_flow_m3_h, fertilizer_nutrient_fraction,
    stock_solution_concentration_kg_l, irrigation_duration_hours,
):
    """Size fertilizer and stock-solution injection for a target added nutrient level.

    Nutrient fraction is kg nutrient per kg fertilizer (0..1). Stock
    concentration is kg fertilizer per litre of stock solution.
    """
    target = _finite(target_nutrient_mg_l, "Target nutrient concentration")
    flow = _finite(irrigation_flow_m3_h, "Irrigation flow", positive=True)
    fraction = _finite(fertilizer_nutrient_fraction, "Fertilizer nutrient fraction", positive=True)
    if fraction > 1:
        raise ValueError("Fertilizer nutrient fraction must not exceed 1.")
    stock = _finite(stock_solution_concentration_kg_l, "Stock solution concentration", positive=True)
    duration = _finite(irrigation_duration_hours, "Irrigation duration", positive=True)
    nutrient_kg_h = target * flow / 1000.0
    fertilizer_kg_h = nutrient_kg_h / fraction
    stock_l_h = fertilizer_kg_h / stock
    totals = {
        "nutrient_mass_kg": nutrient_kg_h * duration,
        "fertilizer_mass_kg": fertilizer_kg_h * duration,
        "stock_solution_volume_l": stock_l_h * duration,
    }
    rates = {
        "nutrient_mass_kg_h": nutrient_kg_h,
        "fertilizer_mass_kg_h": fertilizer_kg_h,
        "stock_solution_injection_l_h": stock_l_h,
    }
    if not all(math.isfinite(value) for value in [*rates.values(), *totals.values()]):
        raise ValueError("Calculated fertigation quantities exceed the supported numeric range.")
    return {
        "method": "target_added_nutrient_concentration_and_fertilizer_analysis",
        "inputs": {"target_nutrient_mg_l": target, "irrigation_flow_m3_h": flow,
                   "fertilizer_nutrient_fraction": fraction,
                   "stock_solution_concentration_kg_l": stock,
                   "irrigation_duration_hours": duration},
        "rates": rates, "totals": totals,
        "limitations": [
            "The target is the added nutrient concentration, not a laboratory measurement of total nutrient already present in source water.",
            "Fertilizer nutrient fraction must match the nutrient being dosed and the product label.",
            "The calculation assumes constant irrigation flow and injection rate throughout the event.",
            "Check fertilizer solubility, stock-tank compatibility, water chemistry, and injector calibration before operation.",
            "The calculation does not prescribe a crop nutrient requirement or fertilizer application schedule."]
    }