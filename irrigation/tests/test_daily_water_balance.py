import pytest

from irrigation.calculations import calculate_daily_root_zone_water_balance

def test_daily_balance_adds_rain_and_irrigation_and_subtracts_crop_et():
    result = calculate_daily_root_zone_water_balance(
        initial_vwc=0.20, field_capacity_vwc=0.30, wilting_point_vwc=0.10,
        root_depth_m=0.5, crop_et_mm=4, effective_rainfall_mm=2,
        net_irrigation_mm=3, irrigated_area_m2=1000)
    assert result["soil_water"]["initial_available_water_mm"] == pytest.approx(50)
    assert result["soil_water"]["final_available_water_mm"] == pytest.approx(51)
    assert result["soil_water"]["final_vwc"] == pytest.approx(0.202)
    assert result["daily_fluxes"]["net_irrigation_volume_l"] == pytest.approx(3000)

def test_balance_caps_storage_at_field_capacity_and_reports_drainage():
    result = calculate_daily_root_zone_water_balance(
        0.29, 0.30, 0.10, 0.5, crop_et_mm=0, effective_rainfall_mm=20)
    assert result["soil_water"]["final_vwc"] == pytest.approx(0.30)
    assert result["daily_fluxes"]["drainage_below_root_zone_mm"] == pytest.approx(15)

def test_balance_reports_unmet_et_when_root_zone_water_is_exhausted():
    result = calculate_daily_root_zone_water_balance(
        0.11, 0.30, 0.10, 0.5, crop_et_mm=10)
    assert result["soil_water"]["final_vwc"] == pytest.approx(0.10)
    assert result["daily_fluxes"]["unmet_crop_et_mm"] == pytest.approx(5)
    assert result["status"] == "water_stress"

def test_initial_content_above_field_capacity_is_counted_as_initial_excess():
    result = calculate_daily_root_zone_water_balance(
        0.35, 0.30, 0.10, 0.5, crop_et_mm=0)
    assert result["soil_water"]["final_vwc"] == pytest.approx(0.30)
    assert result["daily_fluxes"]["drainage_below_root_zone_mm"] == pytest.approx(25)

@pytest.mark.parametrize("bad", [-0.1, 1.1, float("nan"), float("inf"), True])
def test_invalid_initial_vwc_is_rejected(bad):
    with pytest.raises(ValueError, match="Initial soil-water content|Soil-water contents"):
        calculate_daily_root_zone_water_balance(bad, 0.3, 0.1, 0.5, 2)

def test_invalid_water_flux_and_area_are_rejected():
    with pytest.raises(ValueError, match="Crop ET"):
        calculate_daily_root_zone_water_balance(0.2, 0.3, 0.1, 0.5, -1)
    with pytest.raises(ValueError, match="Irrigated area"):
        calculate_daily_root_zone_water_balance(0.2, 0.3, 0.1, 0.5, 2, irrigated_area_m2=0)