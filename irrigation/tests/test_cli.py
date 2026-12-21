import pytest

from irrigation import __main__ as irrigation_cli


def test_cli_passes_optional_suction_parameters_to_design(monkeypatch):
    suction = {
        "atmospheric_pressure_bar": 1.0,
        "vapor_pressure_bar": 0.03,
        "static_suction_head_m": 2.0,
        "suction_losses_m": 0.5,
    }
    captured = {}

    def fake_design(**kwargs):
        captured.update(kwargs)
        return {"npsh_analysis": {"available_npsh_m": 10.0}}

    monkeypatch.setattr(
        irrigation_cli,
        "design_drip_irrigation_system",
        fake_design,
    )
    result = irrigation_cli._run_design({
        "sector_parameters": {},
        "pressure_range": {
            "minimum_bar": 1.0,
            "maximum_bar": 4.0,
        },
        "upstream_system_parameters": {},
        "pump_data": {},
        "suction_parameters": suction,
    })

    assert captured["suction_parameters"] == suction
    assert result["npsh_analysis"]["available_npsh_m"] == 10.0


def test_flush_cli_returns_flushing_estimate(monkeypatch, capsys):
    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {
            "internal_diameter_m": 0.016,
            "lateral_length_m": 50.0,
            "flushing_velocity_m_s": 0.3,
            "number_of_laterals": 2,
            "pipe_volume_exchanges": 2.0,
        },
    )

    assert irrigation_cli.main(["flush", "input.json"]) == 0
    output = capsys.readouterr().out
    assert '"total_flushing_water_volume_l"' in output
    assert '"sequential_runtime_minutes"' in output



def test_crop_water_cli_returns_daily_crop_demand(monkeypatch, capsys):
    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {
            "crops": [
                {"name": "trees", "kc": 0.8, "area_m2": 100.0},
            ],
            "et0_mm_day": 5.0,
            "application_efficiency_percent": 80.0,
        },
    )

    assert irrigation_cli.main(["crop-water", "crops.json"]) == 0
    output = capsys.readouterr().out
    assert '"net_crop_water_requirement_l_day": 400.0' in output
    assert '"gross_irrigation_requirement_l_day": 500.0' in output


def test_filter_loss_cli_reports_series_pressure_loss(monkeypatch, capsys):
    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {
            "flow_lph": 2000.0,
            "components": [
                {
                    "name": "screen filter",
                    "rated_flow_lph": 3000.0,
                    "reference_head_loss_m": 1.5,
                    "exponent": 2.0,
                },
                {
                    "name": "media filter",
                    "rated_flow_lph": 3000.0,
                    "reference_head_loss_m": 2.0,
                    "exponent": 2.0,
                },
            ],
        },
    )

    assert irrigation_cli.main(["filter-loss", "filters.json"]) == 0
    output = capsys.readouterr().out
    assert '"total_head_loss_m": 1.5555555555555554' in output
    assert '"component_count": 2' in output



def test_crop_plan_cli_builds_sector_water_and_runtime_report(monkeypatch, capsys):
    captured = {}

    def fake_plan(**kwargs):
        captured.update(kwargs)
        return {
            "daily_irrigation_requirements_l": {"trees": 500.0},
            "schedule": {"summary": {"fits_available_runtime": True}},
        }

    monkeypatch.setattr(irrigation_cli, "plan_daily_irrigation_from_crops", fake_plan)
    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {
            "sector_design": {"sectors": [{"name": "trees"}]},
            "crops_by_sector": {"trees": [{"name": "orchard", "kc": 0.8, "area_m2": 100.0}]},
            "et0_mm_day": 5.0,
            "available_runtime_hours_per_day": 8.0,
            "application_efficiency_percent": 80.0,
        },
    )

    assert irrigation_cli.main(["crop-plan", "plan.json"]) == 0
    assert captured["et0_mm_day"] == 5.0
    output = capsys.readouterr().out
    assert '"daily_irrigation_requirements_l"' in output
    assert '"fits_available_runtime": true' in output


def test_pipe_decision_cli_passes_integrated_inputs_and_reports_recommendation(monkeypatch, capsys):
    captured = {}

    def fake_decision(**kwargs):
        captured.update(kwargs)
        return {
            "recommendation": {
                "pipe_diameter_m": 0.04,
                "status": "recommended",
            },
            "missing_or_unverified_inputs": [],
        }

    monkeypatch.setattr(
        irrigation_cli,
        "analyze_pipe_diameter_decision",
        fake_decision,
    )
    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {
            "pump_data": {"manufacturer": "Example"},
            "system_curve_parameters": {"upstream_pipe_length_m": 100.0},
            "pipe_diameters_m": [0.032, 0.04],
            "pipe_costs_tnd_per_m": [
                {"diameter_m": 0.032, "cost_tnd_per_m": 2.0},
                {"diameter_m": 0.04, "cost_tnd_per_m": 3.0},
            ],
            "electricity_cost_tnd_per_kwh": 0.2,
            "operating_hours_per_day": 4.0,
            "operating_days_per_year": 300,
            "analysis_period_years": 10,
            "motor_efficiency_percent": 80.0,
            "discount_rate_percent": 5.0,
        },
    )

    assert irrigation_cli.main(["pipe-decision", "pipes.json"]) == 0
    assert captured["pipe_diameters_m"] == [0.032, 0.04]
    assert captured["analysis_period_years"] == 10
    output = capsys.readouterr().out
    assert '"status": "recommended"' in output
    assert '"pipe_diameter_m": 0.04' in output


def test_pipe_report_cli_renders_technical_report(monkeypatch, capsys):
    source = {
        "recommendation": {"status": "recommended"},
        "hydraulic_and_economic_comparison": {"scenarios": []},
        "life_cycle_analysis": {"scenarios": []},
    }
    captured = {}

    def fake_report(payload, language='ar'):
        captured["payload"] = payload
        captured["language"] = language
        return {
            "title": "Pipe Diameter Technical Decision Report",
            "markdown": "# Pipe decision",
            "json": '{"title": "Pipe decision"}',
        }

    monkeypatch.setattr(irrigation_cli, "build_pipe_diameter_report", fake_report)
    monkeypatch.setattr(irrigation_cli, "_load_payload", lambda source_path: source)

    assert irrigation_cli.main(["pipe-report", "decision.json", "--language", "fr"]) == 0
    assert captured["payload"] is source
    assert captured["language"] == "fr"
    output = capsys.readouterr().out
    assert '"markdown": "# Pipe decision"' in output
    assert '"json": "{\\"title\\": \\"Pipe decision\\"}"' in output



def test_soil_water_plan_cli_returns_trigger_plan_and_calendar(monkeypatch, capsys):
    captured = {}

    def fake_plan(**kwargs):
        captured["plan"] = kwargs
        return {
            "sectors": [{
                "name": "trees",
                "soil_water_trigger": {"irrigation": {"estimated_interval_days": 2.0}},
                "estimated_runtime_hours": 1.5,
            }]
        }

    def fake_calendar(**kwargs):
        captured["calendar"] = kwargs
        return {"summary": {"total_irrigation_events": 3}}

    monkeypatch.setattr(irrigation_cli, "plan_irrigation_from_soil_water", fake_plan)
    monkeypatch.setattr(irrigation_cli, "build_irrigation_calendar", fake_calendar)
    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {
            "sector_design": {"sectors": []},
            "soil_water_by_sector": {"trees": {"root_depth_m": 0.4}},
            "available_runtime_hours_per_day": 6.0,
            "planning_horizon_days": 5,
            "first_irrigation_day_by_sector": {"trees": 1},
        },
    )

    assert irrigation_cli.main(["soil-water-plan", "soil_plan.json"]) == 0
    assert captured["plan"]["available_runtime_hours_per_day"] == 6.0
    assert captured["calendar"]["planning_horizon_days"] == 5
    assert captured["calendar"]["first_irrigation_day_by_sector"] == {"trees": 1}
    output = capsys.readouterr().out
    assert '"soil_water_plan"' in output
    assert '"irrigation_calendar"' in output
    assert '"total_irrigation_events": 3' in output



def test_complete_plan_cli_connects_hydraulic_design_soil_water_and_calendar(monkeypatch, capsys):
    captured = {}

    def fake_design(payload):
        captured["design_payload"] = payload
        return {"sectors": [{"name": "trees", "analysis": {"design_duty": {
            "sector_design_flow_lph": 900.0
        }}}]}

    def fake_soil_plan(**kwargs):
        captured["soil_plan"] = kwargs
        return {"sectors": [{"name": "trees", "estimated_runtime_hours": 2.0}]}

    def fake_calendar(**kwargs):
        captured["calendar"] = kwargs
        return {
            "calendar": [],
            "summary": {
                "total_irrigation_events": 4,
                "overloaded_days": [],
                "all_days_fit_available_runtime": True,
            },
        }

    monkeypatch.setattr(irrigation_cli, "_run_sector_design", fake_design)
    monkeypatch.setattr(irrigation_cli, "plan_irrigation_from_soil_water", fake_soil_plan)
    monkeypatch.setattr(irrigation_cli, "build_irrigation_calendar", fake_calendar)
    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {
            "sectors": [{"name": "trees", "sector_parameters": {}}],
            "upstream_system_parameters": {},
            "pump_data": {},
            "pressure_range": {"minimum_bar": 1.0, "maximum_bar": 3.0},
            "soil_water_by_sector": {"trees": {"root_depth_m": 0.4}},
            "available_runtime_hours_per_day": 6.0,
            "planning_horizon_days": 14,
            "first_irrigation_day_by_sector": {"trees": 1},
            "motor_efficiency_percent": 80.0,
        },
    )

    assert irrigation_cli.main(["complete-plan", "complete.json"]) == 0
    assert captured["design_payload"]["motor_efficiency_percent"] == 80.0
    assert captured["soil_plan"]["sector_design"]["sectors"][0]["analysis"]["design_duty"]["sector_design_flow_lph"] == 900.0
    assert captured["calendar"]["planning_horizon_days"] == 14
    assert captured["calendar"]["first_irrigation_day_by_sector"] == {"trees": 1}
    output = capsys.readouterr().out
    assert '"sector_design"' in output
    assert '"soil_water_plan"' in output
    assert '"irrigation_calendar"' in output



def test_complete_plan_cli_includes_integrated_decision_summary(monkeypatch, capsys):
    def fake_design(payload):
        return {
            "summary": {
                "sectors_meeting_flow_match": 1,
                "sectors_with_all_emitters_in_pressure_range": 1,
            },
            "sectors": [{
                "name": "trees",
                "analysis": {
                    "design_duty": {
                        "sector_design_flow_lph": 900.0,
                        "sector_design_flow_m3_s": 0.00025,
                        "operating_flow_m3_s": 0.00025,
                        "flow_difference_percent": 0.0,
                        "operating_flow_matches_sector_design": True,
                        "all_emitters_within_pressure_range": True,
                    },
                    "npsh_analysis": None,
                },
            }],
        }

    network_parameters = {
        "network_parameters": {"root_node_id": "source"},
        "sector_name": "trees",
    }
    def fake_network_pump(**kwargs):
        assert kwargs == {
            "network_parameters": {"root_node_id": "source"},
            "pump_data": {},
            "motor_efficiency_percent": 80.0,
        }
        return {
            "operating_point_assessment": {
                "status": "failed",
                "checks": {
                    "minimum_node_pressure": {"status": "failed"},
                    "npsh_adequacy": {"status": "not_assessed"},
                },
                "failed_checks": ["minimum_node_pressure"],
                "not_assessed_checks": ["npsh_adequacy"],
            },
            "operating_point_hydraulics": {
                "flow_m3_s": 0.00025,
                "pump_head_m": 22.0,
            },
            "npsh_analysis": None,
        }

    monkeypatch.setattr(
        irrigation_cli,
        "analyze_branched_network_pump_operation",
        fake_network_pump,
    )
    monkeypatch.setattr(irrigation_cli, "_run_sector_design", fake_design)
    monkeypatch.setattr(
        irrigation_cli,
        "plan_irrigation_from_soil_water",
        lambda **kwargs: {
            "summary": {
                "fits_available_runtime": True,
                "total_sequential_runtime_hours": 2.0,
                "shortest_estimated_irrigation_interval_days": 3.0,
                "longest_estimated_irrigation_interval_days": 3.0,
            },
            "sectors": [{
                "name": "trees",
                "estimated_runtime_hours": 2.0,
                "soil_water_trigger": {"irrigation": {
                    "gross_application_volume_l": 1800.0,
                    "estimated_interval_days": 3.0,
                }},
            }],
        },
    )
    def fake_calendar(**kwargs):
        return {
            "calendar": [],
            "sensor_based_sector_decisions": kwargs["sensor_based_sector_decisions"],
            "summary": {
                "total_irrigation_events": 0,
                "overloaded_days": [],
                "all_days_fit_available_runtime": True,
            },
        }

    monkeypatch.setattr(
        irrigation_cli,
        "build_irrigation_calendar",
        fake_calendar,
    )
    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {
            "sectors": [{"name": "trees", "sector_parameters": {}}],
            "upstream_system_parameters": {},
            "pump_data": {},
            "motor_efficiency_percent": 80.0,
            "pressure_range": {"minimum_bar": 1.0, "maximum_bar": 3.0},
            "soil_water_by_sector": {"trees": {}},
            "available_runtime_hours_per_day": 6.0,
            "planning_horizon_days": 14,
            "sensor_based_sector_decisions": {"trees": "hold"},
            "network_pump_parameters": network_parameters,
        },
    )

    assert irrigation_cli.main(["complete-plan", "complete.json"]) == 0
    output = capsys.readouterr().out
    assert '"decision_summary"' in output
    assert '"overall_hydraulic_status": "failed"' in output
    assert "Branched network or pump operating-point assessment failed." in output
    assert '"scheduled_irrigation_days": []' in output
    assert '"sensor_decision": "hold"' in output
    assert '"irrigation_withheld_by_sensor": true' in output
    assert '"sectors_withheld_by_sensor_decision": 1' in output
    assert '"network_pump_analysis"' in output
    assert '"network_pump_assessment"' in output
    assert '"operating_flow_m3_s": 0.00025' in output
    assert '"selected_sector_flow_match"' in output
    assert '"flow_difference_percent": 0.0' in output



def test_branched_network_cli_returns_node_pressures_and_sector_supply(monkeypatch, capsys):
    captured = {}

    def fake_network(**kwargs):
        captured.update(kwargs)
        return {
            "total_network_demand_lph": 1000.0,
            "nodes": [{"node_id": "sector_a", "pressure_bar": 1.8}],
            "sector_supply_assessment": {"all_sectors_compliant": True},
        }

    monkeypatch.setattr(irrigation_cli, "analyze_branched_pipe_network", fake_network)
    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {
            "nodes": [{"id": "source"}, {"id": "sector_a", "demand_lph": 1000.0}],
            "pipes": [{"id": "main", "from_node": "source", "to_node": "sector_a", "length_m": 30.0, "diameter_m": 0.04}],
            "root_node_id": "source",
            "root_pressure_bar": 2.5,
            "minimum_node_pressure_bar": 1.0,
        },
    )

    assert irrigation_cli.main(["network", "network.json"]) == 0
    assert captured["root_node_id"] == "source"
    assert captured["minimum_node_pressure_bar"] == 1.0
    output = capsys.readouterr().out
    assert '"total_network_demand_lph": 1000.0' in output
    assert '"all_sectors_compliant": true' in output



def test_salinity_plan_cli_returns_leaching_adjusted_sector_schedule(monkeypatch, capsys):
    captured = {}

    def fake_plan(**kwargs):
        captured.update(kwargs)
        return {
            "daily_irrigation_requirements_l": {"orchard": 694.44},
            "schedule": {"summary": {"fits_available_runtime": True}},
        }

    monkeypatch.setattr(
        irrigation_cli, "plan_daily_irrigation_from_salinity", fake_plan
    )
    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {
            "sector_design": {"sectors": [{"name": "orchard"}]},
            "crops_by_sector": {"orchard": [{"name": "trees", "kc": 1.0, "area_m2": 100.0}]},
            "et0_mm_day": 5.0,
            "irrigation_water_ec_ds_m": 1.2,
            "crop_max_soil_ec_ds_m_by_sector": {"orchard": 3.0},
            "available_runtime_hours_per_day": 8.0,
        },
    )

    assert irrigation_cli.main(["salinity-plan", "salinity.json"]) == 0
    assert captured["irrigation_water_ec_ds_m"] == 1.2
    output = capsys.readouterr().out
    assert '"daily_irrigation_requirements_l"' in output
    assert '"fits_available_runtime": true' in output



def test_water_quality_cli_reports_ecw_sar_and_separate_hazards(monkeypatch, capsys):
    captured = {}

    def fake_assessment(**kwargs):
        captured.update(kwargs)
        return {
            "ecw_ds_m_at_25_c": 0.1,
            "salinity_restriction": "none",
            "sar": 0.7071067811865475,
            "infiltration_restriction": "severe",
        }

    monkeypatch.setattr(
        irrigation_cli, "calculate_irrigation_water_quality", fake_assessment
    )
    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {
            "ecw_ds_m": 0.1,
            "sodium_meq_l": 1.0,
            "calcium_meq_l": 2.0,
            "magnesium_meq_l": 2.0,
        },
    )

    assert irrigation_cli.main(["water-quality", "water.json"]) == 0
    assert captured == {
        "ecw_ds_m": 0.1,
        "sodium_meq_l": 1.0,
        "calcium_meq_l": 2.0,
        "magnesium_meq_l": 2.0,
    }
    output = capsys.readouterr().out
    assert '"sar": 0.7071067811865475' in output
    assert '"infiltration_restriction": "severe"' in output
    assert '"salinity_restriction": "none"' in output


def test_water_quality_cli_rejects_unknown_fields():
    with pytest.raises(ValueError, match="Unknown water-quality fields"):
        irrigation_cli._run_water_quality({"ecw_ds_m": 0.5, "sar": 2.0})



def test_water_quality_cli_passes_specific_ion_inputs(monkeypatch, capsys):
    captured = {}

    def fake_assessment(**kwargs):
        captured.update(kwargs)
        return {"specific_ion_toxicity": {"irrigation_method": "sprinkler"}}

    monkeypatch.setattr(
        irrigation_cli, "calculate_irrigation_water_quality", fake_assessment
    )
    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {
            "ecw_ds_m": 0.5,
            "sodium_meq_l": 3.5,
            "chloride_meq_l": 2.5,
            "boron_mg_l": 0.4,
            "irrigation_method": "sprinkler",
        },
    )

    assert irrigation_cli.main(["water-quality", "water.json"]) == 0
    assert captured == {
        "ecw_ds_m": 0.5,
        "sodium_meq_l": 3.5,
        "chloride_meq_l": 2.5,
        "boron_mg_l": 0.4,
        "irrigation_method": "sprinkler",
    }
    assert '"irrigation_method": "sprinkler"' in capsys.readouterr().out


def test_crop_salinity_plan_cli_dispatches_payload(monkeypatch, capsys):
    captured = {}

    def fake_plan(**kwargs):
        captured.update(kwargs)
        return {"crops": [{"name": "orange"}]}

    monkeypatch.setattr(
        irrigation_cli, "calculate_crop_specific_drip_leaching_plan", fake_plan
    )
    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {
            "ecw_ds_m": 1.0,
            "crops": [{"name": "orange"}],
            "target_yield_percent": 90,
        },
    )
    assert irrigation_cli.main(["crop-salinity-plan", "crops.json"]) == 0
    assert captured == {
        "ecw_ds_m": 1.0,
        "crops": [{"name": "orange"}],
        "target_yield_percent": 90,
    }
    assert '"name": "orange"' in capsys.readouterr().out


def test_salinity_plan_cli_accepts_crop_specific_threshold_mode(monkeypatch, capsys):
    captured = {}

    def fake_plan(**kwargs):
        captured.update(kwargs)
        return {
            "crop_specific_thresholds": True,
            "daily_irrigation_requirements_l": {"orchard": 700.0},
            "schedule": {"summary": {"fits_available_runtime": True}},
        }

    monkeypatch.setattr(
        irrigation_cli, "plan_daily_irrigation_from_salinity", fake_plan
    )
    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {
            "sector_design": {"sectors": [{"name": "orchard"}]},
            "crops_by_sector": {
                "orchard": [{"name": "orange", "kc": 1.0, "area_m2": 100.0}]
            },
            "et0_mm_day": 5.0,
            "irrigation_water_ec_ds_m": 1.2,
            "crop_specific_thresholds": True,
            "target_yield_percent": 90,
            "available_runtime_hours_per_day": 8.0,
        },
    )

    assert irrigation_cli.main(["salinity-plan", "salinity.json"]) == 0
    assert captured["crop_specific_thresholds"] is True
    assert captured["crop_max_soil_ec_ds_m_by_sector"] is None
    assert '"crop_specific_thresholds": true' in capsys.readouterr().out


def test_soil_moisture_cli_returns_fao56_trigger_assessment(monkeypatch, capsys):
    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {
            "measured_vwc": 0.225,
            "field_capacity_vwc": 0.30,
            "wilting_point_vwc": 0.15,
            "root_depth_m": 0.60,
            "depletion_fraction": 0.50,
        },
    )

    assert irrigation_cli.main(["soil-moisture", "sensor.json"]) == 0
    output = capsys.readouterr().out
    assert '"irrigation_trigger_reached": true' in output
    assert '"status": "irrigate"' in output


def test_soil_water_plan_cli_passes_sensor_sector_decisions(monkeypatch, capsys):
    captured = {}

    def fake_calendar(**kwargs):
        captured.update(kwargs)
        return {"calendar": [], "summary": {}}

    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {
            "sector_design": {"sectors": [{"name": "orchard"}]},
            "soil_water_by_sector": {"orchard": {}},
            "available_runtime_hours_per_day": 4.0,
            "planning_horizon_days": 7,
            "sensor_based_sector_decisions": {"orchard": "verify_sensor"},
        },
    )
    monkeypatch.setattr(
        irrigation_cli,
        "plan_irrigation_from_soil_water",
        lambda **kwargs: {"sectors": [{"name": "orchard"}]},
    )
    monkeypatch.setattr(irrigation_cli, "build_irrigation_calendar", fake_calendar)

    assert irrigation_cli.main(["soil-water-plan", "plan.json"]) == 0

    assert captured["sensor_based_sector_decisions"] == {
        "orchard": "verify_sensor",
    }
    assert '"calendar": []' in capsys.readouterr().out


def test_soil_water_plan_cli_maps_sensor_assessments_to_sector_decisions(monkeypatch):
    captured = {}

    def fake_calendar(**kwargs):
        captured.update(kwargs)
        return {"calendar": [], "summary": {}}

    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {
            "sector_design": {"sectors": [{"name": "wet_block"}]},
            "soil_water_by_sector": {"wet_block": {}},
            "available_runtime_hours_per_day": 4.0,
            "planning_horizon_days": 7,
            "soil_moisture_assessments_by_sector": {
                "wet_block": {
                    "soil_condition": {"status": "above_field_capacity"},
                    "decision": {"status": "monitor"},
                },
            },
        },
    )
    monkeypatch.setattr(
        irrigation_cli,
        "plan_irrigation_from_soil_water",
        lambda **kwargs: {"sectors": [{"name": "wet_block"}]},
    )
    monkeypatch.setattr(irrigation_cli, "build_irrigation_calendar", fake_calendar)

    assert irrigation_cli.main(["soil-water-plan", "plan.json"]) == 0
    assert captured["sensor_based_sector_decisions"] == {"wet_block": "hold"}


def test_cli_rejects_both_sensor_decision_input_formats():
    with pytest.raises(ValueError, match="not both"):
        irrigation_cli._sensor_decisions_from_payload({
            "sensor_based_sector_decisions": {"orchard": "irrigate"},
            "soil_moisture_assessments_by_sector": {},
        })



def test_complete_plan_cli_maps_soil_moisture_assessments_to_sensor_decisions(monkeypatch, capsys):
    captured = {}

    monkeypatch.setattr(
        irrigation_cli,
        "_run_sector_design",
        lambda payload, language='ar': {
            "summary": {
                "sectors_meeting_flow_match": 1,
                "sectors_with_all_emitters_in_pressure_range": 1,
            },
            "sectors": [{
                "name": "wet_block",
                "analysis": {
                    "design_duty": {
                        "sector_design_flow_lph": 900.0,
                        "sector_design_flow_m3_s": 0.00025,
                        "operating_flow_m3_s": 0.00025,
                        "flow_difference_percent": 0.0,
                        "operating_flow_matches_sector_design": True,
                        "all_emitters_within_pressure_range": True,
                    },
                    "npsh_analysis": None,
                },
            }],
        },
    )
    monkeypatch.setattr(
        irrigation_cli,
        "plan_irrigation_from_soil_water",
        lambda **kwargs: {"sectors": [{"name": "wet_block"}]},
    )

    def fake_calendar(**kwargs):
        captured.update(kwargs)
        return {"calendar": [], "summary": {}}

    monkeypatch.setattr(irrigation_cli, "build_irrigation_calendar", fake_calendar)
    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {
            "sectors": [{"name": "wet_block", "sector_parameters": {}}],
            "upstream_system_parameters": {},
            "pump_data": {},
            "pressure_range": {"minimum_bar": 1.0, "maximum_bar": 3.0},
            "soil_water_by_sector": {"wet_block": {}},
            "available_runtime_hours_per_day": 4.0,
            "planning_horizon_days": 7,
            "soil_moisture_assessments_by_sector": {
                "wet_block": {
                    "soil_condition": {"status": "above_field_capacity"},
                    "decision": {"status": "monitor"},
                },
            },
        },
    )

    assert irrigation_cli.main(["complete-plan", "complete.json"]) == 0
    assert captured["sensor_based_sector_decisions"] == {"wet_block": "hold"}
    assert '"irrigation_calendar"' in capsys.readouterr().out



def test_generic_calculate_cli_runs_exported_reservoir_geometry(monkeypatch, capsys):
    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {
            "function": "calculate_reservoir_volume_from_geometry",
            "parameters": {
                "bottom_length_m": 10,
                "bottom_width_m": 5,
                "current_water_depth_m": 2,
                "freeboard_m": 0.5,
            },
        },
    )

    assert irrigation_cli.main(["calculate", "reservoir.json"]) == 0
    output = capsys.readouterr().out
    assert '"current_water_volume_m3": 100.0' in output
    assert '"full_reservoir_capacity_m3": 125.0' in output


def test_generic_calculate_cli_rejects_unregistered_functions():
    with pytest.raises(ValueError, match="Unsupported calculation function"):
        irrigation_cli._run_calculation({
            "function": "__import__",
            "parameters": {},
        })


def test_generic_calculate_cli_rejects_non_object_parameters():
    with pytest.raises(ValueError, match="parameters must be a JSON object"):
        irrigation_cli._run_calculation({
            "function": "calculate_reservoir_volume_from_geometry",
            "parameters": [],
        })


def test_salinity_plan_cli_accepts_crop_specific_mode_without_sector_threshold_map(monkeypatch):
    captured = {}

    def fake_plan(**kwargs):
        captured.update(kwargs)
        return {
            "crop_specific_thresholds": kwargs["crop_specific_thresholds"],
            "leaching_by_sector": {"orchard": {"summary": {"crop_count": 2}}},
        }

    monkeypatch.setattr(
        irrigation_cli, "plan_daily_irrigation_from_salinity", fake_plan
    )
    payload = {
        "sector_design": {"sectors": [{"name": "orchard"}]},
        "crops_by_sector": {
            "orchard": [
                {"name": "برتقال", "kc": 1.0, "area_m2": 100.0},
                {
                    "name": "tomate",
                    "kc": 1.1,
                    "area_m2": 50.0,
                    "target_ece_ds_m": 3.2,
                },
            ]
        },
        "et0_mm_day": 5.0,
        "irrigation_water_ec_ds_m": 1.2,
        "available_runtime_hours_per_day": 4.0,
        "crop_specific_thresholds": True,
        "target_yield_percent": 75,
    }

    result = irrigation_cli._run_salinity_plan(payload)

    assert captured["crop_specific_thresholds"] is True
    assert captured["crop_max_soil_ec_ds_m_by_sector"] is None
    assert captured["target_yield_percent"] == 75
    assert captured["crops_by_sector"]["orchard"][1]["target_ece_ds_m"] == 3.2
    assert result["leaching_by_sector"]["orchard"]["summary"]["crop_count"] == 2


def test_salinity_plan_cli_rejects_non_boolean_crop_specific_mode():
    payload = {
        "sector_design": {"sectors": [{"name": "orchard"}]},
        "crops_by_sector": {"orchard": [{"name": "orange", "kc": 1.0, "area_m2": 100.0}]},
        "et0_mm_day": 5.0,
        "irrigation_water_ec_ds_m": 1.2,
        "available_runtime_hours_per_day": 4.0,
        "crop_specific_thresholds": "true",
    }

    with pytest.raises(ValueError, match="crop_specific_thresholds must be a boolean"):
        irrigation_cli._run_salinity_plan(payload)


def test_complete_plan_integrates_optional_crop_specific_salinity_assessment(monkeypatch):
    captured = {}

    sector_design = {
        "sectors": [{
            "name": "orchard",
            "analysis": {"design_duty": {"sector_design_flow_lph": 1200.0}},
        }]
    }
    monkeypatch.setattr(irrigation_cli, "_run_sector_design", lambda payload: sector_design)
    monkeypatch.setattr(
        irrigation_cli,
        "plan_irrigation_from_soil_water",
        lambda **kwargs: {"sectors": [{"name": "orchard"}]},
    )
    monkeypatch.setattr(
        irrigation_cli,
        "build_irrigation_calendar",
        lambda **kwargs: {"calendar": [], "summary": {}},
    )
    monkeypatch.setattr(
        irrigation_cli,
        "build_irrigation_decision_summary",
        lambda **kwargs: {"warnings": []},
    )

    def fake_salinity_plan(**kwargs):
        captured.update(kwargs)
        return {
            "crop_specific_thresholds": True,
            "schedule": {
                "summary": {
                    "fits_available_runtime": False,
                    "total_daily_water_requirement_l": 1800.0,
                    "total_runtime_hours": 1.5,
                    "available_runtime_hours_per_day": 1.0,
                }
            },
        }

    monkeypatch.setattr(
        irrigation_cli, "plan_daily_irrigation_from_salinity", fake_salinity_plan
    )
    payload = {
        "sectors": [{"name": "orchard", "sector_parameters": {}}],
        "upstream_system_parameters": {},
        "pump_data": {},
        "pressure_range": {"minimum_bar": 1.0, "maximum_bar": 3.0},
        "soil_water_by_sector": {"orchard": {}},
        "available_runtime_hours_per_day": 1.0,
        "planning_horizon_days": 7,
        "salinity_parameters": {
            "crops_by_sector": {
                "orchard": [{"name": "برتقال", "kc": 1.0, "area_m2": 100.0}]
            },
            "et0_mm_day": 5.0,
            "irrigation_water_ec_ds_m": 1.2,
            "crop_specific_thresholds": True,
            "target_yield_percent": 90,
        },
    }

    result = irrigation_cli._run_complete_plan(payload)

    assert captured["sector_design"] is sector_design
    assert captured["available_runtime_hours_per_day"] == 1.0
    assert captured["crop_max_soil_ec_ds_m_by_sector"] is None
    assert result["salinity_plan"]["crop_specific_thresholds"] is True
    assessment = result["decision_summary"]["salinity_irrigation_assessment"]
    assert assessment["status"] == "exceeds_available_runtime"
    assert assessment["total_daily_water_requirement_l"] == 1800.0
    assert any("Salinity-adjusted" in warning for warning in result["decision_summary"]["warnings"])


def test_complete_plan_rejects_invalid_salinity_parameters_before_calculation(monkeypatch):
    monkeypatch.setattr(
        irrigation_cli,
        "_run_sector_design",
        lambda payload: {"sectors": [{"name": "orchard"}]},
    )
    monkeypatch.setattr(
        irrigation_cli,
        "plan_irrigation_from_soil_water",
        lambda **kwargs: {"sectors": [{"name": "orchard"}]},
    )
    monkeypatch.setattr(
        irrigation_cli,
        "build_irrigation_calendar",
        lambda **kwargs: {"calendar": [], "summary": {}},
    )
    monkeypatch.setattr(
        irrigation_cli,
        "build_irrigation_decision_summary",
        lambda **kwargs: {"warnings": []},
    )
    payload = {
        "sectors": [{"name": "orchard", "sector_parameters": {}}],
        "upstream_system_parameters": {},
        "pump_data": {},
        "pressure_range": {"minimum_bar": 1.0, "maximum_bar": 3.0},
        "soil_water_by_sector": {"orchard": {}},
        "available_runtime_hours_per_day": 4.0,
        "planning_horizon_days": 7,
        "salinity_parameters": {
            "crops_by_sector": {"orchard": [{"name": "orange", "kc": 1.0, "area_m2": 10.0}]},
            "et0_mm_day": 5.0,
            "irrigation_water_ec_ds_m": 1.2,
            "crop_specific_thresholds": "true",
        },
    }

    with pytest.raises(ValueError, match="salinity_parameters.crop_specific_thresholds must be a boolean"):
        irrigation_cli._run_complete_plan(payload)


def test_complete_plan_integrates_drip_water_quality_without_applying_surface_thresholds(monkeypatch):
    monkeypatch.setattr(
        irrigation_cli,
        "_run_sector_design",
        lambda payload: {"sectors": [{"name": "orchard"}]},
    )
    monkeypatch.setattr(
        irrigation_cli,
        "plan_irrigation_from_soil_water",
        lambda **kwargs: {"sectors": [{"name": "orchard"}]},
    )
    monkeypatch.setattr(
        irrigation_cli,
        "build_irrigation_calendar",
        lambda **kwargs: {"calendar": [], "summary": {}},
    )
    monkeypatch.setattr(
        irrigation_cli,
        "build_irrigation_decision_summary",
        lambda **kwargs: {"warnings": []},
    )
    payload = {
        "sectors": [{"name": "orchard", "sector_parameters": {}}],
        "upstream_system_parameters": {},
        "pump_data": {},
        "pressure_range": {"minimum_bar": 1.0, "maximum_bar": 3.0},
        "soil_water_by_sector": {"orchard": {}},
        "available_runtime_hours_per_day": 4.0,
        "planning_horizon_days": 7,
        "water_quality_parameters": {
            "ecw_ds_m": 1.2,
            "sodium_meq_l": 8.0,
            "calcium_meq_l": 2.0,
            "magnesium_meq_l": 2.0,
            "chloride_meq_l": 6.0,
            "boron_mg_l": 0.5,
        },
    }

    result = irrigation_cli._run_complete_plan(payload)

    assessment = result["water_quality_assessment"]
    assert assessment["salinity_restriction"] == "slight_to_moderate"
    assert assessment["sar"] == pytest.approx(8.0 / (2.0 ** 0.5))
    assert assessment["infiltration_restriction"] is None
    assert assessment["specific_ion_toxicity"]["sodium"]["restriction"] is None
    assert assessment["specific_ion_toxicity"]["boron"]["restriction"] == "none"
    assert result["decision_summary"]["water_quality_assessment"] == {
        "salinity_restriction": "slight_to_moderate",
        "sar": pytest.approx(8.0 / (2.0 ** 0.5)),
        "infiltration_restriction": None,
        "infiltration_assessment_basis": (
            "not_assessed_fao_matrix_not_validated_for_localized_drip"
        ),
        "specific_ion_toxicity": assessment["specific_ion_toxicity"],
    }


def test_complete_plan_requires_water_quality_ecw_to_match_salinity_ecw(monkeypatch):
    monkeypatch.setattr(
        irrigation_cli,
        "_run_sector_design",
        lambda payload: {"sectors": [{"name": "orchard"}]},
    )
    monkeypatch.setattr(
        irrigation_cli,
        "plan_irrigation_from_soil_water",
        lambda **kwargs: {"sectors": [{"name": "orchard"}]},
    )
    monkeypatch.setattr(
        irrigation_cli,
        "build_irrigation_calendar",
        lambda **kwargs: {"calendar": [], "summary": {}},
    )
    monkeypatch.setattr(
        irrigation_cli,
        "build_irrigation_decision_summary",
        lambda **kwargs: {"warnings": []},
    )
    monkeypatch.setattr(
        irrigation_cli,
        "plan_daily_irrigation_from_salinity",
        lambda **kwargs: {
            "crop_specific_thresholds": False,
            "schedule": {
                "summary": {
                    "fits_available_runtime": True,
                    "total_daily_water_requirement_l": 100.0,
                    "total_runtime_hours": 0.1,
                    "available_runtime_hours_per_day": 4.0,
                }
            },
        },
    )
    payload = {
        "sectors": [{"name": "orchard", "sector_parameters": {}}],
        "upstream_system_parameters": {},
        "pump_data": {},
        "pressure_range": {"minimum_bar": 1.0, "maximum_bar": 3.0},
        "soil_water_by_sector": {"orchard": {}},
        "available_runtime_hours_per_day": 4.0,
        "planning_horizon_days": 7,
        "salinity_parameters": {
            "crops_by_sector": {
                "orchard": [{"name": "orange", "kc": 1.0, "area_m2": 100.0}]
            },
            "et0_mm_day": 5.0,
            "irrigation_water_ec_ds_m": 1.2,
            "crop_max_soil_ec_ds_m_by_sector": {"orchard": 3.0},
        },
        "water_quality_parameters": {"ecw_ds_m": 1.5},
    }

    with pytest.raises(ValueError, match="must match"):
        irrigation_cli._run_complete_plan(payload)


def test_complete_plan_reports_sector_level_soil_water_salinity_reconciliation(monkeypatch):
    sector_design = {
        "sectors": [{
            "name": "orchard",
            "analysis": {"design_duty": {"sector_design_flow_lph": 600.0}},
        }]
    }
    soil_plan = {
        "sectors": [{
            "name": "orchard",
            "soil_water_trigger": {"irrigation": {
                "gross_application_volume_l": 900.0,
                "estimated_interval_days": 3.0,
            }},
            "estimated_runtime_hours": 1.5,
        }],
        "summary": {"fits_available_runtime": True},
    }
    salinity_plan = {
        "crop_specific_thresholds": False,
        "schedule": {
            "summary": {
                "fits_available_runtime": True,
                "total_daily_water_requirement_l": 360.0,
                "total_runtime_hours": 0.6,
                "available_runtime_hours_per_day": 4.0,
            },
            "sectors": [{
                "name": "orchard",
                "daily_water_requirement_l": 360.0,
                "runtime_hours": 0.6,
            }],
        },
    }
    monkeypatch.setattr(irrigation_cli, "_run_sector_design", lambda payload: sector_design)
    monkeypatch.setattr(
        irrigation_cli, "plan_irrigation_from_soil_water", lambda **kwargs: soil_plan
    )
    monkeypatch.setattr(
        irrigation_cli, "build_irrigation_calendar",
        lambda **kwargs: {"calendar": [], "summary": {}},
    )
    monkeypatch.setattr(
        irrigation_cli, "build_irrigation_decision_summary",
        lambda **kwargs: {"warnings": []},
    )
    monkeypatch.setattr(
        irrigation_cli, "plan_daily_irrigation_from_salinity",
        lambda **kwargs: salinity_plan,
    )

    result = irrigation_cli._run_complete_plan({
        "sectors": [{"name": "orchard", "sector_parameters": {}}],
        "upstream_system_parameters": {},
        "pump_data": {},
        "pressure_range": {"minimum_bar": 1.0, "maximum_bar": 3.0},
        "soil_water_by_sector": {"orchard": {}},
        "available_runtime_hours_per_day": 4.0,
        "planning_horizon_days": 7,
        "salinity_parameters": {
            "crops_by_sector": {
                "orchard": [{"name": "orange", "kc": 1.0, "area_m2": 100.0}]
            },
            "et0_mm_day": 5.0,
            "irrigation_water_ec_ds_m": 1.2,
            "crop_max_soil_ec_ds_m_by_sector": {"orchard": 3.0},
        },
    })

    comparison = result["soil_water_salinity_reconciliation"]
    assert comparison["sectors"][0]["soil_water_average_daily_volume_l"] == pytest.approx(300.0)
    assert comparison["sectors"][0]["daily_volume_difference_percent"] == pytest.approx(20.0)
    assert comparison["sectors"][0]["status"] == "salinity_daily_demand_higher"
    assert result["decision_summary"]["soil_water_salinity_reconciliation"]["status"] == "assessed"



def test_complete_plan_integrates_optional_drip_wetted_root_zone_diagnostic(monkeypatch):
    monkeypatch.setattr(
        irrigation_cli,
        "_run_sector_design",
        lambda payload: {"sectors": [{"name": "orchard"}]},
    )
    monkeypatch.setattr(
        irrigation_cli,
        "plan_irrigation_from_soil_water",
        lambda **kwargs: {"sectors": [{"name": "orchard"}]},
    )
    monkeypatch.setattr(
        irrigation_cli,
        "build_irrigation_calendar",
        lambda **kwargs: {"calendar": [], "summary": {}},
    )
    monkeypatch.setattr(
        irrigation_cli,
        "build_irrigation_decision_summary",
        lambda **kwargs: {"warnings": []},
    )
    payload = {
        "sectors": [{"name": "orchard", "sector_parameters": {}}],
        "upstream_system_parameters": {},
        "pump_data": {},
        "pressure_range": {"minimum_bar": 1.0, "maximum_bar": 3.0},
        "soil_water_by_sector": {"orchard": {}},
        "available_runtime_hours_per_day": 4.0,
        "planning_horizon_days": 7,
        "drip_wetted_root_zone_parameters": {
            "total_represented_field_area_m2": 100.0,
            "wetted_fraction": 0.30,
            "effective_wetted_root_zone_volume_m3": 12.0,
            "sensor_readings": [
                {"position": "near_emitter", "measured_vwc": 0.24, "represented_volume_m3": 6.0},
                {"position": "outer_wetted_zone", "measured_vwc": 0.18, "represented_volume_m3": 6.0},
            ],
            "field_capacity_vwc": 0.28,
            "wilting_point_vwc": 0.12,
        },
    }

    result = irrigation_cli._run_complete_plan(payload)

    diagnostic = result["drip_wetted_root_zone_assessment"]
    assert diagnostic["assessment"]["irrigation_decision"] == "not_assessed"
    assert diagnostic["geometry"]["estimated_wetted_ground_area_m2"] == pytest.approx(30.0)
    summary = result["decision_summary"]["drip_wetted_root_zone_assessment"]
    assert summary["status"] == "diagnostic_only"
    assert summary["spatial_review_required"] is False
    assert result["soil_water_plan"]["sectors"][0]["name"] == "orchard"


def test_complete_plan_rejects_unknown_drip_wetted_root_zone_parameter(monkeypatch):
    monkeypatch.setattr(
        irrigation_cli,
        "_run_sector_design",
        lambda payload: {"sectors": []},
    )
    monkeypatch.setattr(
        irrigation_cli,
        "plan_irrigation_from_soil_water",
        lambda **kwargs: {"sectors": []},
    )
    monkeypatch.setattr(
        irrigation_cli,
        "build_irrigation_calendar",
        lambda **kwargs: {"calendar": [], "summary": {}},
    )
    monkeypatch.setattr(
        irrigation_cli,
        "build_irrigation_decision_summary",
        lambda **kwargs: {"warnings": []},
    )
    payload = {
        "sectors": [],
        "upstream_system_parameters": {},
        "pump_data": {},
        "pressure_range": {"minimum_bar": 1.0, "maximum_bar": 3.0},
        "soil_water_by_sector": {},
        "available_runtime_hours_per_day": 4.0,
        "planning_horizon_days": 7,
        "drip_wetted_root_zone_parameters": {
            "total_represented_field_area_m2": 100.0,
            "wetted_fraction": 0.30,
            "effective_wetted_root_zone_volume_m3": 12.0,
            "sensor_readings": [],
            "field_capacity_vwc": 0.28,
            "wilting_point_vwc": 0.12,
            "apply_to_et": True,
        },
    }

    with pytest.raises(ValueError, match="Unknown drip_wetted_root_zone_parameters fields"):
        irrigation_cli._run_complete_plan(payload)



def test_complete_plan_integrates_depth_resolved_wetted_root_zone_diagnostic(monkeypatch):
    captured = {"soil": None, "calendar": None}

    monkeypatch.setattr(
        irrigation_cli,
        "_run_sector_design",
        lambda payload: {"sectors": [{"name": "orchard"}]},
    )

    def fake_soil_plan(**kwargs):
        captured["soil"] = kwargs
        return {"sectors": [{"name": "orchard"}]}

    def fake_calendar(**kwargs):
        captured["calendar"] = kwargs
        return {"calendar": [], "summary": {}}

    monkeypatch.setattr(irrigation_cli, "plan_irrigation_from_soil_water", fake_soil_plan)
    monkeypatch.setattr(irrigation_cli, "build_irrigation_calendar", fake_calendar)
    monkeypatch.setattr(
        irrigation_cli,
        "build_irrigation_decision_summary",
        lambda **kwargs: {"warnings": []},
    )
    payload = {
        "sectors": [{"name": "orchard", "sector_parameters": {}}],
        "upstream_system_parameters": {},
        "pump_data": {},
        "pressure_range": {"minimum_bar": 1.0, "maximum_bar": 3.0},
        "soil_water_by_sector": {"orchard": {}},
        "available_runtime_hours_per_day": 4.0,
        "planning_horizon_days": 7,
        "depth_resolved_wetted_root_zone_parameters": {
            "effective_wetted_root_zone_volume_m3": 10.0,
            "field_capacity_vwc": 0.28,
            "wilting_point_vwc": 0.12,
            "sensor_readings": [
                {"position": "near_emitter", "depth_top_m": 0.0,
                 "depth_bottom_m": 0.2, "measured_vwc": 0.30,
                 "represented_volume_m3": 2.0},
                {"position": "outer_bulb", "depth_top_m": 0.0,
                 "depth_bottom_m": 0.2, "measured_vwc": 0.22,
                 "represented_volume_m3": 2.0},
                {"position": "near_emitter", "depth_top_m": 0.2,
                 "depth_bottom_m": 0.5, "measured_vwc": 0.24,
                 "represented_volume_m3": 3.0},
                {"position": "outer_bulb", "depth_top_m": 0.2,
                 "depth_bottom_m": 0.5, "measured_vwc": 0.14,
                 "represented_volume_m3": 3.0},
            ],
        },
    }

    result = irrigation_cli._run_complete_plan(payload)

    diagnostic = result["depth_resolved_wetted_root_zone_assessment"]
    assert diagnostic["assessment"]["irrigation_decision"] == "not_assessed"
    assert len(diagnostic["depth_bands"]) == 2
    assert result["decision_summary"]["depth_resolved_wetted_root_zone_assessment"] == {
        "status": "diagnostic_only",
        "irrigation_decision": "not_assessed",
        "wetting_front_depth_estimated": False,
        "spatial_or_depth_review_required": True,
        "depth_band_count": 2,
    }
    assert captured["soil"]["soil_water_by_sector"] == {"orchard": {}}
    assert captured["calendar"]["planning_horizon_days"] == 7
    assert "depth_resolved_wetted_root_zone_parameters" not in captured["soil"]
    assert "depth_resolved_wetted_root_zone_parameters" not in captured["calendar"]


@pytest.mark.parametrize(
    "parameters, message",
    [
        ({}, "Missing required depth_resolved_wetted_root_zone_parameters fields"),
        (
            {
                "sensor_readings": [],
                "effective_wetted_root_zone_volume_m3": 1.0,
                "field_capacity_vwc": 0.28,
                "wilting_point_vwc": 0.12,
                "issue_irrigation_decision": True,
            },
            "Unknown depth_resolved_wetted_root_zone_parameters fields",
        ),
    ],
)
def test_complete_plan_validates_depth_resolved_wetted_root_zone_parameters(
    monkeypatch, parameters, message
):
    monkeypatch.setattr(
        irrigation_cli,
        "_run_sector_design",
        lambda payload: {"sectors": []},
    )
    monkeypatch.setattr(
        irrigation_cli,
        "plan_irrigation_from_soil_water",
        lambda **kwargs: {"sectors": []},
    )
    monkeypatch.setattr(
        irrigation_cli,
        "build_irrigation_calendar",
        lambda **kwargs: {"calendar": [], "summary": {}},
    )
    monkeypatch.setattr(
        irrigation_cli,
        "build_irrigation_decision_summary",
        lambda **kwargs: {"warnings": []},
    )
    payload = {
        "sectors": [],
        "upstream_system_parameters": {},
        "pump_data": {},
        "pressure_range": {"minimum_bar": 1.0, "maximum_bar": 3.0},
        "soil_water_by_sector": {},
        "available_runtime_hours_per_day": 4.0,
        "planning_horizon_days": 7,
        "depth_resolved_wetted_root_zone_parameters": parameters,
    }
    with pytest.raises(ValueError, match=message):
        irrigation_cli._run_complete_plan(payload)



def test_complete_plan_report_cli_returns_markdown_and_json(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(
        irrigation_cli,
        "build_complete_plan_report",
        lambda payload, language='ar': {
            "title": "Integrated Irrigation Technical Report",
            "markdown": "# تقرير فني متكامل",
            "json": '{"sector_count": 1}',
            "html": f"<!doctype html><html lang='{language}' dir='{'rtl' if language == 'ar' else 'ltr'}'></html>",
        },
    )
    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {"sector_design": {}, "soil_water_plan": {},
                        "irrigation_calendar": {}, "decision_summary": {}},
    )
    html_path = tmp_path / "technical-report.html"
    assert irrigation_cli.main([
        "complete-plan-report", "complete-result.json",
        "--html-output", str(html_path), "--language", "fr",
    ]) == 0
    assert html_path.read_text(encoding="utf-8").startswith("<!doctype html>")
    assert "lang='fr'" in html_path.read_text(encoding="utf-8")
    output = capsys.readouterr().out
    assert '"markdown": "# تقرير فني متكامل"' in output
    assert '"json": "{\\\"sector_count\\\": 1}"' in output

def test_pipe_report_cli_writes_html_output(monkeypatch, tmp_path):
    source = {
        "recommendation": {"status": "recommended"},
        "hydraulic_and_economic_comparison": {"scenarios": []},
        "life_cycle_analysis": {"scenarios": []},
    }
    monkeypatch.setattr(
        irrigation_cli,
        "build_pipe_diameter_report",
        lambda payload, language="ar": {"html": f"<html lang='{language}'></html>"},
    )
    monkeypatch.setattr(irrigation_cli, "_load_payload", lambda source_path: source)
    output = tmp_path / "pipe-report.html"
    assert irrigation_cli.main([
        "pipe-report", "decision.json", "--language", "en",
        "--html-output", str(output),
    ]) == 0
    assert output.read_text(encoding="utf-8") == "<html lang='en'></html>"


def test_complete_plan_per_sensor_calibration_example_runs_end_to_end():
    import json
    from pathlib import Path

    example_path = (
        Path(__file__).resolve().parents[2]
        / "examples"
        / "complete_plan_sensor_calibration.json"
    )
    payload = json.loads(example_path.read_text(encoding="utf-8"))
    result = irrigation_cli._run_complete_plan(payload)
    assessment = result["soil_moisture_sensor_plans_by_sector"]["trees"]["sensor_calibration_assessment"]
    assert assessment["scope"] == "individual_sensors"
    assert set(assessment["sensors"]) == {"near_emitter", "between_trees"}
    assert result["soil_moisture_sensor_plans_by_sector"]["trees"]["sensor_aggregation"]["spatial_sensor_assessment"]


def test_complete_plan_holds_irrigation_when_calibration_fit_is_unassessable():
    import json
    from pathlib import Path

    example_path = (
        Path(__file__).resolve().parents[2]
        / "examples"
        / "complete_plan_sensor_calibration.json"
    )
    payload = json.loads(example_path.read_text(encoding="utf-8"))
    calibrations = payload["soil_moisture_sensor_plans_by_sector"]["trees"]["sensor_calibrations_by_id"]
    for calibration in calibrations.values():
        for pair in calibration["paired_measurements"]:
            pair["reference_vwc"] = 0.2

    result = irrigation_cli._run_complete_plan(payload)
    sector_plan = result["soil_moisture_sensor_plans_by_sector"]["trees"]
    assert sector_plan["sensor_calibration_assessment"]["status"] == "review_required"
    assert sector_plan["decision"]["status"] == "verify_sensor"
    assert sector_plan["irrigation_plan"]["status"] == "requires_sensor_verification"
    assert sector_plan["irrigation_plan"]["gross_application_volume_l"] == 0
    assert "deferred_candidate" in sector_plan["irrigation_plan"]
    calendar = result["irrigation_calendar"]
    assert calendar["sensor_based_sector_decisions"]["trees"] == "verify_sensor"
    assert all(
        event["name"] != "trees"
        for day in calendar["calendar"]
        for event in day["sectors"]
    )


def test_complete_plan_requires_review_for_negative_calibration_r_squared():
    import json
    from pathlib import Path

    example_path = (
        Path(__file__).resolve().parents[2]
        / "examples"
        / "complete_plan_sensor_calibration.json"
    )
    payload = json.loads(example_path.read_text(encoding="utf-8"))
    calibration = payload["soil_moisture_sensor_plans_by_sector"]["trees"][
        "sensor_calibrations_by_id"
    ]["near_emitter"]
    for pair, reference_vwc in zip(
        calibration["paired_measurements"], [0.1, 0.3, 0.1]
    ):
        pair["reference_vwc"] = reference_vwc

    result = irrigation_cli._run_complete_plan(payload)
    sector_plan = result["soil_moisture_sensor_plans_by_sector"]["trees"]
    assessment = sector_plan["sensor_calibration_assessment"]
    assert assessment["status"] == "review_required"
    assert assessment["sensors"]["near_emitter"]["fit"]["r_squared"] <= 0
    assert any("zero or negative R-squared" in reason for reason in assessment["review_reasons"])
    assert sector_plan["decision"]["status"] == "verify_sensor"
    assert sector_plan["irrigation_plan"]["status"] == "requires_sensor_verification"
    assert sector_plan["irrigation_plan"]["gross_application_volume_l"] == 0



def test_complete_plan_sensor_verification_precedes_above_field_capacity_hold():
    plan = {
        "soil_condition": {"status": "above_field_capacity"},
        "decision": {"status": "verify_sensor"},
        "irrigation_plan": {"status": "requires_sensor_verification"},
    }

    decisions = irrigation_cli._sensor_decisions_from_payload(
        {"soil_moisture_sensor_plans_by_sector": {"trees": plan}},
        sensor_plans_by_sector={"trees": plan},
    )

    assert decisions == {"trees": "verify_sensor"}
