import pytest

from irrigation.calculations import (
    EmitterPressureRange,
    design_irrigation_sectors,
)


def test_multiple_sectors_receive_independent_sequential_pump_analysis():
    base_sector = {
        "number_of_laterals": 2,
        "emitters_per_lateral": 2,
        "emitter_flow_lph": 4.0,
        "lateral_length_m": 10.0,
        "lateral_diameter_m": 0.016,
        "manifold_length_m": 5.0,
        "manifold_diameter_m": 0.032,
        "inlet_pressure_bar": 1.0,
        "hazen_williams_c": 150,
    }
    larger_sector = {**base_sector, "number_of_laterals": 3}

    result = design_irrigation_sectors(
        sectors=[
            {"name": "trees", "sector_parameters": base_sector},
            {"name": "vegetables", "sector_parameters": larger_sector},
        ],
        upstream_system_parameters={
            "flow_rates_m3_s": [0.0, 0.0001],
            "static_elevation_difference_m": 0.0,
            "upstream_pipe_length_m": 5.0,
            "upstream_pipe_diameter_m": 0.04,
            "hazen_williams_c": 150,
            "local_loss_coefficient": 1.0,
        },
        pump_data={
            "manufacturer": "Example",
            "model": "P-1",
            "pump_curve": [(0.0, 30.0), (0.0001, 5.0)],
            "efficiency_curve": [(0.0, 50.0), (0.0001, 60.0)],
        },
        pressure_range=EmitterPressureRange(
            0.5,
            3.0,
            manufacturer_name="Example Irrigation",
            emitter_model="E-16",
            datasheet_reference="datasheet-page-4",
            manufacturer_verified=True,
        ),
        motor_efficiency_percent=80.0,
        suction_parameters={
            "atmospheric_pressure_bar": 1.0,
            "vapor_pressure_bar": 0.03,
            "static_suction_head_m": -7.0,
            "suction_losses_m": 2.0,
            "required_npsh_m": 3.0,
        },
    )

    assert result["operation_mode"] == "sequential_independent_sector_analysis"
    assert result["sector_count"] == 2
    assert [item["name"] for item in result["sectors"]] == [
        "trees",
        "vegetables",
    ]
    flows = [
        item["analysis"]["design_duty"]["sector_design_flow_lph"]
        for item in result["sectors"]
    ]
    assert flows == pytest.approx([16.0, 24.0])
    assert result["summary"]["maximum_sector_design_flow_lph"] == pytest.approx(24.0)
    for sector in result["sectors"]:
        specification = sector["analysis"]["design_duty"][
            "manufacturer_pressure_specification"
        ]
        assert specification["status"] == "verified"
        assert specification["limits_confirmed_against_manufacturer_datasheet"] is True
    assert all(
        item["analysis"]["pump_system_analysis"]["pump_analysis"]["operating_point"]
        for item in result["sectors"]
    )
    assert all(
        item["analysis"]["npsh_analysis"]["meets_npsh_requirement"] is False
        for item in result["sectors"]
    )
    assert all(
        item["analysis"]["npsh_analysis"]["npsh_margin_m"] < 0
        for item in result["sectors"]
    )


def test_daily_schedule_calculates_sequential_runtime_and_capacity():
    from irrigation.calculations import schedule_irrigation_sectors

    design = {
        "sectors": [
            {"name": "trees", "analysis": {"design_duty": {
                "sector_design_flow_lph": 16.0,
                "operating_flow_matches_sector_design": True,
                "all_emitters_within_pressure_range": True,
            }, "npsh_analysis": {"meets_npsh_requirement": True},
                "pump_system_analysis": {"pump_analysis": {"power": {"electrical_input_power_w": 800.0}}}}},
            {"name": "vegetables", "analysis": {"design_duty": {
                "sector_design_flow_lph": 24.0,
                "operating_flow_matches_sector_design": False,
                "all_emitters_within_pressure_range": False,
            }, "npsh_analysis": {"meets_npsh_requirement": False},
                "pump_system_analysis": {"pump_analysis": {"power": {"electrical_input_power_w": 1200.0}}}}},
        ]
    }
    result = schedule_irrigation_sectors(
        sector_design=design,
        daily_water_requirements_l={"trees": 80.0, "vegetables": 120.0},
        available_runtime_hours_per_day=8.0,
    )

    assert result["operation_mode"] == "sequential_daily_irrigation_schedule"
    assert [item["runtime_hours"] for item in result["sectors"]] == pytest.approx([5.0, 5.0])
    assert result["summary"]["total_daily_water_requirement_l"] == pytest.approx(200.0)
    assert result["summary"]["total_runtime_hours"] == pytest.approx(10.0)
    assert result["summary"]["remaining_runtime_hours"] == pytest.approx(-2.0)
    assert result["summary"]["fits_available_runtime"] is False
    assert [item["hydraulic_status"] for item in result["sectors"]] == ["passed", "failed"]
    assert result["summary"]["hydraulically_passed_sectors"] == 1
    assert result["summary"]["hydraulically_failed_sectors"] == 1
    assert [item["daily_electrical_energy_kwh"] for item in result["sectors"]] == pytest.approx([4.0, 6.0])
    assert result["summary"]["daily_electrical_energy_kwh"] == pytest.approx(10.0)
    assert result["summary"]["electrical_energy_assessment_complete"] is True


def test_crop_water_planning_connects_sector_demand_to_daily_runtime():
    from irrigation.calculations import plan_daily_irrigation_from_crops

    design = {
        "sectors": [
            {"name": "trees", "analysis": {"design_duty": {"sector_design_flow_lph": 16.0}}},
            {"name": "vegetables", "analysis": {"design_duty": {"sector_design_flow_lph": 24.0}}},
        ]
    }

    result = plan_daily_irrigation_from_crops(
        sector_design=design,
        crops_by_sector={
            "trees": [{"name": "young_trees", "kc": 0.8, "area_m2": 10.0}],
            "vegetables": [{"name": "vegetables", "kc": 1.2, "area_m2": 10.0}],
        },
        et0_mm_day=5.0,
        application_efficiency_percent=80.0,
        available_runtime_hours_per_day=7.0,
    )

    assert result["daily_irrigation_requirements_l"] == pytest.approx({
        "trees": 50.0,
        "vegetables": 75.0,
    })
    assert [
        item["runtime_hours"] for item in result["schedule"]["sectors"]
    ] == pytest.approx([3.125, 3.125])
    assert result["schedule"]["summary"]["total_runtime_hours"] == pytest.approx(6.25)
    assert result["schedule"]["summary"]["fits_available_runtime"] is True


def test_soil_water_planning_links_trigger_and_sector_runtime():
    from irrigation.calculations import plan_irrigation_from_soil_water

    design = {
        "sectors": [
            {"name": "trees", "analysis": {"design_duty": {"sector_design_flow_lph": 1000.0}}},
            {"name": "vegetables", "analysis": {"design_duty": {"sector_design_flow_lph": 500.0}}},
        ]
    }
    common = {
        "field_capacity_vwc": 0.30,
        "wilting_point_vwc": 0.15,
        "root_depth_m": 0.40,
        "depletion_fraction": 0.50,
        "crop_et_mm_day": 4.0,
        "irrigated_area_m2": 100.0,
        "application_efficiency_percent": 80.0,
    }
    result = plan_irrigation_from_soil_water(
        sector_design=design,
        soil_water_by_sector={
            "trees": common,
            "vegetables": {**common, "root_depth_m": 0.30},
        },
        available_runtime_hours_per_day=8.0,
    )

    assert [item["estimated_runtime_hours"] for item in result["sectors"]] == pytest.approx([3.75, 5.625])
    assert result["summary"]["total_sequential_runtime_hours"] == pytest.approx(9.375)
    assert result["summary"]["fits_available_runtime"] is False
    assert result["summary"]["shortest_estimated_irrigation_interval_days"] == pytest.approx(5.625)


def test_irrigation_calendar_expands_intervals_and_flags_daily_overload():
    from irrigation.calculations import build_irrigation_calendar

    plan = {
        "sectors": [
            {
                "name": "trees",
                "soil_water_trigger": {"irrigation": {"estimated_interval_days": 2.5}},
                "estimated_runtime_hours": 3.0,
            },
            {
                "name": "vegetables",
                "soil_water_trigger": {"irrigation": {"estimated_interval_days": 2.0}},
                "estimated_runtime_hours": 2.5,
            },
        ]
    }
    result = build_irrigation_calendar(
        soil_water_plan=plan,
        planning_horizon_days=7,
        available_runtime_hours_per_day=4.0,
    )

    assert [day["day"] for day in result["calendar"] if day["sectors"]] == [2, 3, 4, 5, 6]
    assert result["calendar"][1]["total_runtime_hours"] == pytest.approx(2.5)
    assert result["calendar"][2]["total_runtime_hours"] == pytest.approx(3.0)
    assert result["summary"]["total_irrigation_events"] == 5
    assert result["summary"]["overloaded_days"] == []
    assert result["summary"]["all_days_fit_available_runtime"] is True


def test_irrigation_calendar_advances_sector_phase_to_stagger_events():
    from irrigation.calculations import build_irrigation_calendar

    plan = {
        "sectors": [
            {
                "name": "trees",
                "soil_water_trigger": {"irrigation": {"estimated_interval_days": 2.5}},
                "estimated_runtime_hours": 2.0,
            },
            {
                "name": "vegetables",
                "soil_water_trigger": {"irrigation": {"estimated_interval_days": 2.0}},
                "estimated_runtime_hours": 2.0,
            },
        ]
    }

    result = build_irrigation_calendar(
        soil_water_plan=plan,
        planning_horizon_days=5,
        available_runtime_hours_per_day=2.5,
        first_irrigation_day_by_sector={"trees": 1},
    )

    scheduled = {
        sector["name"]: [
            day["day"]
            for day in result["calendar"]
            if any(event["name"] == sector["name"] for event in day["sectors"])
        ]
        for sector in plan["sectors"]
    }
    assert scheduled == {"trees": [1, 3], "vegetables": [2, 4]}
    assert result["first_irrigation_day_by_sector"] == {
        "trees": 1,
        "vegetables": 2,
    }
    assert result["summary"]["all_days_fit_available_runtime"] is True


def test_irrigation_calendar_rejects_late_or_unknown_phase_overrides():
    from irrigation.calculations import build_irrigation_calendar

    plan = {
        "sectors": [{
            "name": "trees",
            "soil_water_trigger": {"irrigation": {"estimated_interval_days": 2.5}},
            "estimated_runtime_hours": 1.0,
        }]
    }
    arguments = {
        "soil_water_plan": plan,
        "planning_horizon_days": 5,
        "available_runtime_hours_per_day": 4.0,
    }

    with pytest.raises(ValueError, match="later scheduling is not allowed"):
        build_irrigation_calendar(
            **arguments,
            first_irrigation_day_by_sector={"trees": 4},
        )
    with pytest.raises(ValueError, match="unknown sectors"):
        build_irrigation_calendar(
            **arguments,
            first_irrigation_day_by_sector={"unknown": 1},
        )


def test_irrigation_calendar_sensor_monitor_skips_only_first_event_without_resetting_cycle():
    from irrigation.calculations import build_irrigation_calendar

    plan = {
        "sectors": [
            {
                "name": "trees",
                "soil_water_trigger": {"irrigation": {"estimated_interval_days": 2.5}},
                "estimated_runtime_hours": 1.5,
            },
            {
                "name": "vegetables",
                "soil_water_trigger": {"irrigation": {"estimated_interval_days": 2.0}},
                "estimated_runtime_hours": 1.0,
            },
        ]
    }

    result = build_irrigation_calendar(
        soil_water_plan=plan,
        planning_horizon_days=7,
        available_runtime_hours_per_day=4.0,
        sensor_based_sector_decisions={"trees": "monitor", "vegetables": "irrigate"},
    )

    tree_days = [
        day["day"]
        for day in result["calendar"]
        if any(event["name"] == "trees" for event in day["sectors"])
    ]
    assert tree_days == [5]
    assert result["summary"]["total_irrigation_events"] == 4
    assert result["summary"]["initial_events_skipped_by_sensor_decision"] == 1
    assert result["sensor_based_sector_decisions"]["trees"] == "monitor"


def test_irrigation_calendar_rejects_invalid_sensor_decisions_and_unknown_sectors():
    from irrigation.calculations import build_irrigation_calendar

    plan = {
        "sectors": [{
            "name": "trees",
            "soil_water_trigger": {"irrigation": {"estimated_interval_days": 2.5}},
            "estimated_runtime_hours": 1.0,
        }]
    }
    arguments = {
        "soil_water_plan": plan,
        "planning_horizon_days": 5,
        "available_runtime_hours_per_day": 4.0,
    }

    with pytest.raises(ValueError, match="must be 'irrigate'.*'verify_sensor'.*'hold'"):
        build_irrigation_calendar(
            **arguments,
            sensor_based_sector_decisions={"trees": "pause"},
        )
    with pytest.raises(ValueError, match="unknown sectors"):
        build_irrigation_calendar(
            **arguments,
            sensor_based_sector_decisions={"unknown": "monitor"},
        )


def test_irrigation_calendar_withholds_all_events_for_sensor_verification_or_drainage_hold():
    from irrigation.calculations import build_irrigation_calendar

    plan = {
        "sectors": [
            {
                "name": "dry_trees",
                "soil_water_trigger": {"irrigation": {"estimated_interval_days": 2.0}},
                "estimated_runtime_hours": 1.0,
            },
            {
                "name": "wet_trees",
                "soil_water_trigger": {"irrigation": {"estimated_interval_days": 2.0}},
                "estimated_runtime_hours": 1.0,
            },
            {
                "name": "vegetables",
                "soil_water_trigger": {"irrigation": {"estimated_interval_days": 2.0}},
                "estimated_runtime_hours": 1.0,
            },
        ]
    }

    result = build_irrigation_calendar(
        soil_water_plan=plan,
        planning_horizon_days=6,
        available_runtime_hours_per_day=4.0,
        sensor_based_sector_decisions={
            "dry_trees": "verify_sensor",
            "wet_trees": "hold",
            "vegetables": "irrigate",
        },
    )

    scheduled_names = {
        event["name"]
        for day in result["calendar"]
        for event in day["sectors"]
    }
    assert scheduled_names == {"vegetables"}
    assert result["summary"]["sectors_withheld_by_sensor_decision"] == 2
    assert result["sensor_based_sector_decisions"]["dry_trees"] == "verify_sensor"
    assert result["sensor_based_sector_decisions"]["wet_trees"] == "hold"
    assert any(
        "fixed for the planning horizon" in limitation
        for limitation in result["limitations"]
    )



@pytest.mark.parametrize("mapping", [{1: 1}, {"": 1}, {"   ": 1}])
def test_irrigation_calendar_rejects_invalid_sector_names_in_phase_mapping(mapping):
    from irrigation.calculations import build_irrigation_calendar

    with pytest.raises(ValueError, match="First irrigation day mapping keys"):
        build_irrigation_calendar(
            soil_water_plan={
                "sectors": [{
                    "name": "trees",
                    "soil_water_trigger": {"irrigation": {"estimated_interval_days": 2.0}},
                    "estimated_runtime_hours": 1.0,
                }]
            },
            planning_horizon_days=4,
            available_runtime_hours_per_day=4.0,
            first_irrigation_day_by_sector=mapping,
        )


@pytest.mark.parametrize("mapping", [{1: "monitor"}, {"": "monitor"}, {"   ": "monitor"}])
def test_irrigation_calendar_rejects_invalid_sector_names_in_sensor_mapping(mapping):
    from irrigation.calculations import build_irrigation_calendar

    with pytest.raises(ValueError, match="Sensor-based decision mapping keys"):
        build_irrigation_calendar(
            soil_water_plan={
                "sectors": [{
                    "name": "trees",
                    "soil_water_trigger": {"irrigation": {"estimated_interval_days": 2.0}},
                    "estimated_runtime_hours": 1.0,
                }]
            },
            planning_horizon_days=4,
            available_runtime_hours_per_day=4.0,
            sensor_based_sector_decisions=mapping,
        )


def test_integrated_decision_summary_reports_sensor_actions_per_sector():
    from irrigation.calculations import build_irrigation_decision_summary

    design = {
        "summary": {
            "sectors_meeting_flow_match": 2,
            "sectors_with_all_emitters_in_pressure_range": 2,
        },
        "sectors": [
            {
                "name": "wet_orchard",
                "analysis": {
                    "design_duty": {
                        "sector_design_flow_lph": 900.0,
                        "operating_flow_m3_s": 0.00025,
                        "flow_difference_percent": 0.0,
                        "operating_flow_matches_sector_design": True,
                        "all_emitters_within_pressure_range": True,
                    },
                    "npsh_analysis": {"meets_npsh_requirement": True},
                },
            },
            {
                "name": "young_trees",
                "analysis": {
                    "design_duty": {
                        "sector_design_flow_lph": 600.0,
                        "operating_flow_m3_s": 0.00016,
                        "flow_difference_percent": 0.0,
                        "operating_flow_matches_sector_design": True,
                        "all_emitters_within_pressure_range": True,
                    },
                    "npsh_analysis": {"meets_npsh_requirement": True},
                },
            },
        ],
    }
    plan = {
        "summary": {"fits_available_runtime": True},
        "sectors": [
            {"name": "wet_orchard", "estimated_runtime_hours": 1.0,
             "soil_water_trigger": {"irrigation": {
                 "gross_application_volume_l": 900.0,
                 "estimated_interval_days": 2.0,
             }}},
            {"name": "young_trees", "estimated_runtime_hours": 1.5,
             "soil_water_trigger": {"irrigation": {
                 "gross_application_volume_l": 600.0,
                 "estimated_interval_days": 3.0,
             }}},
        ],
    }
    calendar = {
        "calendar": [{"day": 3, "sectors": [{"name": "young_trees"}]}],
        "sensor_based_sector_decisions": {
            "wet_orchard": "hold",
            "young_trees": "monitor",
        },
        "summary": {
            "total_irrigation_events": 1,
            "initial_events_skipped_by_sensor_decision": 1,
            "overloaded_days": [],
            "all_days_fit_available_runtime": True,
        },
    }

    result = build_irrigation_decision_summary(design, plan, calendar)

    assert result["initial_events_skipped_by_sensor_decision"] == 1
    assert result["sectors_withheld_by_sensor_decision"] == 1
    assert result["sectors_monitoring_by_sensor_decision"] == 1
    assert result["sectors"][0]["sensor_decision"] == "hold"
    assert result["sectors"][0]["irrigation_withheld_by_sensor"] is True
    assert result["sectors"][0]["scheduled_irrigation_days"] == []
    assert result["sectors"][1]["sensor_decision"] == "monitor"
    assert result["sectors"][1]["irrigation_withheld_by_sensor"] is False
    assert result["sectors"][1]["scheduled_irrigation_days"] == [3]
    assert any("on hold" in warning for warning in result["warnings"])
    assert any("monitoring" in warning for warning in result["warnings"])


def test_integrated_decision_summary_rejects_invalid_sensor_decision_mapping():
    from irrigation.calculations import build_irrigation_decision_summary

    with pytest.raises(ValueError, match="sensor decisions must be a sector mapping"):
        build_irrigation_decision_summary(
            {"sectors": [{}]},
            {"sectors": [{}]},
            {"calendar": [], "sensor_based_sector_decisions": []},
        )


@pytest.mark.parametrize(
    "mapping, message",
    [
        ({"trees": "pause"}, "must be 'irrigate'.*'verify_sensor'.*'hold'"),
        ({"unknown": "hold"}, "contain unknown sectors"),
        ({1: "hold"}, "keys must be non-empty sector names"),
    ],
)
def test_integrated_decision_summary_validates_sensor_decision_mapping(mapping, message):
    from irrigation.calculations import build_irrigation_decision_summary

    design = {
        "summary": {},
        "sectors": [{
            "name": "trees",
            "analysis": {
                "design_duty": {},
                "npsh_analysis": None,
            },
        }],
    }
    plan = {
        "summary": {},
        "sectors": [{
            "name": "trees",
            "estimated_runtime_hours": 1.0,
            "soil_water_trigger": {"irrigation": {}},
        }],
    }
    calendar = {"calendar": [], "sensor_based_sector_decisions": mapping}

    with pytest.raises(ValueError, match=message):
        build_irrigation_decision_summary(design, plan, calendar)


def test_irrigation_calendar_does_not_count_monitor_when_no_event_is_due_in_horizon():
    from irrigation.calculations import build_irrigation_calendar

    result = build_irrigation_calendar(
        soil_water_plan={
            "sectors": [{
                "name": "trees",
                "soil_water_trigger": {"irrigation": {"estimated_interval_days": 10.0}},
                "estimated_runtime_hours": 1.0,
            }]
        },
        planning_horizon_days=5,
        available_runtime_hours_per_day=4.0,
        sensor_based_sector_decisions={"trees": "monitor"},
    )

    assert result["summary"]["total_irrigation_events"] == 0
    assert result["summary"]["initial_events_skipped_by_sensor_decision"] == 0


def test_monitor_skip_preserves_advanced_calendar_phase():
    from irrigation.calculations import build_irrigation_calendar

    result = build_irrigation_calendar(
        soil_water_plan={
            "sectors": [{
                "name": "trees",
                "soil_water_trigger": {"irrigation": {"estimated_interval_days": 2.5}},
                "estimated_runtime_hours": 1.0,
            }]
        },
        planning_horizon_days=7,
        available_runtime_hours_per_day=4.0,
        first_irrigation_day_by_sector={"trees": 1},
        sensor_based_sector_decisions={"trees": "monitor"},
    )

    tree_days = [
        day["day"]
        for day in result["calendar"]
        if any(event["name"] == "trees" for event in day["sectors"])
    ]
    assert tree_days == [3, 6]
    assert result["summary"]["initial_events_skipped_by_sensor_decision"] == 1


def test_non_compensating_sector_flow_drives_integrated_pump_duty():
    from irrigation.calculations import EmitterPressureRange

    sector_parameters = {
        "number_of_laterals": 2,
        "emitters_per_lateral": 4,
        "emitter_flow_lph": 4.0,
        "lateral_length_m": 20.0,
        "lateral_diameter_m": 0.016,
        "manifold_length_m": 10.0,
        "manifold_diameter_m": 0.032,
        "inlet_pressure_bar": 1.5,
        "hazen_williams_c": 150,
        "emitter_type": "non_compensating",
        "reference_emitter_flow_lph": 4.0,
        "reference_emitter_pressure_bar": 1.0,
        "discharge_exponent": 0.5,
    }
    result = design_irrigation_sectors(
        sectors=[{"name": "trees", "sector_parameters": sector_parameters}],
        upstream_system_parameters={
            "flow_rates_m3_s": [0.0, 0.0002],
            "static_elevation_difference_m": 0.0,
            "upstream_pipe_length_m": 5.0,
            "upstream_pipe_diameter_m": 0.04,
            "hazen_williams_c": 150,
            "local_loss_coefficient": 1.0,
        },
        pump_data={
            "manufacturer": "Example",
            "model": "P-1",
            "pump_curve": [(0.0, 30.0), (0.0002, 5.0)],
            "efficiency_curve": [(0.0, 50.0), (0.0002, 60.0)],
        },
        pressure_range=EmitterPressureRange(0.5, 3.0),
        motor_efficiency_percent=80.0,
    )

    sector = result["sectors"][0]["analysis"]["sector_analysis"]
    duty = result["sectors"][0]["analysis"]["design_duty"]
    assert sector["emitter_type"] == "non_compensating"
    assert duty["sector_design_flow_lph"] == pytest.approx(
        sector["total_flow_lph"]
    )
    assert duty["sector_design_flow_m3_s"] == pytest.approx(
        sector["total_flow_lph"] / 3_600_000.0
    )
    assert result["sectors"][0]["analysis"]["pump_system_analysis"][
        "pump_analysis"
    ]["operating_point"]
