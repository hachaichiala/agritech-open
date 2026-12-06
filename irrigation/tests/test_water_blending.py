import pytest

from irrigation.calculations.water_blending import calculate_irrigation_water_blend


def test_water_blend_calculates_ecw_and_required_low_salinity_share():
    result = calculate_irrigation_water_blend(
        low_ecw_ds_m=0.4,
        high_ecw_ds_m=2.0,
        low_salinity_volume_fraction=0.5,
        target_ecw_ds_m=1.0,
    )
    assert result["estimated_blended_ecw_ds_m_at_25_c"] == pytest.approx(1.2)
    assert result["minimum_low_salinity_volume_fraction"] == pytest.approx(0.625)
    assert result["status"] == "increase_low_salinity_source_fraction"


def test_water_blend_reports_when_current_mix_meets_target():
    result = calculate_irrigation_water_blend(0.4, 2.0, 0.75, 1.0)
    assert result["estimated_blended_ecw_ds_m_at_25_c"] == pytest.approx(0.8)
    assert result["status"] == "target_met_by_current_blend"


def test_water_blend_reports_target_below_best_source():
    result = calculate_irrigation_water_blend(0.4, 2.0, 0.5, 0.3)
    assert result["minimum_low_salinity_volume_fraction"] is None
    assert result["status"] == "target_below_low_salinity_source"


def test_water_blend_reports_target_above_high_source():
    result = calculate_irrigation_water_blend(0.4, 2.0, 0.0, 2.5)
    assert result["minimum_low_salinity_volume_fraction"] == 0.0
    assert result["status"] == "target_met_by_high_salinity_source"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"low_ecw_ds_m": 2, "high_ecw_ds_m": 2, "low_salinity_volume_fraction": 0.5, "target_ecw_ds_m": 1},
        {"low_ecw_ds_m": 3, "high_ecw_ds_m": 2, "low_salinity_volume_fraction": 0.5, "target_ecw_ds_m": 1},
        {"low_ecw_ds_m": 0.4, "high_ecw_ds_m": 2, "low_salinity_volume_fraction": 1.1, "target_ecw_ds_m": 1},
        {"low_ecw_ds_m": -0.1, "high_ecw_ds_m": 2, "low_salinity_volume_fraction": 0.5, "target_ecw_ds_m": 1},
        {"low_ecw_ds_m": 0.4, "high_ecw_ds_m": 2, "low_salinity_volume_fraction": 0.5, "target_ecw_ds_m": float("nan")},
    ],
)
def test_water_blend_rejects_invalid_inputs(kwargs):
    with pytest.raises(ValueError):
        calculate_irrigation_water_blend(**kwargs)
