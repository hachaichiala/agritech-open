import pytest

from irrigation.calculations import convert_gravimetric_to_volumetric_water_content


def test_gravimetric_to_volumetric_conversion_uses_bulk_density():
    result = convert_gravimetric_to_volumetric_water_content(
        gravimetric_water_content_kg_kg=0.20,
        dry_bulk_density_kg_m3=1400,
        water_density_kg_m3=1000,
        porosity_fraction=0.45,
    )
    water = result["water_content"]
    assert water["volumetric_water_content_m3_m3"] == pytest.approx(0.28)
    assert water["volumetric_water_content_percent"] == pytest.approx(28)
    assert water["saturation_fraction_of_porosity"] == pytest.approx(0.28 / 0.45)
    assert water["physical_status"] == "within_physical_volume_fraction_limit"


def test_vwc_above_porosity_is_flagged_without_clipping():
    result = convert_gravimetric_to_volumetric_water_content(
        0.4, 1500, porosity_fraction=0.5
    )
    assert result["water_content"]["volumetric_water_content_m3_m3"] == pytest.approx(0.6)
    assert result["water_content"]["physical_status"] == "above_supplied_porosity"


def test_vwc_above_one_is_flagged():
    result = convert_gravimetric_to_volumetric_water_content(1.0, 1500)
    assert result["water_content"]["physical_status"] == "above_physical_volume_fraction_limit"


def test_zero_gravimetric_water_content_produces_zero_vwc():
    result = convert_gravimetric_to_volumetric_water_content(0, 1400)
    assert result["water_content"]["volumetric_water_content_m3_m3"] == 0


@pytest.mark.parametrize(
    "kwargs",
    [
        {"gravimetric_water_content_kg_kg": -0.1},
        {"dry_bulk_density_kg_m3": 0},
        {"water_density_kg_m3": 0},
        {"porosity_fraction": -0.1},
        {"porosity_fraction": 1.1},
        {"gravimetric_water_content_kg_kg": True},
        {"dry_bulk_density_kg_m3": float("inf")},
    ],
)
def test_invalid_gravimetric_conversion_inputs_are_rejected(kwargs):
    values = {
        "gravimetric_water_content_kg_kg": 0.2,
        "dry_bulk_density_kg_m3": 1400,
    }
    values.update(kwargs)
    with pytest.raises(ValueError):
        convert_gravimetric_to_volumetric_water_content(**values)


def test_non_finite_vwc_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        convert_gravimetric_to_volumetric_water_content(1e308, 1e308)
