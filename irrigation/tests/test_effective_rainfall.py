import pytest

from irrigation.calculations import estimate_monthly_effective_rainfall, calculate_monthly_irrigation_from_rainfall

def test_usda_scs_effective_rainfall_below_threshold():
    result = estimate_monthly_effective_rainfall(100.0)
    assert result["effective_rainfall_mm"] == pytest.approx(84.0)
    assert result["ineffective_rainfall_mm"] == pytest.approx(16.0)

def test_usda_scs_formula_is_continuous_at_250_mm():
    assert estimate_monthly_effective_rainfall(250)["effective_rainfall_mm"] == pytest.approx(150)
    assert estimate_monthly_effective_rainfall(250.001)["effective_rainfall_mm"] == pytest.approx(150.0001)

def test_monthly_plan_calculates_net_and_gross_volumes():
    result = calculate_monthly_irrigation_from_rainfall([
        {"name": "January", "rainfall_mm": 100, "crop_et_mm": 120},
        {"name": "February", "rainfall_mm": 0, "crop_et_mm": 80}], 1000, 80)
    jan, feb = result["months"]
    assert jan["net_irrigation_mm"] == pytest.approx(36)
    assert jan["gross_irrigation_mm"] == pytest.approx(45)
    assert jan["gross_irrigation_l"] == pytest.approx(45000)
    assert feb["gross_irrigation_l"] == pytest.approx(100000)
    assert result["summary"]["gross_irrigation_m3"] == pytest.approx(145)

def test_rainfall_exceeding_crop_et_gives_zero_irrigation():
    result = calculate_monthly_irrigation_from_rainfall([{"name": "Wet", "rainfall_mm": 200, "crop_et_mm": 10}], 500)
    assert result["months"][0]["gross_irrigation_l"] == 0

@pytest.mark.parametrize("rain", [-1, float("inf"), float("nan"), True])
def test_invalid_rainfall_is_rejected(rain):
    with pytest.raises(ValueError, match="Rainfall"):
        estimate_monthly_effective_rainfall(rain)

def test_invalid_efficiency_and_duplicate_months_are_rejected():
    with pytest.raises(ValueError, match="Application efficiency"):
        calculate_monthly_irrigation_from_rainfall([{"name":"A","rainfall_mm":1,"crop_et_mm":1}], 10, 0)
    with pytest.raises(ValueError, match="Duplicate month"):
        calculate_monthly_irrigation_from_rainfall([{"name":"A","rainfall_mm":1,"crop_et_mm":1},{"name":"A","rainfall_mm":2,"crop_et_mm":2}], 10)