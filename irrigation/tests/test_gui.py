"""Tests for dashboard adapters over the existing irrigation workflows."""

import pytest

from irrigation.gui import (
    build_design_payload,
    build_complete_plan_payload,
    build_network_pump_payload,
    build_network_payload,
    build_water_quality_payload,
    build_soil_water_payload,
    build_crop_salinity_payload,
    build_dashboard_result_tables,
    load_example_payload,
    run_complete_plan,
    run_workflow,
)


@pytest.mark.parametrize(
    "workflow",
    ["design", "complete-plan", "network", "network-pump", "crop-salinity-plan", "water-quality", "soil-water-plan", "pipe-decision"],
)
def test_dashboard_runs_maintained_examples_through_existing_engines(workflow):
    payload = load_example_payload(workflow)
    output = run_workflow(payload, workflow=workflow, language="fr")

    assert output["workflow"] == workflow
    assert output["result"]
    if workflow == "complete-plan":
        assert output["result"]["sector_design"]
        assert output["report"]["language"] == "fr"
        assert 'lang="fr" dir="ltr"' in output["report"]["html"]
        assert output["report"]["sector_count"] == len(payload["sectors"])
    elif workflow == "pipe-decision":
        assert output["report"]["language"] == "fr"
        assert output["report"]["alternatives"]
        assert output["report"]["html"].startswith("<!doctype html>")
    else:
        assert output["report"] is None


def test_dashboard_complete_plan_adapter_remains_available():
    output = run_complete_plan(load_example_payload(), language="en")

    assert output["result"]["sector_design"]
    assert output["report"]["language"] == "en"
    assert 'lang="en" dir="ltr"' in output["report"]["html"]


def test_dashboard_rejects_non_object_payload():
    with pytest.raises(ValueError, match="JSON object"):
        run_workflow([], workflow="network")


def test_dashboard_rejects_unknown_workflow():
    with pytest.raises(ValueError, match="Unsupported dashboard workflow"):
        load_example_payload("unknown")


def test_design_form_payload_updates_geometry_and_preserves_pump_curve():
    base = load_example_payload("design")
    original_pump = base["pump_data"]
    payload = build_design_payload(
        base,
        number_of_laterals=12,
        emitters_per_lateral=24,
        emitter_flow_lph=8.0,
        lateral_length_m=45.0,
        lateral_diameter_m=0.02,
        manifold_length_m=22.0,
        manifold_diameter_m=0.05,
        inlet_pressure_bar=1.8,
        static_elevation_difference_m=4.0,
        upstream_pipe_length_m=35.0,
        upstream_pipe_diameter_m=0.05,
    )
    assert payload["sector_parameters"]["number_of_laterals"] == 12
    assert payload["sector_parameters"]["emitter_flow_lph"] == 8.0
    assert payload["upstream_system_parameters"]["static_elevation_difference_m"] == 4.0
    assert payload["pump_data"] == original_pump
    assert base["sector_parameters"]["number_of_laterals"] == 10



def test_network_pump_form_updates_network_and_preserves_pump_curve():
    base = load_example_payload("network-pump")
    original_pump = base["pump_data"]
    payload = build_network_pump_payload(
        base, sector_a_demand_lph=3000.0, sector_b_demand_lph=1500.0,
        sector_a_elevation_m=2.0, sector_b_elevation_m=-0.5,
        main_length_m=35.0, main_diameter_m=0.05,
        branch_a_length_m=22.0, branch_a_diameter_m=0.032,
        branch_b_length_m=28.0, branch_b_diameter_m=0.04,
        static_elevation_difference_m=3.0, upstream_pipe_length_m=18.0,
        upstream_pipe_diameter_m=0.063, flow_rates_m3_s=(0.0006, 0.0012, 0.0018),
        sector_a_minimum_pressure_bar=1.2, sector_b_minimum_pressure_bar=1.1,
    )
    network = payload["network_parameters"]
    nodes = {node["id"]: node for node in network["nodes"]}
    pipes = {pipe["id"]: pipe for pipe in network["pipes"]}
    assert nodes["sector_a"]["demand_lph"] == 3000.0
    assert nodes["sector_b"]["elevation_m"] == -0.5
    assert pipes["main"]["diameter_m"] == 0.05
    assert payload["flow_rates_m3_s"] == [0.0006, 0.0012, 0.0018]
    assert payload["pump_data"] == original_pump
    assert base["network_parameters"]["nodes"][2]["demand_lph"] == 2400.0



def test_branched_network_form_updates_nodes_and_pipes_without_mutating_example():
    base = load_example_payload("network")
    payload = build_network_payload(
        base, root_pressure_bar=2.8, hazen_williams_c=145.0,
        minimum_node_pressure_bar=1.1, maximum_pipe_velocity_m_s=1.8,
        junction_elevation_m=1.5, north_elevation_m=2.5, south_elevation_m=-0.5,
        north_demand_lph=750.0, south_demand_lph=550.0,
        main_length_m=45.0, main_diameter_m=0.05,
        north_branch_length_m=30.0, north_branch_diameter_m=0.032,
        south_branch_length_m=40.0, south_branch_diameter_m=0.04,
        main_local_loss_coefficient=1.0,
    )
    nodes = {node["id"]: node for node in payload["nodes"]}
    pipes = {pipe["id"]: pipe for pipe in payload["pipes"]}
    assert nodes["north_sector"]["demand_lph"] == 750.0
    assert nodes["south_sector"]["elevation_m"] == -0.5
    assert pipes["main"]["diameter_m"] == 0.05
    assert pipes["north_branch"]["length_m"] == 30.0
    assert payload["root_pressure_bar"] == 2.8
    assert base["nodes"][2]["demand_lph"] == 600


def test_water_quality_form_maps_lab_values_and_omits_unknown_ions():
    base = load_example_payload("water-quality")
    payload = build_water_quality_payload(
        base, ecw_ds_m=0.85, sodium_meq_l=None,
        calcium_meq_l=3.2, magnesium_meq_l=1.4,
    )
    assert payload["ecw_ds_m"] == 0.85
    assert "sodium_meq_l" not in payload
    assert payload["calcium_meq_l"] == 3.2
    assert payload["magnesium_meq_l"] == 1.4
    assert base["ecw_ds_m"] == 0.1


def test_soil_water_form_maps_multiple_sectors_without_mutating_example():
    base = load_example_payload("soil-water-plan")
    rows = [
        {
            "name": "trees", "sector_design_flow_lph": 1200.0,
            "field_capacity_vwc": 0.31, "wilting_point_vwc": 0.14,
            "root_depth_m": 0.55, "depletion_fraction": 0.45,
            "crop_et_mm_day": 4.5, "irrigated_area_m2": 120.0,
            "application_efficiency_percent": 88.0,
        },
        {
            "name": "new_block", "sector_design_flow_lph": 600.0,
            "field_capacity_vwc": 0.29, "wilting_point_vwc": 0.13,
            "root_depth_m": 0.35, "depletion_fraction": 0.40,
            "crop_et_mm_day": 3.8, "irrigated_area_m2": 75.0,
            "application_efficiency_percent": 85.0,
        },
    ]
    payload = build_soil_water_payload(
        base, sector_rows=rows,
        available_runtime_hours_per_day=5.0, planning_horizon_days=10,
    )
    assert [item["name"] for item in payload["sector_design"]["sectors"]] == [
        "trees", "new_block"
    ]
    assert payload["soil_water_by_sector"]["trees"]["root_depth_m"] == 0.55
    assert payload["soil_water_by_sector"]["new_block"]["crop_et_mm_day"] == 3.8
    assert payload["available_runtime_hours_per_day"] == 5.0
    assert payload["planning_horizon_days"] == 10
    assert len(base["sector_design"]["sectors"]) == 2


def test_soil_water_form_rejects_duplicate_sector_names():
    base = load_example_payload("soil-water-plan")
    rows = [
        {"name": "same", "sector_design_flow_lph": 1, "field_capacity_vwc": .3,
         "wilting_point_vwc": .1, "root_depth_m": .4, "depletion_fraction": .5,
         "crop_et_mm_day": 4, "irrigated_area_m2": 100,
         "application_efficiency_percent": 90},
        {"name": "same", "sector_design_flow_lph": 1, "field_capacity_vwc": .3,
         "wilting_point_vwc": .1, "root_depth_m": .4, "depletion_fraction": .5,
         "crop_et_mm_day": 4, "irrigated_area_m2": 100,
         "application_efficiency_percent": 90},
    ]
    with pytest.raises(ValueError, match="unique"):
        build_soil_water_payload(
            base, sector_rows=rows,
            available_runtime_hours_per_day=6, planning_horizon_days=7,
        )


def test_crop_salinity_form_maps_supported_and_custom_crop_thresholds():
    base = load_example_payload("crop-salinity-plan")
    payload = build_crop_salinity_payload(
        base, ecw_ds_m=1.05, target_yield_percent=75,
        crop_rows=[
            {"name": "برتقال", "target_ece_ds_m": None},
            {"name": "new cultivar", "target_ece_ds_m": 2.4},
        ],
    )
    assert payload["ecw_ds_m"] == 1.05
    assert payload["target_yield_percent"] == 75
    assert payload["crops"] == [
        {"name": "برتقال"},
        {"name": "new cultivar", "target_ece_ds_m": 2.4},
    ]
    assert base["ecw_ds_m"] == 1.2


def test_crop_salinity_form_rejects_empty_crop_name():
    base = load_example_payload("crop-salinity-plan")
    with pytest.raises(ValueError, match="non-empty"):
        build_crop_salinity_payload(
            base, ecw_ds_m=1.0, target_yield_percent=90,
            crop_rows=[{"name": "  ", "target_ece_ds_m": None}],
        )


def test_dashboard_result_tables_expose_soil_water_plan_and_calendar():
    output = run_workflow(
        load_example_payload("soil-water-plan"), workflow="soil-water-plan"
    )
    tables = build_dashboard_result_tables(output["result"], "soil-water-plan")
    assert len(tables["sectors"]) == 2
    assert tables["sectors"][0]["interval_days"] > 0
    assert len(tables["calendar"]) == 14
    assert "overloaded_days" in tables["calendar_summary"]


def test_dashboard_result_tables_expose_crop_salinity_screening():
    output = run_workflow(
        load_example_payload("crop-salinity-plan"),
        workflow="crop-salinity-plan",
    )
    tables = build_dashboard_result_tables(output["result"], "crop-salinity-plan")
    assert len(tables["crops"]) == 5
    assert tables["target_yield_potential_percent"] == 90
    assert tables["crops"][0]["screening_status"]


def test_complete_plan_form_maps_hydraulic_soil_water_and_quality_inputs():
    base = load_example_payload("complete-plan")
    sector = base["sectors"][0]
    params = sector["sector_parameters"]
    soil = base["soil_water_by_sector"][sector["name"]]
    row = {
        "name": sector["name"],
        "number_of_laterals": 14,
        "emitters_per_lateral": 22,
        "emitter_flow_lph": 2.2,
        "lateral_length_m": 32.0,
        "lateral_diameter_m": params["lateral_diameter_m"],
        "manifold_length_m": 21.0,
        "manifold_diameter_m": params["manifold_diameter_m"],
        "inlet_pressure_bar": 1.6,
        **soil,
        "field_capacity_vwc": 0.32,
        "wilting_point_vwc": 0.14,
        "root_depth_m": 0.5,
        "crop_et_mm_day": 4.8,
    }
    payload = build_complete_plan_payload(
        base,
        sector_rows=[row],
        available_runtime_hours_per_day=5.0,
        planning_horizon_days=12,
        static_elevation_difference_m=2.5,
        upstream_pipe_length_m=40.0,
        upstream_pipe_diameter_m=0.05,
        hazen_williams_c=145.0,
        local_loss_coefficient=1.5,
        motor_efficiency_percent=82.0,
        ecw_ds_m=1.35,
        et0_mm_day=5.2,
        target_yield_percent=75,
        sodium_meq_l=7.0,
        calcium_meq_l=3.0,
        magnesium_meq_l=1.5,
        crop_rows=[{
            "sector": "trees", "name": "tomato", "kc": 1.1,
            "area_m2": 40.0, "target_ece_ds_m": 2.5,
        }],
    )
    assert payload["sectors"][0]["sector_parameters"]["number_of_laterals"] == 14
    assert payload["soil_water_by_sector"]["trees"]["root_depth_m"] == 0.5
    assert payload["available_runtime_hours_per_day"] == 5.0
    assert payload["planning_horizon_days"] == 12
    assert payload["upstream_system_parameters"]["hazen_williams_c"] == 145.0
    assert payload["salinity_parameters"]["irrigation_water_ec_ds_m"] == 1.35
    assert payload["water_quality_parameters"]["sodium_meq_l"] == 7.0
    assert payload["salinity_parameters"]["crops_by_sector"]["trees"][0]["name"] == "tomato"
    assert payload["salinity_parameters"]["crops_by_sector"]["trees"][0]["target_ece_ds_m"] == 2.5
    assert base["sectors"][0]["sector_parameters"]["number_of_laterals"] != 14
    result = run_workflow(payload, workflow="complete-plan", language="ar")
    assert result["report"]["sector_count"] == 1


def test_complete_plan_form_rejects_duplicate_sector_names():
    base = load_example_payload("complete-plan")
    sector = base["sectors"][0]
    row = {
        "name": sector["name"],
        **sector["sector_parameters"],
        **base["soil_water_by_sector"][sector["name"]],
    }
    with pytest.raises(ValueError, match="unique"):
        build_complete_plan_payload(
            base, sector_rows=[row, row],
            available_runtime_hours_per_day=6, planning_horizon_days=7,
            static_elevation_difference_m=3, upstream_pipe_length_m=30,
            upstream_pipe_diameter_m=0.04, hazen_williams_c=150,
            local_loss_coefficient=2, motor_efficiency_percent=80,
            ecw_ds_m=1.2, et0_mm_day=4, target_yield_percent=90,
        )


def test_complete_plan_form_omits_unknown_water_quality_ions():
    base = load_example_payload("complete-plan")
    sector = base["sectors"][0]
    row = {
        "name": sector["name"],
        **sector["sector_parameters"],
        **base["soil_water_by_sector"][sector["name"]],
    }
    payload = build_complete_plan_payload(
        base, sector_rows=[row],
        available_runtime_hours_per_day=6, planning_horizon_days=7,
        static_elevation_difference_m=3, upstream_pipe_length_m=30,
        upstream_pipe_diameter_m=0.04, hazen_williams_c=150,
        local_loss_coefficient=2, motor_efficiency_percent=80,
        ecw_ds_m=1.2, et0_mm_day=4, target_yield_percent=90,
        sodium_meq_l=None, calcium_meq_l=2.0, magnesium_meq_l=None,
    )
    quality = payload["water_quality_parameters"]
    assert "sodium_meq_l" not in quality
    assert quality["calcium_meq_l"] == 2.0
    assert "magnesium_meq_l" not in quality



def test_complete_plan_converts_raw_field_samples_and_reports_measured_emitter_uniformity():
    payload = load_example_payload("complete-plan")
    payload["emitter_flow_measurements_by_sector"] = {
        "trees": [
            {"collected_volume_ml": 100.0, "collection_duration_minutes": 3.0, "position": "head", "lateral_id": "L1"},
            {"collected_volume_ml": 100.0, "collection_duration_minutes": 3.0, "position": "middle", "lateral_id": "L1"},
            {"collected_volume_ml": 150.0, "collection_duration_minutes": 3.0, "position": "tail", "lateral_id": "L1"},
            {"collected_volume_ml": 150.0, "collection_duration_minutes": 3.0, "position": "tail", "lateral_id": "L2"},
        ]
    }

    output = run_workflow(payload, workflow="complete-plan", language="ar")
    measured = output["result"]["field_emitter_uniformity_by_sector"]["trees"]
    reported = output["report"]["sectors"][0]["emitter_flow_uniformity"]

    assert measured["sample"]["emitter_count"] == 4
    assert measured["uniformity"]["low_quarter_discharge_uniformity_percent"] == pytest.approx(80.0)
    assert measured["uniformity"]["flow_coefficient_of_variation_percent"] == pytest.approx(20.0)
    assert reported["field_validation"] == "completed"
    assert reported["field_measurement_required"] is False
    assert reported["field_measurement"]["uniformity"]["low_quarter_discharge_uniformity_percent"] == pytest.approx(80.0)
    assert "80.00" in output["report"]["markdown"]


def test_complete_plan_form_maps_optional_filter_measurements_and_cleaning():
    base = load_example_payload("complete-plan")
    sector = base["sectors"][0]
    row = {
        "name": sector["name"],
        **sector["sector_parameters"],
        **base["soil_water_by_sector"][sector["name"]],
    }
    trend = {
        "measurements": [
            {"date": "2026-01-01", "differential_pressure_bar": 0.1, "flow_m3_h": 4.0},
            {"date": "2026-01-08", "differential_pressure_bar": 0.2, "flow_m3_h": 4.1},
            {"date": "2026-01-15", "differential_pressure_bar": 0.3, "flow_m3_h": 4.0},
        ],
        "cleaning_threshold_bar": 0.4,
        "maximum_flow_variation_percent": 5.0,
    }
    cleaning = {
        "pre_cleaning_pressure_drop_bar": 0.6,
        "post_cleaning_pressure_drop_bar": 0.1,
        "acceptable_post_cleaning_pressure_drop_bar": 0.15,
    }
    payload = build_complete_plan_payload(
        base, sector_rows=[row],
        available_runtime_hours_per_day=6, planning_horizon_days=7,
        static_elevation_difference_m=3, upstream_pipe_length_m=30,
        upstream_pipe_diameter_m=0.04, hazen_williams_c=150,
        local_loss_coefficient=2, motor_efficiency_percent=80,
        ecw_ds_m=1.2, et0_mm_day=4, target_yield_percent=90,
        filter_pressure_trend_parameters=trend,
        filter_cleaning_parameters=cleaning,
    )
    assert payload["filter_pressure_trend_parameters"] == trend
    assert payload["filter_cleaning_parameters"] == cleaning
    assert base.get("filter_pressure_trend_parameters") is None
    assert base.get("filter_cleaning_parameters") is None


def test_complete_plan_form_removes_filter_assessments_when_not_supplied():
    base = load_example_payload("complete-plan")
    base["filter_pressure_trend_parameters"] = {"old": "stale"}
    base["filter_cleaning_parameters"] = {"old": "stale"}
    sector = base["sectors"][0]
    row = {
        "name": sector["name"],
        **sector["sector_parameters"],
        **base["soil_water_by_sector"][sector["name"]],
    }
    payload = build_complete_plan_payload(
        base, sector_rows=[row],
        available_runtime_hours_per_day=6, planning_horizon_days=7,
        static_elevation_difference_m=3, upstream_pipe_length_m=30,
        upstream_pipe_diameter_m=0.04, hazen_williams_c=150,
        local_loss_coefficient=2, motor_efficiency_percent=80,
        ecw_ds_m=1.2, et0_mm_day=4, target_yield_percent=90,
    )
    assert "filter_pressure_trend_parameters" not in payload
    assert "filter_cleaning_parameters" not in payload


def test_complete_plan_form_passes_filter_backwash_parameters():
    base = load_example_payload("complete-plan")
    sector = base["sectors"][0]
    row = {
        "name": sector["name"],
        **sector["sector_parameters"],
        **base["soil_water_by_sector"][sector["name"]],
    }
    backwash = {
        "backwash_flow_per_filter_lph": 1800,
        "backwash_duration_minutes": 5,
        "number_of_filters": 2,
        "backwash_mode": "sequential",
        "cycles_per_day": 1,
    }
    payload = build_complete_plan_payload(
        base, sector_rows=[row],
        available_runtime_hours_per_day=6, planning_horizon_days=7,
        static_elevation_difference_m=3, upstream_pipe_length_m=30,
        upstream_pipe_diameter_m=0.04, hazen_williams_c=150,
        local_loss_coefficient=2, motor_efficiency_percent=80,
        ecw_ds_m=1.2, et0_mm_day=4, target_yield_percent=90,
        filter_backwash_parameters=backwash,
    )
    assert payload["filter_backwash_parameters"] == backwash


def test_complete_plan_form_removes_stale_filter_backwash_parameters():
    base = load_example_payload("complete-plan")
    base["filter_backwash_parameters"] = {"stale": True}
    sector = base["sectors"][0]
    row = {
        "name": sector["name"],
        **sector["sector_parameters"],
        **base["soil_water_by_sector"][sector["name"]],
    }
    payload = build_complete_plan_payload(
        base, sector_rows=[row],
        available_runtime_hours_per_day=6, planning_horizon_days=7,
        static_elevation_difference_m=3, upstream_pipe_length_m=30,
        upstream_pipe_diameter_m=0.04, hazen_williams_c=150,
        local_loss_coefficient=2, motor_efficiency_percent=80,
        ecw_ds_m=1.2, et0_mm_day=4, target_yield_percent=90,
    )
    assert "filter_backwash_parameters" not in payload


def test_complete_plan_form_passes_fertigation_parameters():
    base = load_example_payload("complete-plan")
    sector = base["sectors"][0]
    row = {
        "name": sector["name"],
        **sector["sector_parameters"],
        **base["soil_water_by_sector"][sector["name"]],
    }
    fertigation = {"design": {
        "target_nutrient_mg_l": 100,
        "irrigation_flow_m3_h": 2,
        "fertilizer_nutrient_fraction": 0.46,
        "stock_solution_concentration_kg_l": 0.2,
        "irrigation_duration_hours": 3,
    }}
    payload = build_complete_plan_payload(
        base, sector_rows=[row],
        available_runtime_hours_per_day=6, planning_horizon_days=7,
        static_elevation_difference_m=3, upstream_pipe_length_m=30,
        upstream_pipe_diameter_m=0.04, hazen_williams_c=150,
        local_loss_coefficient=2, motor_efficiency_percent=80,
        ecw_ds_m=1.2, et0_mm_day=4, target_yield_percent=90,
        fertigation_parameters=fertigation,
    )
    assert payload["fertigation_parameters"] == fertigation


def test_complete_plan_form_removes_stale_fertigation_parameters():
    base = load_example_payload("complete-plan")
    base["fertigation_parameters"] = {"stale": True}
    sector = base["sectors"][0]
    row = {
        "name": sector["name"],
        **sector["sector_parameters"],
        **base["soil_water_by_sector"][sector["name"]],
    }
    payload = build_complete_plan_payload(
        base, sector_rows=[row],
        available_runtime_hours_per_day=6, planning_horizon_days=7,
        static_elevation_difference_m=3, upstream_pipe_length_m=30,
        upstream_pipe_diameter_m=0.04, hazen_williams_c=150,
        local_loss_coefficient=2, motor_efficiency_percent=80,
        ecw_ds_m=1.2, et0_mm_day=4, target_yield_percent=90,
    )
    assert "fertigation_parameters" not in payload


def test_complete_plan_form_passes_metered_irrigation_parameters():
    base = load_example_payload("complete-plan")
    sector = base["sectors"][0]
    row = {
        "name": sector["name"],
        **sector["sector_parameters"],
        **base["soil_water_by_sector"][sector["name"]],
    }
    metered = {
        "event": {
            "target_volume_m3": 2.0,
            "meter_start_m3": 10.0,
            "meter_end_m3": 12.0,
            "duration_minutes": 30,
        }
    }
    payload = build_complete_plan_payload(
        base, sector_rows=[row],
        available_runtime_hours_per_day=6, planning_horizon_days=7,
        static_elevation_difference_m=3, upstream_pipe_length_m=30,
        upstream_pipe_diameter_m=0.04, hazen_williams_c=150,
        local_loss_coefficient=2, motor_efficiency_percent=80,
        ecw_ds_m=1.2, et0_mm_day=4, target_yield_percent=90,
        metered_irrigation_parameters=metered,
    )
    assert payload["metered_irrigation_parameters"] == metered


def test_complete_plan_form_removes_stale_metered_irrigation_parameters():
    base = load_example_payload("complete-plan")
    base["metered_irrigation_parameters"] = {"stale": True}
    sector = base["sectors"][0]
    row = {
        "name": sector["name"],
        **sector["sector_parameters"],
        **base["soil_water_by_sector"][sector["name"]],
    }
    payload = build_complete_plan_payload(
        base, sector_rows=[row],
        available_runtime_hours_per_day=6, planning_horizon_days=7,
        static_elevation_difference_m=3, upstream_pipe_length_m=30,
        upstream_pipe_diameter_m=0.04, hazen_williams_c=150,
        local_loss_coefficient=2, motor_efficiency_percent=80,
        ecw_ds_m=1.2, et0_mm_day=4, target_yield_percent=90,
    )
    assert "metered_irrigation_parameters" not in payload


def test_complete_plan_form_passes_field_irrigation_application_parameters():
    base = load_example_payload("complete-plan")
    sector = base["sectors"][0]
    row = {
        "name": sector["name"],
        **sector["sector_parameters"],
        **base["soil_water_by_sector"][sector["name"]],
    }
    field_application = {
        "applied_volume_m3": 20,
        "irrigated_area_m2": 100,
        "soil_layers": [{
            "depth_m": 0.3,
            "moisture_before_m3_m3": 0.2,
            "moisture_after_m3_m3": 0.3,
        }],
    }
    payload = build_complete_plan_payload(
        base, sector_rows=[row],
        available_runtime_hours_per_day=6, planning_horizon_days=7,
        static_elevation_difference_m=3, upstream_pipe_length_m=30,
        upstream_pipe_diameter_m=0.04, hazen_williams_c=150,
        local_loss_coefficient=2, motor_efficiency_percent=80,
        ecw_ds_m=1.2, et0_mm_day=4, target_yield_percent=90,
        field_irrigation_application_parameters=field_application,
    )
    assert payload["field_irrigation_application_parameters"] == field_application


def test_complete_plan_form_removes_stale_field_irrigation_parameters():
    base = load_example_payload("complete-plan")
    base["field_irrigation_application_parameters"] = {"stale": True}
    sector = base["sectors"][0]
    row = {
        "name": sector["name"],
        **sector["sector_parameters"],
        **base["soil_water_by_sector"][sector["name"]],
    }
    payload = build_complete_plan_payload(
        base, sector_rows=[row],
        available_runtime_hours_per_day=6, planning_horizon_days=7,
        static_elevation_difference_m=3, upstream_pipe_length_m=30,
        upstream_pipe_diameter_m=0.04, hazen_williams_c=150,
        local_loss_coefficient=2, motor_efficiency_percent=80,
        ecw_ds_m=1.2, et0_mm_day=4, target_yield_percent=90,
    )
    assert "field_irrigation_application_parameters" not in payload


def test_complete_plan_form_passes_water_meter_accuracy_parameters():
    base = load_example_payload("complete-plan")
    sector = base["sectors"][0]
    row = {
        "name": sector["name"],
        **sector["sector_parameters"],
        **base["soil_water_by_sector"][sector["name"]],
    }
    meter_accuracy = {
        "meter_start_reading_m3": 100,
        "meter_end_reading_m3": 101.02,
        "reference_volume_m3": 1,
        "acceptable_error_percent": 2,
    }
    payload = build_complete_plan_payload(
        base, sector_rows=[row],
        available_runtime_hours_per_day=6, planning_horizon_days=7,
        static_elevation_difference_m=3, upstream_pipe_length_m=30,
        upstream_pipe_diameter_m=0.04, hazen_williams_c=150,
        local_loss_coefficient=2, motor_efficiency_percent=80,
        ecw_ds_m=1.2, et0_mm_day=4, target_yield_percent=90,
        water_meter_accuracy_parameters=meter_accuracy,
    )
    assert payload["water_meter_accuracy_parameters"] == meter_accuracy


def test_complete_plan_form_removes_stale_water_meter_accuracy_parameters():
    base = load_example_payload("complete-plan")
    base["water_meter_accuracy_parameters"] = {"stale": True}
    sector = base["sectors"][0]
    row = {
        "name": sector["name"],
        **sector["sector_parameters"],
        **base["soil_water_by_sector"][sector["name"]],
    }
    payload = build_complete_plan_payload(
        base, sector_rows=[row],
        available_runtime_hours_per_day=6, planning_horizon_days=7,
        static_elevation_difference_m=3, upstream_pipe_length_m=30,
        upstream_pipe_diameter_m=0.04, hazen_williams_c=150,
        local_loss_coefficient=2, motor_efficiency_percent=80,
        ecw_ds_m=1.2, et0_mm_day=4, target_yield_percent=90,
    )
    assert "water_meter_accuracy_parameters" not in payload


def test_complete_plan_form_maps_field_emitter_and_measured_pump_inputs():
    base = load_example_payload("complete-plan")
    sector = base["sectors"][0]
    row = {
        "name": sector["name"],
        **sector["sector_parameters"],
        **base["soil_water_by_sector"][sector["name"]],
    }
    emitter_measurements = {
        sector["name"]: [
            {"collected_volume_ml": 100.0, "collection_duration_minutes": 3.0, "position": "head", "lateral_id": "L1"},
            {"collected_volume_ml": 110.0, "collection_duration_minutes": 3.0, "position": "middle", "lateral_id": "L1"},
            {"collected_volume_ml": 120.0, "collection_duration_minutes": 3.0, "position": "tail", "lateral_id": "L1"},
        ]
    }
    measured_pump = {
        "measured_flow_m3_h": 3.2,
        "measured_total_dynamic_head_m": 24.0,
        "measured_electrical_input_power_kw": 1.1,
    }
    payload = build_complete_plan_payload(
        base, sector_rows=[row],
        available_runtime_hours_per_day=6, planning_horizon_days=7,
        static_elevation_difference_m=3, upstream_pipe_length_m=30,
        upstream_pipe_diameter_m=0.04, hazen_williams_c=150,
        local_loss_coefficient=2, motor_efficiency_percent=80,
        ecw_ds_m=1.2, et0_mm_day=4, target_yield_percent=90,
        emitter_flow_measurements_by_sector=emitter_measurements,
        measured_pump_parameters=measured_pump,
    )
    assert payload["emitter_flow_measurements_by_sector"] == emitter_measurements
    assert payload["measured_pump_parameters"] == measured_pump
    assert payload is not base


def test_complete_plan_form_removes_stale_field_measurements_when_disabled():
    base = load_example_payload("complete-plan")
    base["emitter_flow_measurements_by_sector"] = {"trees": []}
    base["measured_pump_parameters"] = {
        "measured_flow_m3_h": 1.0,
        "measured_total_dynamic_head_m": 10.0,
        "measured_electrical_input_power_kw": 0.5,
    }
    sector = base["sectors"][0]
    row = {
        "name": sector["name"],
        **sector["sector_parameters"],
        **base["soil_water_by_sector"][sector["name"]],
    }
    payload = build_complete_plan_payload(
        base, sector_rows=[row],
        available_runtime_hours_per_day=6, planning_horizon_days=7,
        static_elevation_difference_m=3, upstream_pipe_length_m=30,
        upstream_pipe_diameter_m=0.04, hazen_williams_c=150,
        local_loss_coefficient=2, motor_efficiency_percent=80,
        ecw_ds_m=1.2, et0_mm_day=4, target_yield_percent=90,
    )
    assert "emitter_flow_measurements_by_sector" not in payload
    assert "measured_pump_parameters" not in payload
    assert "emitter_flow_measurements_by_sector" in base
    assert "measured_pump_parameters" in base


def test_complete_plan_form_maps_root_zone_sensor_plans():
    base = load_example_payload("complete-plan")
    sector = base["sectors"][0]
    row = {
        "name": sector["name"],
        **sector["sector_parameters"],
        **base["soil_water_by_sector"][sector["name"]],
    }
    sensor_plans = {
        sector["name"]: {
            "sensor_readings": [
                {"measured_vwc": 0.20, "layer_thickness_m": 0.20},
                {"measured_vwc": 0.22, "layer_thickness_m": 0.20},
            ],
            "field_capacity_vwc": 0.30,
            "wilting_point_vwc": 0.15,
            "root_depth_m": 0.40,
            "depletion_fraction": 0.50,
            "irrigated_area_m2": 100.0,
            "application_efficiency_percent": 85.0,
            "sector_flow_lph": 400.0,
            "spatial_sensor_readings": [
                {"position": "near_emitter", "measured_vwc": 0.30, "represented_volume_m3": 0.05},
                {"position": "between_trees", "measured_vwc": 0.22, "represented_volume_m3": 0.05},
            ],
            "effective_root_zone_volume_m3": 0.10,
        }
    }
    payload = build_complete_plan_payload(
        base, sector_rows=[row],
        available_runtime_hours_per_day=6, planning_horizon_days=7,
        static_elevation_difference_m=3, upstream_pipe_length_m=30,
        upstream_pipe_diameter_m=0.04, hazen_williams_c=150,
        local_loss_coefficient=2, motor_efficiency_percent=80,
        ecw_ds_m=1.2, et0_mm_day=4, target_yield_percent=90,
        soil_moisture_sensor_plans_by_sector=sensor_plans,
    )
    assert payload["soil_moisture_sensor_plans_by_sector"] == sensor_plans


def test_complete_plan_form_removes_stale_root_zone_sensor_plans_when_disabled():
    base = load_example_payload("complete-plan")
    base["soil_moisture_sensor_plans_by_sector"] = {"trees": {"stale": True}}
    sector = base["sectors"][0]
    row = {
        "name": sector["name"],
        **sector["sector_parameters"],
        **base["soil_water_by_sector"][sector["name"]],
    }
    payload = build_complete_plan_payload(
        base, sector_rows=[row],
        available_runtime_hours_per_day=6, planning_horizon_days=7,
        static_elevation_difference_m=3, upstream_pipe_length_m=30,
        upstream_pipe_diameter_m=0.04, hazen_williams_c=150,
        local_loss_coefficient=2, motor_efficiency_percent=80,
        ecw_ds_m=1.2, et0_mm_day=4, target_yield_percent=90,
    )
    assert "soil_moisture_sensor_plans_by_sector" not in payload
    assert base["soil_moisture_sensor_plans_by_sector"] == {"trees": {"stale": True}}
