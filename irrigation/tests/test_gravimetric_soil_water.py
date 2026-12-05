import pytest

from irrigation.calculations import calculate_available_soil_water_from_gravimetric


def test_gravimetric_inputs_convert_to_taw_raw_and_storage_volumes():
    result = calculate_available_soil_water_from_gravimetric(
        field_capacity_gravimetric_kg_kg=0.25,
        wilting_point_gravimetric_kg_kg=0.10,
        dry_bulk_density_kg_m3=1400,
        root_depth_m=0.6,
        depletion_fraction=0.5,
        irrigated_area_m2=100,
        porosity_fraction=0.5,
    )
    soil = result["soil_water"]
    assert soil["field_capacity_vwc_m3_m3"] == pytest.approx(0.35)
    assert soil["wilting_point_vwc_m3_m3"] == pytest.approx(0.14)
    assert soil["total_available_water_mm"] == pytest.approx(126)
    assert soil["readily_available_water_mm"] == pytest.approx(63)
    assert result["storage_volumes"]["total_available_water_l"] == pytest.approx(12600)
    assert result["storage_volumes"]["readily_available_water_l"] == pytest.approx(6300)


def test_storage_volumes_are_optional_when_area_is_not_supplied():
    result = calculate_available_soil_water_from_gravimetric(
        0.25, 0.10, 1400, 0.6, 0.5
    )
    assert result["storage_volumes"]["total_available_water_l"] is None


def test_field_capacity_above_porosity_is_rejected():
    with pytest.raises(ValueError, match="exceeds supplied soil porosity"):
        calculate_available_soil_water_from_gravimetric(
            0.30, 0.10, 1500, 0.5, 0.5, porosity_fraction=0.4
        )


@pytest.mark.parametrize(
    "kwargs",
    [
        {"field_capacity_gravimetric_kg_kg": 0.1},
        {"wilting_point_gravimetric_kg_kg": 0.3},
        {"dry_bulk_density_kg_m3": 0},
        {"root_depth_m": 0},
        {"depletion_fraction": 1.1},
        {"water_density_kg_m3": 0},
        {"irrigated_area_m2": 0},
        {"porosity_fraction": 1.1},
        {"field_capacity_gravimetric_kg_kg": True},
    ],
)
def test_invalid_gravimetric_soil_water_inputs_are_rejected(kwargs):
    values = {
        "field_capacity_gravimetric_kg_kg": 0.25,
        "wilting_point_gravimetric_kg_kg": 0.10,
        "dry_bulk_density_kg_m3": 1400,
        "root_depth_m": 0.6,
        "depletion_fraction": 0.5,
    }
    values.update(kwargs)
    with pytest.raises(ValueError):
        calculate_available_soil_water_from_gravimetric(**values)


def test_non_finite_storage_result_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_available_soil_water_from_gravimetric(
            1e308, 1e307, 1e308, 1e308, 1.0
        )
