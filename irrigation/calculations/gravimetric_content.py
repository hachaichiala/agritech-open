"""Calculate gravimetric soil water content from wet and dry sample masses."""

import math


def _finite_nonnegative(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"{label} must be finite and non-negative.")
    return number


def calculate_gravimetric_water_content(
    wet_sample_mass_g,
    oven_dry_sample_mass_g,
    container_mass_g=0.0,
):
    """Calculate water mass per unit dry-soil mass.

    Wet and oven-dry sample masses include the container when a non-zero
    container_mass_g is supplied. Gravimetric water content is returned as
    kg water per kg dry soil, numerically equal to g/g.
    """
    wet_mass = _finite_nonnegative(wet_sample_mass_g, "Wet sample mass")
    dry_mass = _finite_nonnegative(oven_dry_sample_mass_g, "Oven-dry sample mass")
    container_mass = _finite_nonnegative(container_mass_g, "Container mass")

    if dry_mass < container_mass:
        raise ValueError("Oven-dry sample mass must not be below container mass.")
    if wet_mass < dry_mass:
        raise ValueError("Wet sample mass must not be below oven-dry sample mass.")

    dry_soil_mass = dry_mass - container_mass
    water_mass = wet_mass - dry_mass
    if dry_soil_mass <= 0:
        raise ValueError("Dry soil mass after container tare must be positive.")

    gravimetric = water_mass / dry_soil_mass
    gravimetric_percent = gravimetric * 100.0
    if not math.isfinite(gravimetric) or not math.isfinite(gravimetric_percent):
        raise ValueError("Calculated gravimetric water content must be finite.")

    return {
        "method": "wet_minus_oven_dry_water_mass_divided_by_dry_soil_mass",
        "sample_masses": {
            "wet_sample_mass_g": wet_mass,
            "oven_dry_sample_mass_g": dry_mass,
            "container_mass_g": container_mass,
            "wet_soil_mass_g": wet_mass - container_mass,
            "dry_soil_mass_g": dry_soil_mass,
            "water_mass_g": water_mass,
        },
        "water_content": {
            "gravimetric_water_content_kg_kg": gravimetric,
            "gravimetric_water_content_percent": gravimetric_percent,
        },
        "limitations": [
            "The oven-dry mass must be measured after drying to constant mass using a suitable soil laboratory procedure.",
            "Wet and dry masses must refer to the same sample and include the same container tare.",
            "The calculation does not convert gravimetric content to volumetric content without dry bulk density.",
            "Organic matter loss during high-temperature drying and sample handling losses are not corrected.",
        ],
    }
