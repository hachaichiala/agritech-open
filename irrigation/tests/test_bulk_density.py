import pytest

from irrigation.calculations import calculate_soil_bulk_density


def test_bulk_density_and_porosity_are_calculated_from_core_sample():
    result = calculate_soil_bulk_density(
        oven_dry_soil_mass_g=130,
        core_volume_cm3=100,
        particle_density_g_cm3=2.65,
    )
    properties = result["soil_physical_properties"]
    assert properties["dry_bulk_density_g_cm3"] == pytest.approx(1.3)
    assert properties["dry_bulk_density_kg_m3"] == pytest.approx(1300)
    assert properties["total_porosity_fraction"] == pytest.approx(1 - 1.3 / 2.65)
    assert properties["status"] == "bulk_density_and_porosity_calculated"


def test_bulk_density_is_available_without_particle_density():
    result = calculate_soil_bulk_density(130, 100)
    properties = result["soil_physical_properties"]
    assert properties["dry_bulk_density_g_cm3"] == pytest.approx(1.3)
    assert properties["total_porosity_fraction"] is None
    assert properties["status"] == "bulk_density_calculated"


def test_bulk_density_above_particle_density_is_flagged():
    result = calculate_soil_bulk_density(270, 100, 2.65)
    properties = result["soil_physical_properties"]
    assert properties["total_porosity_fraction"] is None
    assert properties["status"] == "bulk_density_exceeds_particle_density"


@pytest.mark.parametrize(
    "mass, volume, particle",
    [
        (0, 100, None),
        (100, 0, None),
        (-1, 100, None),
        (100, 100, 0),
        (True, 100, None),
        (100, float("inf"), None),
    ],
)
def test_invalid_bulk_density_inputs_are_rejected(mass, volume, particle):
    with pytest.raises(ValueError):
        calculate_soil_bulk_density(mass, volume, particle)


def test_non_finite_bulk_density_result_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_soil_bulk_density(1e308, 1e-308)
