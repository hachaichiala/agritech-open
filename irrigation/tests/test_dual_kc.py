import pytest

from irrigation.calculations import calculate_fao56_dual_kc_crop_et


def test_dual_kc_separates_transpiration_and_soil_evaporation():
    result = calculate_fao56_dual_kc_crop_et(
        et0_mm_day=5,
        basal_crop_coefficient_kcb=0.9,
        soil_water_stress_coefficient_ks=0.8,
        soil_evaporation_coefficient_ke=0.15,
    )
    crop_et = result["crop_et"]
    assert crop_et["stress_adjusted_transpiration_coefficient"] == pytest.approx(0.72)
    assert crop_et["total_crop_coefficient"] == pytest.approx(0.87)
    assert crop_et["transpiration_component_mm_day"] == pytest.approx(3.6)
    assert crop_et["soil_evaporation_component_mm_day"] == pytest.approx(0.75)
    assert crop_et["total_adjusted_crop_et_mm_day"] == pytest.approx(4.35)


def test_zero_soil_evaporation_reduces_dual_kc_to_stressed_transpiration():
    result = calculate_fao56_dual_kc_crop_et(5, 1.0, 0.5, 0)
    assert result["crop_et"]["total_adjusted_crop_et_mm_day"] == pytest.approx(2.5)


def test_zero_stress_coefficient_removes_transpiration_component():
    result = calculate_fao56_dual_kc_crop_et(5, 1.0, 0, 0.2)
    assert result["crop_et"]["transpiration_component_mm_day"] == 0
    assert result["crop_et"]["total_adjusted_crop_et_mm_day"] == pytest.approx(1)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"et0_mm_day": -1},
        {"basal_crop_coefficient_kcb": -1},
        {"soil_water_stress_coefficient_ks": -0.1},
        {"soil_water_stress_coefficient_ks": 1.1},
        {"soil_evaporation_coefficient_ke": -1},
        {"et0_mm_day": True},
    ],
)
def test_invalid_dual_kc_inputs_are_rejected(kwargs):
    values = {
        "et0_mm_day": 5,
        "basal_crop_coefficient_kcb": 0.9,
    }
    values.update(kwargs)
    with pytest.raises(ValueError):
        calculate_fao56_dual_kc_crop_et(**values)


def test_non_finite_dual_kc_result_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_fao56_dual_kc_crop_et(1e308, 1e308, 1, 1e308)
