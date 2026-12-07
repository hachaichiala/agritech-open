"""Estimate sediment mass and deposited volume entering a reservoir."""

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


def estimate_reservoir_sediment_deposition(
    runoff_volume_m3,
    suspended_sediment_concentration_mg_l,
    reservoir_trapping_efficiency_percent,
    deposited_sediment_dry_bulk_density_kg_m3,
):
    """Estimate incoming sediment mass, trapped mass, and deposited volume.

    Incoming sediment mass = runoff volume × suspended sediment concentration
    with unit conversion to kg. Deposited volume uses dry sediment bulk density.
    """
    runoff = _finite_nonnegative(runoff_volume_m3, "Runoff volume")
    concentration = _finite_nonnegative(
        suspended_sediment_concentration_mg_l,
        "Suspended sediment concentration",
    )
    efficiency = _finite_nonnegative(
        reservoir_trapping_efficiency_percent,
        "Reservoir trapping efficiency",
        maximum=100.0,
    )
    density = _finite_nonnegative(
        deposited_sediment_dry_bulk_density_kg_m3,
        "Deposited sediment dry bulk density",
        positive=True,
    )

    incoming_mass_kg = runoff * concentration / 1000.0
    trapped_mass_kg = incoming_mass_kg * efficiency / 100.0
    deposited_volume_m3 = trapped_mass_kg / density
    values = (incoming_mass_kg, trapped_mass_kg, deposited_volume_m3)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Calculated reservoir sediment deposition must be finite.")

    return {
        "method": "runoff_volume_times_suspended_sediment_concentration_and_trapping_efficiency",
        "inputs": {
            "runoff_volume_m3": runoff,
            "suspended_sediment_concentration_mg_l": concentration,
            "reservoir_trapping_efficiency_percent": efficiency,
            "deposited_sediment_dry_bulk_density_kg_m3": density,
        },
        "sediment_balance": {
            "incoming_sediment_mass_kg": incoming_mass_kg,
            "trapped_sediment_mass_kg": trapped_mass_kg,
            "sediment_mass_passing_reservoir_kg": incoming_mass_kg - trapped_mass_kg,
            "estimated_deposited_sediment_volume_m3": deposited_volume_m3,
        },
        "limitations": [
            "Suspended sediment concentration should represent a flow-weighted sample of the runoff event.",
            "Trapping efficiency depends on reservoir geometry, residence time, particle size, and operating conditions.",
            "Deposited dry bulk density must represent the settled sediment after consolidation.",
            "The estimate does not include bed load, sediment resuspension, flushing, or sediment compaction over time.",
        ],
    }
