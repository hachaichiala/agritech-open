import pytest

from irrigation.calculations import calculate_fao56_water_stress_coefficient


def test_no_water_stress_when_depletion_is_below_raw():
    result = calculate_fao56_water_stress_coefficient(100, 40, 30, 5, 1.1)
    assert result["crop_water"]["water_stress_coefficient_ks"] == pytest.approx(1)
    assert result["crop_water"]["adjusted_crop_et_mm_day"] == pytest.approx(5.5)
    assert result["crop_water"]["stress_status"] == "no_water_stress"


def test_partial_water_stress_between_raw_and_taw():
    result = calculate_fao56_water_stress_coefficient(100, 40, 70, 5, 1.1)
    assert result["crop_water"]["water_stress_coefficient_ks"] == pytest.approx(0.5)
    assert result["crop_water"]["adjusted_crop_et_mm_day"] == pytest.approx(2.75)
    assert result["crop_water"]["stress_status"] == "water_stress"


def test_maximum_water_stress_at_or_above_taw():
    result = calculate_fao56_water_stress_coefficient(100, 40, 120, 5, 1.1)
    assert result["crop_water"]["water_stress_coefficient_ks"] == 0
    assert result["crop_water"]["adjusted_crop_et_mm_day"] == 0
    assert result["crop_water"]["stress_status"] == "maximum_water_stress"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"total_available_water_mm": 0},
        {"readily_available_water_mm": 0},
        {"readily_available_water_mm": 101},
        {"current_root_zone_depletion_mm": -1},
        {"et0_mm_day": -1},
        {"crop_coefficient_kc": -1},
        {"total_available_water_mm": True},
    ],
)
def test_invalid_water_stress_inputs_are_rejected(kwargs):
    values = {
        "total_available_water_mm": 100,
        "readily_available_water_mm": 40,
        "current_root_zone_depletion_mm": 30,
        "et0_mm_day": 5,
        "crop_coefficient_kc": 1.1,
    }
    values.update(kwargs)
    with pytest.raises(ValueError):
        calculate_fao56_water_stress_coefficient(**values)


def test_non_finite_adjusted_crop_et_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_fao56_water_stress_coefficient(
            1e308, 1e307, 0, 1e308, 1e308
        )
