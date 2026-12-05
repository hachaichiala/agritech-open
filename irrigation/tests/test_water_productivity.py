import pytest

from irrigation.calculations import calculate_crop_water_productivity


def test_crop_water_productivity_calculates_irrigation_and_et_metrics():
    result = calculate_crop_water_productivity(
        harvested_yield_kg=5000,
        irrigation_volume_m3=2000,
        actual_crop_et_mm=400,
        cultivated_area_m2=10000,
    )
    assert result["water_balance"]["irrigation_application_depth_mm"] == pytest.approx(200)
    assert result["water_balance"]["actual_crop_et_volume_m3"] == pytest.approx(4000)
    assert result["productivity"]["irrigation_water_productivity_kg_m3"] == pytest.approx(2.5)
    assert result["productivity"]["actual_ET_water_productivity_kg_m3"] == pytest.approx(1.25)
    assert result["productivity"]["harvested_yield_t_ha"] == pytest.approx(5)


def test_zero_yield_produces_zero_water_productivity():
    result = calculate_crop_water_productivity(0, 100, 200, 1000)
    assert result["productivity"]["irrigation_water_productivity_kg_m3"] == 0
    assert result["productivity"]["actual_ET_water_productivity_kg_m3"] == 0


@pytest.mark.parametrize(
    "kwargs",
    [
        {"harvested_yield_kg": -1},
        {"irrigation_volume_m3": 0},
        {"actual_crop_et_mm": 0},
        {"cultivated_area_m2": 0},
        {"harvested_yield_kg": True},
        {"irrigation_volume_m3": float("inf")},
    ],
)
def test_invalid_crop_water_productivity_inputs_are_rejected(kwargs):
    values = {
        "harvested_yield_kg": 5000,
        "irrigation_volume_m3": 2000,
        "actual_crop_et_mm": 400,
        "cultivated_area_m2": 10000,
    }
    values.update(kwargs)
    with pytest.raises(ValueError):
        calculate_crop_water_productivity(**values)


def test_non_finite_productivity_result_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_crop_water_productivity(1e308, 1e-308, 1e308, 1e-308)
