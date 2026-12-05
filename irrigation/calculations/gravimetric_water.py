"""Convert gravimetric soil water content to volumetric water content."""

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


def convert_gravimetric_to_volumetric_water_content(
    gravimetric_water_content_kg_kg,
    dry_bulk_density_kg_m3,
    water_density_kg_m3=1000.0,
    porosity_fraction=None,
):
    """Convert gravimetric water content to VWC using bulk density.

    VWC = gravimetric water content × dry bulk density / water density.
    Gravimetric water content is kg water per kg dry soil. Densities use
    kg/m3. An optional porosity fraction supports a saturation check.
    """
    gravimetric = _finite_nonnegative(
        gravimetric_water_content_kg_kg, "Gravimetric water content"
    )
    bulk_density = _finite_nonnegative(
        dry_bulk_density_kg_m3, "Dry bulk density", positive=True
    )
    water_density = _finite_nonnegative(
        water_density_kg_m3, "Water density", positive=True
    )
    porosity = None
    if porosity_fraction is not None:
        porosity = _finite_nonnegative(
            porosity_fraction, "Porosity fraction", maximum=1.0
        )

    vwc = gravimetric * bulk_density / water_density
    if not math.isfinite(vwc):
        raise ValueError("Calculated volumetric water content must be finite.")

    saturation_fraction = vwc / porosity if porosity is not None and porosity > 0 else None
    if saturation_fraction is not None and not math.isfinite(saturation_fraction):
        raise ValueError("Calculated saturation fraction must be finite.")
    if not math.isfinite(vwc * 100.0):
        raise ValueError("Calculated volumetric water content percent must be finite.")

    if vwc > 1.0:
        physical_status = "above_physical_volume_fraction_limit"
    elif porosity is not None and vwc > porosity:
        physical_status = "above_supplied_porosity"
    else:
        physical_status = "within_physical_volume_fraction_limit"

    return {
        "method": "gravimetric_water_content_times_dry_bulk_density_divided_by_water_density",
        "inputs": {
            "gravimetric_water_content_kg_kg": gravimetric,
            "dry_bulk_density_kg_m3": bulk_density,
            "water_density_kg_m3": water_density,
            "porosity_fraction": porosity,
        },
        "water_content": {
            "volumetric_water_content_m3_m3": vwc,
            "volumetric_water_content_percent": vwc * 100.0,
            "saturation_fraction_of_porosity": saturation_fraction,
            "physical_status": physical_status,
        },
        "limitations": [
            "Dry bulk density must represent the same soil layer and sampling location as the gravimetric sample.",
            "The conversion assumes consistent mass and volume bases and uses the supplied water density.",
            "A result above porosity indicates inconsistent measurements, units, or sample conditions and must be investigated.",
            "The calculation does not determine field capacity, wilting point, or plant-available water.",
        ],
    }
