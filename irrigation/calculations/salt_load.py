"""Calculate dissolved-solids mass delivered with irrigation water."""

import math


def _finite_nonnegative(value, label, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"{label} must be a finite number.") from None
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return number


def calculate_irrigation_salt_load(
    total_dissolved_solids_mg_l,
    irrigation_volume_m3,
    irrigated_area_m2=None,
):
    """Estimate dissolved-solids mass applied with an irrigation volume.

    Mass conversion: mg/L × m3 × 1000 L/m3 ÷ 1,000,000 mg/kg
    equals TDS × volume ÷ 1000 kg.
    """
    tds = _finite_nonnegative(total_dissolved_solids_mg_l, "Total dissolved solids")
    volume = _finite_nonnegative(irrigation_volume_m3, "Irrigation volume")
    area = None
    if irrigated_area_m2 is not None:
        area = _finite_nonnegative(irrigated_area_m2, "Irrigated area", positive=True)

    mass_kg = tds * volume / 1000.0
    if not math.isfinite(mass_kg):
        raise ValueError("Calculated dissolved-solids mass must be finite.")

    area_load = None
    if area is not None:
        area_load = mass_kg / area * 10000.0
        if not math.isfinite(area_load):
            raise ValueError("Calculated area-based salt load must be finite.")

    return {
        "method": "measured_TDS_concentration_times_irrigation_volume",
        "inputs": {
            "total_dissolved_solids_mg_l": tds,
            "irrigation_volume_m3": volume,
            "irrigated_area_m2": area,
        },
        "salt_load": {
            "dissolved_solids_mass_kg": mass_kg,
            "dissolved_solids_mass_g": mass_kg * 1000.0,
            "dissolved_solids_load_kg_ha": area_load,
        },
        "limitations": [
            "TDS must be a measured or laboratory-reported concentration representative of the irrigation water used.",
            "The result estimates dissolved-solids mass delivered, not the mass retained in the root zone.",
            "Leaching, drainage, precipitation, plant uptake, and changes in soil salt storage are not modeled.",
            "Do not infer TDS from electrical conductivity without an appropriate site-specific conversion factor.",
        ],
    }
