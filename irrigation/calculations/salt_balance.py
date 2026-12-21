"""Estimate dissolved-solids mass balance across irrigation and drainage."""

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


def calculate_irrigation_salt_balance(
    irrigation_tds_mg_l,
    irrigation_volume_m3,
    drainage_tds_mg_l,
    drainage_volume_m3,
    irrigated_area_m2=None,
    balance_tolerance_kg=1e-6,
):
    """Compare dissolved-solids mass entering with irrigation and leaving in drainage.

    Salt mass in kg is TDS in mg/L multiplied by volume in m3 and divided
    by 1000. Positive balance means more dissolved-solids mass entered than
    left in measured drainage during the stated accounting period.
    """
    irrigation_tds = _finite_nonnegative(irrigation_tds_mg_l, "Irrigation TDS")
    irrigation_volume = _finite_nonnegative(irrigation_volume_m3, "Irrigation volume")
    drainage_tds = _finite_nonnegative(drainage_tds_mg_l, "Drainage TDS")
    drainage_volume = _finite_nonnegative(drainage_volume_m3, "Drainage volume")
    tolerance = _finite_nonnegative(balance_tolerance_kg, "Balance tolerance")
    area = None
    if irrigated_area_m2 is not None:
        area = _finite_nonnegative(irrigated_area_m2, "Irrigated area", positive=True)

    input_mass = irrigation_tds * irrigation_volume / 1000.0
    exported_mass = drainage_tds * drainage_volume / 1000.0
    net_balance = input_mass - exported_mass
    if not all(math.isfinite(value) for value in (input_mass, exported_mass, net_balance)):
        raise ValueError("Calculated salt mass balance must be finite.")

    if abs(net_balance) <= tolerance:
        status = "approximately_balanced"
    elif net_balance > 0:
        status = "net_dissolved_solids_input"
    else:
        status = "net_dissolved_solids_export"

    area_load = None
    if area is not None:
        area_load = net_balance / area * 10000.0
        if not math.isfinite(area_load):
            raise ValueError("Area-based salt balance must be finite.")

    return {
        "method": "irrigation_dissolved_solids_input_minus_measured_drainage_export",
        "inputs": {
            "irrigation_tds_mg_l": irrigation_tds,
            "irrigation_volume_m3": irrigation_volume,
            "drainage_tds_mg_l": drainage_tds,
            "drainage_volume_m3": drainage_volume,
            "irrigated_area_m2": area,
            "balance_tolerance_kg": tolerance,
        },
        "salt_balance": {
            "irrigation_salt_input_kg": input_mass,
            "measured_drainage_salt_export_kg": exported_mass,
            "net_dissolved_solids_balance_kg": net_balance,
            "net_balance_kg_ha": area_load,
            "status": status,
        },
        "limitations": [
            "Irrigation and drainage TDS and volumes must cover the same accounting period and field boundary.",
            "Positive balance is potential net input to the field system, not a direct measurement of salt stored in the root zone.",
            "Fertilizer salts, rainfall inputs, capillary rise, precipitation, dissolution, and unmeasured drainage are excluded.",
            "The result does not replace soil salinity measurements or a calibrated root-zone salt balance.",
        ],
    }
