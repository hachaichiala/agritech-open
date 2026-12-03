import pytest

from irrigation.calculations import plan_daily_irrigation_from_salinity


def _sector_design(flow_lph=1000.0):
    return {
        "sectors": [{
            "name": "orchard",
            "analysis": {
                "design_duty": {"sector_design_flow_lph": flow_lph},
                "design_flow_lph": flow_lph,
            },
        }]
    }


def test_salinity_plan_applies_leaching_before_efficiency_and_schedules_runtime():
    result = plan_daily_irrigation_from_salinity(
        sector_design=_sector_design(),
        crops_by_sector={"orchard": [{"name": "trees", "kc": 1.0, "area_m2": 100.0}]},
        et0_mm_day=5.0,
        irrigation_water_ec_ds_m=1.2,
        crop_max_soil_ec_ds_m_by_sector={"orchard": 3.0},
        available_runtime_hours_per_day=2.0,
        application_efficiency_percent=90.0,
    )

    leaching = result["leaching_by_sector"]["orchard"]
    assert leaching["leaching"]["required_leaching_fraction"] == pytest.approx(0.2)
    assert leaching["application"]["gross_application_volume_l"] == pytest.approx(694.4444444444)
    assert result["schedule"]["summary"]["total_runtime_hours"] == pytest.approx(0.6944444444)
    assert result["schedule"]["summary"]["fits_available_runtime"] is True


def test_salinity_plan_requires_threshold_for_every_designed_sector():
    with pytest.raises(ValueError, match="thresholds must match"):
        plan_daily_irrigation_from_salinity(
            sector_design=_sector_design(),
            crops_by_sector={"orchard": [{"name": "trees", "kc": 1.0, "area_m2": 100.0}]},
            et0_mm_day=5.0,
            irrigation_water_ec_ds_m=1.2,
            crop_max_soil_ec_ds_m_by_sector={},
            available_runtime_hours_per_day=2.0,
        )


def test_salinity_plan_rejects_unworkable_leaching_fraction():
    with pytest.raises(ValueError, match="leaching fraction is at least 1"):
        plan_daily_irrigation_from_salinity(
            sector_design=_sector_design(),
            crops_by_sector={"orchard": [{"name": "trees", "kc": 1.0, "area_m2": 100.0}]},
            et0_mm_day=5.0,
            irrigation_water_ec_ds_m=6.0,
            crop_max_soil_ec_ds_m_by_sector={"orchard": 3.0},
            available_runtime_hours_per_day=2.0,
        )
