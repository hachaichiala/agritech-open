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


def test_salinity_sensitivity_compares_water_volume_and_runtime_to_first_scenario():
    from irrigation.calculations import analyze_salinity_sensitivity

    result = analyze_salinity_sensitivity(
        sector_design=_sector_design(),
        crops_by_sector={"orchard": [{"name": "trees", "kc": 1.0, "area_m2": 100.0}]},
        et0_mm_day=5.0,
        irrigation_water_ec_scenarios_ds_m=[0.6, 1.2, 2.0],
        crop_max_soil_ec_ds_m_by_sector={"orchard": 3.0},
        available_runtime_hours_per_day=1.0,
        application_efficiency_percent=90.0,
    )

    low, middle, high = result["scenarios"]
    assert low["additional_daily_volume_vs_reference_l"] == pytest.approx(0.0)
    assert low["additional_runtime_vs_reference_hours"] == pytest.approx(0.0)
    assert high["daily_irrigation_volume_l"] > low["daily_irrigation_volume_l"]
    assert high["daily_runtime_hours"] > low["daily_runtime_hours"]
    assert high["additional_daily_volume_vs_reference_l"] == pytest.approx(
        high["daily_irrigation_volume_l"] - low["daily_irrigation_volume_l"]
    )
    assert result["summary"]["maximum_daily_runtime_hours"] == pytest.approx(
        high["daily_runtime_hours"]
    )


def test_salinity_sensitivity_flags_scenarios_over_daily_runtime_capacity():
    from irrigation.calculations import analyze_salinity_sensitivity

    common = {
        "sector_design": _sector_design(),
        "crops_by_sector": {"orchard": [{"name": "trees", "kc": 1.0, "area_m2": 100.0}]},
        "et0_mm_day": 5.0,
        "crop_max_soil_ec_ds_m_by_sector": {"orchard": 3.0},
        "application_efficiency_percent": 90.0,
    }
    low_plan = plan_daily_irrigation_from_salinity(
        **common,
        irrigation_water_ec_ds_m=0.6,
        available_runtime_hours_per_day=10.0,
    )
    high_plan = plan_daily_irrigation_from_salinity(
        **common,
        irrigation_water_ec_ds_m=2.0,
        available_runtime_hours_per_day=10.0,
    )
    low_runtime = low_plan["schedule"]["summary"]["total_runtime_hours"]
    high_runtime = high_plan["schedule"]["summary"]["total_runtime_hours"]
    capacity = (low_runtime + high_runtime) / 2.0

    result = analyze_salinity_sensitivity(
        **common,
        irrigation_water_ec_scenarios_ds_m=[0.6, 2.0],
        available_runtime_hours_per_day=capacity,
    )

    assert result["scenarios"][0]["fits_available_runtime"] is True
    assert result["scenarios"][1]["fits_available_runtime"] is False
    assert result["summary"]["scenarios_exceeding_runtime_capacity"] == [2.0]


@pytest.mark.parametrize("values", [[1.0], [1.0, 1.0], [1.0, -0.1], [1.0, float("nan")], [1.0, True]])
def test_salinity_sensitivity_rejects_invalid_ec_scenarios(values):
    from irrigation.calculations import analyze_salinity_sensitivity

    with pytest.raises(ValueError, match="EC scenario|unique|At least two"):
        analyze_salinity_sensitivity(
            sector_design=_sector_design(),
            crops_by_sector={"orchard": [{"name": "trees", "kc": 1.0, "area_m2": 100.0}]},
            et0_mm_day=5.0,
            irrigation_water_ec_scenarios_ds_m=values,
            crop_max_soil_ec_ds_m_by_sector={"orchard": 3.0},
            available_runtime_hours_per_day=2.0,
        )



def test_crop_specific_salinity_sums_each_crop_leaching_volume():
    result = plan_daily_irrigation_from_salinity(
        sector_design=_sector_design(flow_lph=2000.0),
        crops_by_sector={
            "orchard": [
                {"name": "orange", "kc": 1.0, "area_m2": 100.0},
                {"name": "tomato", "kc": 1.0, "area_m2": 100.0},
            ]
        },
        et0_mm_day=5.0,
        irrigation_water_ec_ds_m=1.2,
        crop_max_soil_ec_ds_m_by_sector=None,
        available_runtime_hours_per_day=2.0,
        application_efficiency_percent=90.0,
        crop_specific_thresholds=True,
    )

    plans = result["leaching_by_sector"]["orchard"]["crop_plans"]
    orange = plans[0]["leaching_plan"]["application"]["gross_application_volume_l"]
    tomato = plans[1]["leaching_plan"]["application"]["gross_application_volume_l"]
    assert result["daily_irrigation_requirements_l"]["orchard"] == pytest.approx(
        orange + tomato
    )
    assert plans[0]["salinity_profile"]["target_root_zone_ece_ds_m"] == pytest.approx(2.3)
    assert plans[1]["salinity_profile"]["target_root_zone_ece_ds_m"] == pytest.approx(3.5)


def test_crop_specific_salinity_requires_documented_target_for_unknown_crop():
    with pytest.raises(ValueError, match="No built-in FAO ECe profile"):
        plan_daily_irrigation_from_salinity(
            sector_design=_sector_design(),
            crops_by_sector={
                "orchard": [{"name": "mango", "kc": 1.0, "area_m2": 100.0}]
            },
            et0_mm_day=5.0,
            irrigation_water_ec_ds_m=1.2,
            crop_max_soil_ec_ds_m_by_sector=None,
            available_runtime_hours_per_day=2.0,
            crop_specific_thresholds=True,
        )


def test_crop_specific_salinity_rejects_zero_custom_target_for_unknown_crop():
    with pytest.raises(ValueError, match="greater than zero"):
        plan_daily_irrigation_from_salinity(
            sector_design=_sector_design(),
            crops_by_sector={
                "orchard": [{
                    "name": "mango",
                    "kc": 1.0,
                    "area_m2": 100.0,
                    "target_ece_ds_m": 0.0,
                }]
            },
            et0_mm_day=5.0,
            irrigation_water_ec_ds_m=1.2,
            crop_max_soil_ec_ds_m_by_sector=None,
            available_runtime_hours_per_day=2.0,
            crop_specific_thresholds=True,
        )


def test_salinity_sensitivity_supports_crop_specific_thresholds():
    from irrigation.calculations import analyze_salinity_sensitivity

    result = analyze_salinity_sensitivity(
        sector_design=_sector_design(flow_lph=2000.0),
        crops_by_sector={
            "orchard": [
                {"name": "orange", "kc": 1.0, "area_m2": 100.0},
                {"name": "tomato", "kc": 1.0, "area_m2": 100.0},
            ]
        },
        et0_mm_day=5.0,
        irrigation_water_ec_scenarios_ds_m=[0.8, 1.2],
        crop_max_soil_ec_ds_m_by_sector=None,
        available_runtime_hours_per_day=2.0,
        crop_specific_thresholds=True,
    )

    low, high = result["scenarios"]
    assert low["plan"]["crop_specific_thresholds"] is True
    assert high["daily_irrigation_volume_l"] > low["daily_irrigation_volume_l"]
    assert high["plan"]["leaching_by_sector"]["orchard"]["summary"]["crop_count"] == 2


def test_soil_water_salinity_reconciliation_compares_daily_averages_without_combining_plans():
    from irrigation.calculations import compare_soil_water_and_salinity_plans

    soil_plan = {
        "sectors": [{
            "name": "orchard",
            "soil_water_trigger": {
                "irrigation": {
                    "gross_application_volume_l": 900.0,
                    "estimated_interval_days": 3.0,
                }
            },
            "estimated_runtime_hours": 1.5,
        }]
    }
    salinity_plan = {
        "schedule": {
            "sectors": [{
                "name": "orchard",
                "daily_water_requirement_l": 360.0,
                "runtime_hours": 0.6,
            }]
        }
    }

    result = compare_soil_water_and_salinity_plans(soil_plan, salinity_plan)

    sector = result["sectors"][0]
    assert sector["soil_water_average_daily_volume_l"] == pytest.approx(300.0)
    assert sector["salinity_daily_water_requirement_l"] == pytest.approx(360.0)
    assert sector["daily_volume_difference_l"] == pytest.approx(60.0)
    assert sector["daily_volume_difference_percent"] == pytest.approx(20.0)
    assert sector["soil_water_average_daily_runtime_hours"] == pytest.approx(0.5)
    assert sector["daily_runtime_difference_hours"] == pytest.approx(0.1)
    assert sector["status"] == "salinity_daily_demand_higher"
    assert result["summary"]["salinity_daily_demand_higher_count"] == 1
    assert "Do not add the two plan volumes." in result["interpretation"][3]


def test_soil_water_salinity_reconciliation_requires_matching_sectors():
    from irrigation.calculations import compare_soil_water_and_salinity_plans

    soil_plan = {"sectors": [{
        "name": "orchard",
        "soil_water_trigger": {"irrigation": {
            "gross_application_volume_l": 900.0,
            "estimated_interval_days": 3.0,
        }},
        "estimated_runtime_hours": 1.5,
    }]}
    salinity_plan = {"schedule": {"sectors": [{
        "name": "vegetables",
        "daily_water_requirement_l": 360.0,
        "runtime_hours": 0.6,
    }]}}

    with pytest.raises(ValueError, match="same sector names"):
        compare_soil_water_and_salinity_plans(soil_plan, salinity_plan)


def test_soil_water_salinity_reconciliation_reports_zero_reference_as_not_comparable():
    from irrigation.calculations import compare_soil_water_and_salinity_plans

    result = compare_soil_water_and_salinity_plans(
        {"sectors": [{
            "name": "orchard",
            "soil_water_trigger": {"irrigation": {
                "gross_application_volume_l": 0.0,
                "estimated_interval_days": 2.0,
            }},
            "estimated_runtime_hours": 0.0,
        }]},
        {"schedule": {"sectors": [{
            "name": "orchard",
            "daily_water_requirement_l": 100.0,
            "runtime_hours": 0.1,
        }]}},
    )

    assert result["sectors"][0]["status"] == "not_comparable_zero_soil_water_average"
    assert result["summary"]["not_comparable_count"] == 1

@pytest.mark.parametrize(
    ("sensor_decision", "sensor_gate_status", "expected"),
    [
        ("verify_sensor", "withheld_sensor_verification", "withheld_sensor_verification"),
        ("hold", "withheld_drainage_review", "withheld_drainage_review"),
        ("monitor", "monitoring_required", "monitoring_required"),
        ("not_supplied", "sensor_data_not_supplied", "sensor_data_not_supplied"),
    ],
)
def test_soil_water_salinity_reconciliation_keeps_operational_sensor_gate(
    sensor_decision, sensor_gate_status, expected
):
    from irrigation.calculations import compare_soil_water_and_salinity_plans

    result = compare_soil_water_and_salinity_plans(
        {"sectors": [{
            "name": "orchard",
            "soil_water_trigger": {"irrigation": {
                "gross_application_volume_l": 900.0,
                "estimated_interval_days": 3.0,
            }},
            "estimated_runtime_hours": 1.5,
        }]},
        {"schedule": {"sectors": [{
            "name": "orchard",
            "daily_water_requirement_l": 360.0,
            "runtime_hours": 0.6,
            "sensor_decision": sensor_decision,
            "sensor_gate_status": sensor_gate_status,
        }]}},
    )

    sector = result["sectors"][0]
    assert sector["operational_status"] == expected
    assert sector["sensor_decision"] == sensor_decision
    assert sector["sensor_gate_status"] == sensor_gate_status
    summary_key = {
        "withheld_sensor_verification": "withheld_sensor_verification_count",
        "withheld_drainage_review": "withheld_drainage_review_count",
        "monitoring_required": "monitoring_required_count",
        "sensor_data_not_supplied": "sensor_data_not_supplied_count",
    }[expected]
    assert result["summary"][summary_key] == 1
    # Reconciliation remains a diagnostic comparison, never an execution order.
    assert sector["daily_volume_difference_l"] == pytest.approx(60.0)
