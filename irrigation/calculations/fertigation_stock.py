"""Calculate fertilizer mass and concentration for a fertigation stock tank."""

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


def calculate_fertigation_stock_solution(
    target_nutrient_concentration_mg_l,
    irrigation_flow_m3_h,
    injector_flow_lph,
    stock_tank_volume_l,
    nutrient_mass_fraction,
    source_nutrient_concentration_mg_l=0.0,
):
    """Size a stock solution for a target nutrient concentration in irrigation water.

    The required stock nutrient concentration equals the net target nutrient
    concentration multiplied by irrigation flow divided by injector flow.
    Fertilizer mass is calculated from nutrient mass fraction.
    """
    target = _finite_nonnegative(
        target_nutrient_concentration_mg_l, "Target nutrient concentration"
    )
    source = _finite_nonnegative(
        source_nutrient_concentration_mg_l, "Source nutrient concentration"
    )
    if source > target:
        raise ValueError("Source nutrient concentration must not exceed target concentration.")
    irrigation_flow = _finite_nonnegative(
        irrigation_flow_m3_h, "Irrigation flow", positive=True
    )
    injector_flow = _finite_nonnegative(
        injector_flow_lph, "Injector flow", positive=True
    )
    tank_volume = _finite_nonnegative(
        stock_tank_volume_l, "Stock tank volume", positive=True
    )
    fraction = _finite_nonnegative(
        nutrient_mass_fraction, "Nutrient mass fraction", positive=True, maximum=1.0
    )

    net_target = target - source
    irrigation_flow_lph = irrigation_flow * 1000.0
    stock_nutrient_concentration = net_target * irrigation_flow_lph / injector_flow
    nutrient_mass_kg = stock_nutrient_concentration * tank_volume / 1_000_000.0
    fertilizer_mass_kg = nutrient_mass_kg / fraction
    fertilizer_concentration_kg_l = fertilizer_mass_kg / tank_volume
    fertilizer_mass_g = fertilizer_mass_kg * 1000.0
    injection_duration_hours = tank_volume / injector_flow
    injection_duration_minutes = injection_duration_hours * 60.0
    values = (
        irrigation_flow_lph, stock_nutrient_concentration, nutrient_mass_kg,
        fertilizer_mass_kg, fertilizer_mass_g, fertilizer_concentration_kg_l,
        injection_duration_hours, injection_duration_minutes,
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Calculated fertigation stock solution must be finite.")

    return {
        "method": "nutrient_mass_balance_between_irrigation_flow_and_stock_injection",
        "inputs": {
            "target_nutrient_concentration_mg_l": target,
            "source_nutrient_concentration_mg_l": source,
            "net_added_nutrient_concentration_mg_l": net_target,
            "irrigation_flow_m3_h": irrigation_flow,
            "injector_flow_lph": injector_flow,
            "stock_tank_volume_l": tank_volume,
            "nutrient_mass_fraction": fraction,
        },
        "stock_solution": {
            "required_stock_nutrient_concentration_mg_l": stock_nutrient_concentration,
            "required_stock_nutrient_concentration_g_l": stock_nutrient_concentration / 1000.0,
            "nutrient_mass_kg": nutrient_mass_kg,
            "fertilizer_product_mass_kg": fertilizer_mass_kg,
            "fertilizer_product_mass_g": fertilizer_mass_g,
            "fertilizer_product_concentration_kg_l": fertilizer_concentration_kg_l,
            "estimated_injection_duration_hours": injection_duration_hours,
            "estimated_injection_duration_minutes": injection_duration_minutes,
        },
        "limitations": [
            "Nutrient mass fraction must match the fertilizer label and the nutrient being calculated.",
            "The calculation assumes constant irrigation flow and injector flow during injection.",
            "Source nutrient concentration is subtracted from the target before calculating the added nutrient dose.",
            "Fertilizer solubility, chemical compatibility, precipitation, tank mixing, and crop-specific nutrient limits are not assessed.",
            "Verify injector calibration and final solution concentration before field application.",
        ],
    }
