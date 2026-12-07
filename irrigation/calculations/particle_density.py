"""Estimate soil particle density from pycnometer mass measurements."""

import math


def _positive_finite(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{label} must be finite and positive.")
    return number


def calculate_soil_particle_density_from_pycnometer(
    oven_dry_soil_mass_g,
    pycnometer_plus_water_mass_g,
    pycnometer_plus_soil_and_water_mass_g,
    water_density_g_cm3,
):
    """Calculate particle density from displaced water in a pycnometer.

    Solids volume = (pycnometer + water mass + dry soil mass
    - pycnometer + soil + water mass) / water density.
    Particle density = dry soil mass / solids volume.
    """
    dry_mass = _positive_finite(oven_dry_soil_mass_g, "Oven-dry soil mass")
    pyc_water = _positive_finite(
        pycnometer_plus_water_mass_g, "Pycnometer plus water mass"
    )
    pyc_soil_water = _positive_finite(
        pycnometer_plus_soil_and_water_mass_g,
        "Pycnometer plus soil and water mass",
    )
    water_density = _positive_finite(water_density_g_cm3, "Water density")

    displaced_water_mass = pyc_water + dry_mass - pyc_soil_water
    if not math.isfinite(displaced_water_mass) or displaced_water_mass <= 0:
        raise ValueError(
            "Calculated displaced-water mass must be finite and positive. Check pycnometer measurements."
        )
    solids_volume = displaced_water_mass / water_density
    particle_density = dry_mass / solids_volume
    particle_density_kg_m3 = particle_density * 1000.0
    values = (solids_volume, particle_density, particle_density_kg_m3)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Calculated soil particle density must be finite.")

    return {
        "method": "pycnometer_displaced_water_mass",
        "measurements": {
            "oven_dry_soil_mass_g": dry_mass,
            "pycnometer_plus_water_mass_g": pyc_water,
            "pycnometer_plus_soil_and_water_mass_g": pyc_soil_water,
            "water_density_g_cm3": water_density,
        },
        "calculation": {
            "displaced_water_mass_g": displaced_water_mass,
            "soil_solid_volume_cm3": solids_volume,
            "particle_density_g_cm3": particle_density,
            "particle_density_kg_m3": particle_density_kg_m3,
        },
        "limitations": [
            "Pycnometer measurements must use the same clean vessel and a consistent temperature.",
            "Water density must correspond to the measurement temperature.",
            "Entrapped air, incomplete wetting, dissolved salts, and loss of fine particles may bias the result.",
            "The result represents the tested soil fraction and may not represent coarse fragments unless separately accounted for.",
        ],
    }
