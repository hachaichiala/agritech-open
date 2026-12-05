import pytest

from irrigation.calculations import calculate_soil_particle_density_from_pycnometer


def test_particle_density_from_pycnometer_displaced_water():
    result = calculate_soil_particle_density_from_pycnometer(
        oven_dry_soil_mass_g=10,
        pycnometer_plus_water_mass_g=100,
        pycnometer_plus_soil_and_water_mass_g=103,
        water_density_g_cm3=1,
    )
    calculation = result["calculation"]
    assert calculation["displaced_water_mass_g"] == pytest.approx(7)
    assert calculation["soil_solid_volume_cm3"] == pytest.approx(7)
    assert calculation["particle_density_g_cm3"] == pytest.approx(10 / 7)
    assert calculation["particle_density_kg_m3"] == pytest.approx(10000 / 7)


def test_water_density_temperature_adjusts_solid_volume():
    result = calculate_soil_particle_density_from_pycnometer(10, 100, 103, 0.998)
    assert result["calculation"]["soil_solid_volume_cm3"] == pytest.approx(7 / 0.998)


@pytest.mark.parametrize(
    "dry_mass, pyc_water, pyc_soil_water, water_density",
    [
        (0, 100, 103, 1),
        (10, 0, 3, 1),
        (10, 100, 110, 1),
        (10, 100, 103, 0),
        (10, 100, 103, True),
        (float("inf"), 100, 103, 1),
    ],
)
def test_invalid_pycnometer_measurements_are_rejected(
    dry_mass, pyc_water, pyc_soil_water, water_density
):
    with pytest.raises(ValueError):
        calculate_soil_particle_density_from_pycnometer(
            dry_mass, pyc_water, pyc_soil_water, water_density
        )


def test_non_finite_particle_density_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_soil_particle_density_from_pycnometer(
            1e308, 1e308, 1e-308, 1
        )
