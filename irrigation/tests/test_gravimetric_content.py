import pytest

from irrigation.calculations import calculate_gravimetric_water_content


def test_gravimetric_water_content_from_sample_masses():
    result = calculate_gravimetric_water_content(
        wet_sample_mass_g=130,
        oven_dry_sample_mass_g=110,
        container_mass_g=10,
    )
    masses = result["sample_masses"]
    assert masses["dry_soil_mass_g"] == pytest.approx(100)
    assert masses["water_mass_g"] == pytest.approx(20)
    assert result["water_content"]["gravimetric_water_content_kg_kg"] == pytest.approx(0.2)
    assert result["water_content"]["gravimetric_water_content_percent"] == pytest.approx(20)


def test_gravimetric_water_content_without_container_tare():
    result = calculate_gravimetric_water_content(120, 100)
    assert result["water_content"]["gravimetric_water_content_kg_kg"] == pytest.approx(0.2)


def test_dry_sample_equal_to_wet_sample_has_zero_water():
    result = calculate_gravimetric_water_content(100, 100)
    assert result["water_content"]["gravimetric_water_content_kg_kg"] == 0


@pytest.mark.parametrize(
    "wet, dry, container",
    [
        (-1, 10, 0),
        (9, 10, 0),
        (100, 10, 10),
        (100, 100, 100),
        (True, 10, 0),
        (float("inf"), 10, 0),
    ],
)
def test_invalid_gravimetric_sample_masses_are_rejected(wet, dry, container):
    with pytest.raises(ValueError):
        calculate_gravimetric_water_content(wet, dry, container)


def test_non_finite_gravimetric_result_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_gravimetric_water_content(1e308, 1e-308)
