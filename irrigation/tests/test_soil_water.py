import pytest

from irrigation.calculations import calculate_irrigation_trigger


def test_fao56_irrigation_trigger_calculates_interval_refill_and_runtime():
    result = calculate_irrigation_trigger(
        field_capacity_vwc=0.30,
        wilting_point_vwc=0.15,
        root_depth_m=0.60,
        depletion_fraction=0.50,
        crop_et_mm_day=5.0,
        irrigated_area_m2=100.0,
        application_efficiency_percent=90.0,
        sector_flow_lph=1000.0,
    )

    assert result["soil_water"]["total_available_water_mm"] == pytest.approx(90.0)
    assert result["soil_water"]["readily_available_water_mm"] == pytest.approx(45.0)
    assert result["irrigation"]["estimated_interval_days"] == pytest.approx(9.0)
    assert result["irrigation"]["gross_application_depth_mm"] == pytest.approx(50.0)
    assert result["irrigation"]["gross_application_volume_l"] == pytest.approx(5000.0)
    assert result["irrigation"]["estimated_runtime_hours"] == pytest.approx(5.0)


def test_effective_rainfall_reduces_daily_depletion_and_extends_interval():
    result = calculate_irrigation_trigger(
        field_capacity_vwc=0.30,
        wilting_point_vwc=0.15,
        root_depth_m=0.60,
        depletion_fraction=0.50,
        crop_et_mm_day=5.0,
        irrigated_area_m2=100.0,
        application_efficiency_percent=90.0,
        sector_flow_lph=1000.0,
        effective_rainfall_mm_day=2.0,
    )

    assert result["irrigation"]["net_daily_root_zone_depletion_mm"] == pytest.approx(3.0)
    assert result["irrigation"]["estimated_interval_days"] == pytest.approx(15.0)
    assert result["irrigation"]["net_refill_depth_mm"] == pytest.approx(45.0)


def test_effective_rainfall_at_or_above_crop_et_suspends_interval_estimate():
    for rainfall in (5.0, 7.0):
        result = calculate_irrigation_trigger(
            field_capacity_vwc=0.30,
            wilting_point_vwc=0.15,
            root_depth_m=0.60,
            depletion_fraction=0.50,
            crop_et_mm_day=5.0,
            irrigated_area_m2=100.0,
            application_efficiency_percent=90.0,
            sector_flow_lph=1000.0,
            effective_rainfall_mm_day=rainfall,
        )

        assert result["irrigation"]["net_daily_root_zone_depletion_mm"] == 0.0
        assert result["irrigation"]["estimated_interval_days"] is None


def test_effective_rainfall_must_be_non_negative_and_finite():
    parameters = {
        "field_capacity_vwc": 0.30,
        "wilting_point_vwc": 0.15,
        "root_depth_m": 0.60,
        "depletion_fraction": 0.50,
        "crop_et_mm_day": 5.0,
        "irrigated_area_m2": 100.0,
        "application_efficiency_percent": 90.0,
        "sector_flow_lph": 1000.0,
    }

    for rainfall in (-0.1, float("nan"), float("inf")):
        with pytest.raises(ValueError, match="Effective rainfall"):
            calculate_irrigation_trigger(
                **parameters, effective_rainfall_mm_day=rainfall
            )
