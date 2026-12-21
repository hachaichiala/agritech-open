import pytest

from irrigation.calculations import calculate_irrigation_salt_load


def test_salt_load_uses_measured_tds_and_irrigation_volume():
    result = calculate_irrigation_salt_load(
        total_dissolved_solids_mg_l=1000,
        irrigation_volume_m3=20,
        irrigated_area_m2=1000,
    )
    assert result["salt_load"]["dissolved_solids_mass_kg"] == pytest.approx(20)
    assert result["salt_load"]["dissolved_solids_mass_g"] == pytest.approx(20000)
    assert result["salt_load"]["dissolved_solids_load_kg_ha"] == pytest.approx(200)


def test_area_based_load_is_optional():
    result = calculate_irrigation_salt_load(500, 10)
    assert result["salt_load"]["dissolved_solids_mass_kg"] == pytest.approx(5)
    assert result["salt_load"]["dissolved_solids_load_kg_ha"] is None


def test_zero_concentration_or_volume_produces_zero_salt_load():
    assert calculate_irrigation_salt_load(0, 10)["salt_load"]["dissolved_solids_mass_kg"] == 0
    assert calculate_irrigation_salt_load(500, 0)["salt_load"]["dissolved_solids_mass_kg"] == 0


@pytest.mark.parametrize(
    "tds, volume, area",
    [
        (-1, 10, 100),
        (500, -1, 100),
        (500, 10, 0),
        (True, 10, 100),
        (500, float("inf"), 100),
        (float("nan"), 10, 100),
    ],
)
def test_invalid_salt_load_inputs_are_rejected(tds, volume, area):
    with pytest.raises(ValueError):
        calculate_irrigation_salt_load(tds, volume, area)


def test_non_finite_mass_result_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_irrigation_salt_load(1e308, 1e308)


def test_non_finite_area_load_is_rejected():
    with pytest.raises(ValueError, match="area-based"):
        calculate_irrigation_salt_load(1e308, 1, 1e-308)


def test_oversized_integer_measurement_is_rejected_as_value_error():
    with pytest.raises(ValueError, match="finite number"):
        calculate_irrigation_salt_load(10**10000, 1)
