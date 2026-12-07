"""Calculate soil dry bulk density and optional total porosity."""

import math


def _positive_finite(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{label} must be finite and positive.")
    return number


def calculate_soil_bulk_density(
    oven_dry_soil_mass_g,
    core_volume_cm3,
    particle_density_g_cm3=None,
):
    """Calculate dry bulk density from an oven-dry core sample.

    Bulk density is oven-dry soil mass divided by the known core volume.
    If particle density is supplied, total porosity is estimated as
    1 - bulk density / particle density.
    """
    mass = _positive_finite(oven_dry_soil_mass_g, "Oven-dry soil mass")
    volume = _positive_finite(core_volume_cm3, "Core volume")
    particle_density = None
    if particle_density_g_cm3 is not None:
        particle_density = _positive_finite(
            particle_density_g_cm3, "Particle density"
        )

    bulk_density_g_cm3 = mass / volume
    bulk_density_kg_m3 = bulk_density_g_cm3 * 1000.0
    if not math.isfinite(bulk_density_g_cm3) or not math.isfinite(bulk_density_kg_m3):
        raise ValueError("Calculated bulk density must be finite.")

    porosity = None
    status = "bulk_density_calculated"
    if particle_density is not None:
        if bulk_density_g_cm3 > particle_density:
            status = "bulk_density_exceeds_particle_density"
        else:
            porosity = 1.0 - bulk_density_g_cm3 / particle_density
            if not math.isfinite(porosity):
                raise ValueError("Calculated porosity must be finite.")
            status = "bulk_density_and_porosity_calculated"

    return {
        "method": "oven_dry_core_mass_divided_by_known_core_volume",
        "inputs": {
            "oven_dry_soil_mass_g": mass,
            "core_volume_cm3": volume,
            "particle_density_g_cm3": particle_density,
        },
        "soil_physical_properties": {
            "dry_bulk_density_g_cm3": bulk_density_g_cm3,
            "dry_bulk_density_kg_m3": bulk_density_kg_m3,
            "particle_density_g_cm3": particle_density,
            "total_porosity_fraction": porosity,
            "total_porosity_percent": porosity * 100.0 if porosity is not None else None,
            "status": status,
        },
        "limitations": [
            "The soil core must have a known, undisturbed volume and represent the sampled layer.",
            "The sample must be dried to constant mass using a suitable laboratory procedure.",
            "Porosity assumes the supplied particle density represents the sample mineral and organic composition.",
            "Rock fragments, shrink-swell effects, and core disturbance are not corrected.",
        ],
    }
