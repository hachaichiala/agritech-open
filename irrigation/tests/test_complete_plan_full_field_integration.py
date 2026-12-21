import json

import pytest

from irrigation.gui import load_example_payload, run_workflow
from irrigation.pages.complete_plan_dashboard import build_complete_plan_dashboard_data


def _all_optional_field_inputs():
    return {
        "emitter_flow_measurements_by_sector": {
            "trees": [
                {"collected_volume_ml": 100.0, "collection_duration_minutes": 3.0, "position": "head", "lateral_id": "L1"},
                {"collected_volume_ml": 100.0, "collection_duration_minutes": 3.0, "position": "middle", "lateral_id": "L1"},
                {"collected_volume_ml": 150.0, "collection_duration_minutes": 3.0, "position": "tail", "lateral_id": "L1"},
                {"collected_volume_ml": 150.0, "collection_duration_minutes": 3.0, "position": "tail", "lateral_id": "L2"},
            ]
        },
        "filter_pressure_trend_parameters": {
            "measurements": [
                {"date": "2026-01-01", "differential_pressure_bar": 0.10, "flow_m3_h": 5.0},
                {"date": "2026-01-08", "differential_pressure_bar": 0.20, "flow_m3_h": 5.1},
                {"date": "2026-01-15", "differential_pressure_bar": 0.30, "flow_m3_h": 5.0},
            ],
            "cleaning_threshold_bar": 0.40,
            "maximum_flow_variation_percent": 5.0,
        },
        "filter_cleaning_parameters": {
            "pre_cleaning_pressure_drop_bar": 0.60,
            "post_cleaning_pressure_drop_bar": 0.15,
            "acceptable_post_cleaning_pressure_drop_bar": 0.20,
        },
        "filter_backwash_parameters": {
            "backwash_flow_per_filter_lph": 1800,
            "backwash_duration_minutes": 5,
            "number_of_filters": 3,
            "backwash_mode": "sequential",
            "cycles_per_day": 2,
            "available_makeup_flow_lph": 900,
        },
        "measured_pump_parameters": {
            "measured_flow_m3_h": 10,
            "measured_total_dynamic_head_m": 20,
            "measured_electrical_input_power_kw": 1.5,
        },
        "fertigation_parameters": {
            "design": {
                "target_nutrient_mg_l": 100,
                "irrigation_flow_m3_h": 2,
                "fertilizer_nutrient_fraction": 0.46,
                "stock_solution_concentration_kg_l": 0.2,
                "irrigation_duration_hours": 3,
            },
            "injector_calibration": {
                "measured_stock_volume_l": 2,
                "measurement_duration_minutes": 30,
                "nominal_injector_flow_lph": 4,
                "acceptable_deviation_percent": 10,
            },
            "actual_delivery": {
                "stock_nutrient_concentration_mg_l": 80000,
                "measured_injector_flow_lph": 3,
                "irrigation_flow_m3_h": 3,
                "source_nutrient_concentration_mg_l": 20,
            },
        },
        "metered_irrigation_parameters": {
            "event": {
                "target_volume_m3": 20,
                "meter_start_m3": 100,
                "meter_end_m3": 120,
                "duration_minutes": 60,
                "planned_sector_flow_m3_h": 20,
                "acceptable_deviation_percent": 10,
            },
            "depth": {
                "irrigated_area_m2": 100,
                "target_net_depth_mm": 200,
                "application_efficiency_percent": 80,
                "acceptable_deviation_percent": 10,
            },
        },
        "field_irrigation_application_parameters": {
            "irrigated_area_m2": 100,
            "soil_layers": [
                {
                    "depth_m": 0.3,
                    "moisture_before_m3_m3": 0.20,
                    "moisture_after_m3_m3": 0.30,
                },
                {
                    "depth_m": 0.4,
                    "moisture_before_m3_m3": 0.18,
                    "moisture_after_m3_m3": 0.23,
                },
            ],
        },
        "water_meter_accuracy_parameters": {
            "meter_start_reading_m3": 200,
            "meter_end_reading_m3": 201.02,
            "reference_volume_m3": 1,
            "acceptable_error_percent": 2,
        },
    }


def test_complete_plan_runs_all_field_and_maintenance_assessments_together():
    payload = load_example_payload("complete-plan")
    payload.update(_all_optional_field_inputs())
    output = run_workflow(payload, workflow="complete-plan", language="en")

    expected_result_keys = (
        "filter_pressure_trend",
        "filter_cleaning_assessment",
        "filter_backwash_demand",
        "measured_pump_performance",
        "fertigation_design",
        "fertigation_injector_assessment",
        "actual_fertigation_assessment",
        "metered_irrigation_event",
        "metered_irrigation_depth",
        "field_irrigation_application",
        "water_meter_accuracy_assessment",
    )
    for key in expected_result_keys:
        assert output["result"][key] is not None
        assert output["report"][key] == output["result"][key]

    assert output["result"]["metered_irrigation_event"]["meter"]["measured_event_volume_m3"] == 20
    assert output["result"]["field_irrigation_application"]["applied_volume_m3"] == 20
    assert output["result"]["water_meter_accuracy_assessment"]["assessment"]["status"] == "within_tolerance"
    measured_emitters = output["result"]["field_emitter_uniformity_by_sector"]["trees"]
    assert measured_emitters["sample"]["emitter_count"] == 4
    assert measured_emitters["uniformity"]["low_quarter_discharge_uniformity_percent"] == 80.0
    reported_uniformity = output["report"]["sectors"][0]["emitter_flow_uniformity"]
    assert reported_uniformity["field_validation"] == "completed"
    assert reported_uniformity["field_measurement"]["uniformity"] == measured_emitters["uniformity"]

    dashboard = build_complete_plan_dashboard_data(output["result"], output["report"], language="en")
    for key in expected_result_keys:
        assert dashboard[key] == output["report"][key]
    evidence_rows = {row["assessment"]: row for row in dashboard["field_validation_summary"]}
    assert evidence_rows["Emitter discharge uniformity: trees"]["data_status"] == "Available"
    assert evidence_rows["Emitter discharge uniformity: trees"]["evidence_basis"] == "Field measurements"

    markdown = output["report"]["markdown"]
    for heading in (
        "Filter differential-pressure monitoring",
        "Filter cleaning effectiveness assessment",
        "Filter backwash water demand",
        "Fertigation design",
        "Metered irrigation event volume check",
        "Root-zone water balance after irrigation",
        "Water-meter accuracy calibration",
    ):
        assert heading in markdown

    json.dumps(output["report"])


def test_full_field_integration_report_supports_french_and_arabic():
    payload = load_example_payload("complete-plan")
    payload.update(_all_optional_field_inputs())
    french = run_workflow(payload, workflow="complete-plan", language="fr")
    arabic = run_workflow(payload, workflow="complete-plan", language="ar")

    assert "Conception de la fertigation" in french["report"]["markdown"]
    assert "Étalonnage de la précision du compteur d’eau" in french["report"]["markdown"]
    assert "تصميم التسميد مع مياه الري" in arabic["report"]["markdown"]
    assert "معايرة دقة عداد المياه" in arabic["report"]["markdown"]


def test_complete_plan_integrates_root_zone_sensor_layers_with_safe_calendar_and_reports():
    payload = load_example_payload("complete-plan")
    payload["soil_moisture_sensor_plans_by_sector"] = {
        "trees": {
            "sensor_readings": [
                {"measured_vwc": 0.35, "layer_thickness_m": 0.20},
                {"measured_vwc": 0.10, "layer_thickness_m": 0.20},
            ],
            "field_capacity_vwc": 0.30,
            "wilting_point_vwc": 0.15,
            "root_depth_m": 0.40,
            "depletion_fraction": 0.50,
            "irrigated_area_m2": 100.0,
            "application_efficiency_percent": 85.0,
            "sector_flow_lph": 400.0,
        }
    }

    output = run_workflow(payload, workflow="complete-plan", language="en")
    sensor_plan = output["result"]["soil_moisture_sensor_plans_by_sector"]["trees"]

    assert sensor_plan["sensor_aggregation"]["measured_root_zone_average_vwc"] == pytest.approx(0.225)
    assert sensor_plan["root_zone_average_decision"]["status"] == "irrigate"
    assert sensor_plan["decision"]["status"] == "verify_sensor"
    assert sensor_plan["irrigation_plan"]["status"] == "requires_sensor_verification"
    assert sensor_plan["irrigation_plan"]["gross_application_volume_l"] == 0.0
    assert sensor_plan["irrigation_plan"]["deferred_candidate"]["gross_application_volume_l"] > 0
    calendar = output["result"]["irrigation_calendar"]
    assert calendar["sensor_based_sector_decisions"]["trees"] == "verify_sensor"
    assert all(
        event["name"] != "trees"
        for day in calendar["calendar"]
        for event in day["sectors"]
    )
    assert output["report"]["soil_moisture_sensor_plans_by_sector"]["trees"] == sensor_plan
    assert "Root-zone soil-moisture sensor plans by sector" in output["report"]["markdown"]

    dashboard = build_complete_plan_dashboard_data(
        output["result"], output["report"], language="en"
    )
    assert dashboard["root_zone_sensor_rows"][0]["Decision"] == "verify_sensor"
    assert dashboard["root_zone_sensor_rows"][0]["Irrigation plan status"] == "requires_sensor_verification"
    evidence = next(
        row for row in dashboard["field_validation_summary"]
        if row["assessment"] == "Root-zone sensor irrigation plans"
    )
    assert evidence["data_status"] == "Available"
    assert evidence["evidence_basis"] == "Calculated from supplied inputs"
    json.dumps(output["report"], allow_nan=False)


def test_complete_plan_sensor_plan_report_supports_french_and_arabic():
    for language, heading in (
        ("fr", "Mesures des capteurs d’humidité du sol par secteur"),
        ("ar", "قراءات حساسات رطوبة التربة حسب القطاع"),
    ):
        payload = load_example_payload("complete-plan")
        payload["soil_moisture_sensor_plans_by_sector"] = {
            "trees": {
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
            }
        }
        output = run_workflow(payload, workflow="complete-plan", language=language)
        sensor_plan = output["result"]["soil_moisture_sensor_plans_by_sector"]["trees"]
        assert sensor_plan["decision"]["status"] == "irrigate"
        calendar = output["result"]["irrigation_calendar"]
        assert calendar["sensor_based_sector_decisions"]["trees"] == "irrigate"
        assert any(
            event["name"] == "trees"
            for day in calendar["calendar"]
            for event in day["sectors"]
        )
        assert heading in output["report"]["markdown"]
        assert output["report"]["soil_moisture_sensor_plans_by_sector"]["trees"]


def test_complete_plan_spatial_sensor_positions_gate_irrigation_when_wet_and_dry_zones_conflict():
    payload = load_example_payload("complete-plan")
    payload["soil_moisture_sensor_plans_by_sector"] = {
        "trees": {
            "sensor_readings": [
                {"measured_vwc": 0.20, "layer_thickness_m": 0.20},
                {"measured_vwc": 0.20, "layer_thickness_m": 0.20},
            ],
            "field_capacity_vwc": 0.30,
            "wilting_point_vwc": 0.15,
            "root_depth_m": 0.40,
            "depletion_fraction": 0.50,
            "irrigated_area_m2": 100.0,
            "application_efficiency_percent": 85.0,
            "sector_flow_lph": 400.0,
            "spatial_sensor_readings": [
                {"position": "near_emitter", "measured_vwc": 0.35, "represented_volume_m3": 0.06},
                {"position": "between_trees", "measured_vwc": 0.12, "represented_volume_m3": 0.04},
            ],
            "effective_root_zone_volume_m3": 0.10,
        }
    }

    output = run_workflow(payload, workflow="complete-plan", language="en")
    sensor_plan = output["result"]["soil_moisture_sensor_plans_by_sector"]["trees"]
    spatial = sensor_plan["sensor_aggregation"]["spatial_sensor_assessment"]

    assert sensor_plan["root_zone_average_decision"]["status"] == "irrigate"
    assert spatial["has_local_wet_zone"] is True
    assert spatial["has_local_dry_zone"] is True
    assert spatial["spatial_review_required"] is True
    assert sensor_plan["decision"]["status"] == "verify_sensor"
    assert sensor_plan["irrigation_plan"]["status"] == "requires_sensor_verification"
    assert sensor_plan["irrigation_plan"]["gross_application_volume_l"] == 0.0
    calendar = output["result"]["irrigation_calendar"]
    assert calendar["sensor_based_sector_decisions"]["trees"] == "verify_sensor"
    assert all(
        event["name"] != "trees"
        for day in calendar["calendar"]
        for event in day["sectors"]
    )
    assert "spatial review required=Yes" in output["report"]["markdown"]
    assert "spatial review required=Yes" in output["report"]["html"]
    dashboard = build_complete_plan_dashboard_data(
        output["result"], output["report"], language="en"
    )
    assert dashboard["root_zone_sensor_rows"][0]["Spatial review required"] is True



def test_complete_plan_raw_threshold_conflict_within_available_water_blocks_calendar_and_reaches_dashboard():
    payload = load_example_payload("complete-plan")
    payload["soil_moisture_sensor_plans_by_sector"] = {
        "trees": {
            "sensor_readings": [
                {"measured_vwc": 0.21, "layer_thickness_m": 0.20},
                {"measured_vwc": 0.24, "layer_thickness_m": 0.20},
            ],
            "field_capacity_vwc": 0.30,
            "wilting_point_vwc": 0.15,
            "root_depth_m": 0.40,
            "depletion_fraction": 0.50,
            "irrigated_area_m2": 100.0,
            "application_efficiency_percent": 85.0,
            "sector_flow_lph": 400.0,
        }
    }

    output = run_workflow(payload, workflow="complete-plan", language="en")
    sensor_plan = output["result"]["soil_moisture_sensor_plans_by_sector"]["trees"]
    aggregation = sensor_plan["sensor_aggregation"]

    assert all(
        layer["status"] == "within_available_water"
        for layer in aggregation["layer_conditions"]
    )
    assert [
        layer["raw_irrigation_threshold_reached"]
        for layer in aggregation["layer_conditions"]
    ] == [True, False]
    assert aggregation["raw_trigger_review_required"] is True
    assert aggregation["spatial_review_required"] is True
    assert sensor_plan["root_zone_average_decision"]["status"] == "irrigate"
    assert sensor_plan["decision"]["status"] == "verify_sensor"
    assert sensor_plan["irrigation_plan"]["status"] == "requires_sensor_verification"
    assert sensor_plan["irrigation_plan"]["gross_application_volume_l"] == 0.0

    calendar = output["result"]["irrigation_calendar"]
    assert calendar["sensor_based_sector_decisions"]["trees"] == "verify_sensor"
    assert all(
        event["name"] != "trees"
        for day in calendar["calendar"]
        for event in day["sectors"]
    )
    assert "RAW threshold review=Yes" in output["report"]["markdown"]

    dashboard = build_complete_plan_dashboard_data(
        output["result"], output["report"], language="en"
    )
    row = dashboard["root_zone_sensor_rows"][0]
    assert row["RAW threshold disagreement"] is True
    assert row["Spatial review required"] is True
    assert row["Irrigation plan status"] == "requires_sensor_verification"


def test_complete_plan_salinity_screening_inherits_sensor_verification_gate():
    payload = load_example_payload("complete-plan")
    payload["soil_moisture_sensor_plans_by_sector"] = {
        "trees": {
            "sensor_readings": [
                {"measured_vwc": 0.21, "layer_thickness_m": 0.20},
                {"measured_vwc": 0.24, "layer_thickness_m": 0.20},
            ],
            "field_capacity_vwc": 0.30,
            "wilting_point_vwc": 0.15,
            "root_depth_m": 0.40,
            "depletion_fraction": 0.50,
            "irrigated_area_m2": 100.0,
            "application_efficiency_percent": 85.0,
            "sector_flow_lph": 400.0,
        }
    }

    output = run_workflow(payload, workflow="complete-plan", language="en")
    result = output["result"]
    sensor_plan = result["soil_moisture_sensor_plans_by_sector"]["trees"]
    salinity_plan = result["salinity_plan"]
    salinity_sector = salinity_plan["schedule"]["sectors"][0]
    gate = salinity_plan["sensor_gate_assessment"]

    assert sensor_plan["decision"]["status"] == "verify_sensor"
    assert result["irrigation_calendar"]["sensor_based_sector_decisions"]["trees"] == "verify_sensor"
    assert salinity_sector["sensor_decision"] == "verify_sensor"
    assert salinity_sector["sensor_gate_status"] == "withheld_sensor_verification"
    assert salinity_sector["execution_scope"] == "screening_estimate_only_not_irrigation_calendar"
    assert gate["status"] == "sensor_review_required"
    assert gate["sector_counts"]["withheld_sensor_verification"] == 1
    assert result["decision_summary"]["salinity_irrigation_assessment"]["sensor_gate_assessment"] == gate
    assert any("must be resolved before field irrigation" in warning for warning in result["decision_summary"]["warnings"])
    assert salinity_sector["daily_water_requirement_l"] > 0
    assert json.dumps(output["report"], allow_nan=False)

def test_complete_plan_salinity_screening_distinguishes_missing_sensor_data():
    payload = load_example_payload("complete-plan")
    payload.pop("soil_moisture_sensor_plans_by_sector", None)
    payload.pop("sensor_based_sector_decisions", None)
    payload.pop("soil_moisture_assessments_by_sector", None)

    output = run_workflow(payload, workflow="complete-plan", language="en")
    salinity_plan = output["result"]["salinity_plan"]
    salinity_sector = salinity_plan["schedule"]["sectors"][0]
    gate = salinity_plan["sensor_gate_assessment"]

    assert salinity_sector["sensor_decision"] == "not_supplied"
    assert salinity_sector["sensor_gate_status"] == "sensor_data_not_supplied"
    assert gate["status"] == "sensor_data_not_supplied"
    assert gate["sector_counts"]["sensor_data_not_supplied"] == 1
    assert gate["sector_counts"]["no_sensor_block"] == 0
    assert salinity_sector["execution_scope"] == "screening_estimate_only_not_irrigation_calendar"
    assert salinity_sector["daily_water_requirement_l"] > 0
    assert json.dumps(output["report"], allow_nan=False)

def test_complete_plan_reports_measured_salt_load_and_paired_drainage_balance():
    payload = load_example_payload("complete-plan")
    payload["salt_load_parameters"] = {
        "total_dissolved_solids_mg_l": 1200,
        "irrigation_volume_m3": 18,
        "irrigated_area_m2": 100,
    }
    payload["salt_balance_parameters"] = {
        "irrigation_tds_mg_l": 1200,
        "irrigation_volume_m3": 18,
        "drainage_tds_mg_l": 2400,
        "drainage_volume_m3": 6,
        "irrigated_area_m2": 100,
    }

    output = run_workflow(payload, workflow="complete-plan", language="en")
    result = output["result"]
    load = result["salt_load_assessment"]
    balance = result["salt_balance_assessment"]

    assert load["status"] == "assessed"
    assert load["salt_load"]["dissolved_solids_mass_kg"] == 21.6
    assert balance["status"] == "assessed"
    assert balance["salt_balance"]["irrigation_salt_input_kg"] == 21.6
    assert balance["salt_balance"]["measured_drainage_salt_export_kg"] == 14.4
    assert balance["salt_balance"]["net_dissolved_solids_balance_kg"] == pytest.approx(7.2)
    assert output["report"]["salt_load_assessment"] == load
    assert output["report"]["salt_balance_assessment"] == balance
    assert "Field-measured salt mass balance" in output["report"]["markdown"]

    dashboard = build_complete_plan_dashboard_data(
        result, output["report"], language="en"
    )
    assert dashboard["salt_load_assessment"] == load
    assert dashboard["salt_balance_assessment"] == balance


def test_complete_plan_does_not_infer_tds_or_fake_balance_when_measurements_are_missing():
    payload = load_example_payload("complete-plan")
    payload["salt_load_parameters"] = {"irrigation_volume_m3": 18}
    payload["salt_balance_parameters"] = {
        "irrigation_tds_mg_l": 1200,
        "irrigation_volume_m3": 18,
        "drainage_tds_mg_l": 2400,
    }

    output = run_workflow(payload, workflow="complete-plan", language="en")
    load = output["result"]["salt_load_assessment"]
    balance = output["result"]["salt_balance_assessment"]

    assert load["status"] == "not_assessed_missing_required_measurements"
    assert load["missing_measurements"] == ["total_dissolved_solids_mg_l"]
    assert balance["status"] == "not_assessed_missing_required_measurements"
    assert balance["missing_measurements"] == ["drainage_volume_m3"]
    assert output["report"]["salt_load_assessment"] == load
    assert output["report"]["salt_balance_assessment"] == balance
    assert "Salt balance not assessed" in output["report"]["markdown"]



def test_complete_plan_marks_matching_salt_measurement_context_as_verified():
    payload = load_example_payload("complete-plan")
    context = {
        "accounting_period_start": "2026-11-01",
        "accounting_period_end": "2026-11-30",
        "field_boundary_id": "parcel-c",
    }
    payload["salt_balance_parameters"] = {
        "irrigation_tds_mg_l": 1200,
        "irrigation_volume_m3": 18,
        "drainage_tds_mg_l": 2400,
        "drainage_volume_m3": 6,
        "irrigation_measurement_context": context,
        "drainage_measurement_context": context.copy(),
    }

    output = run_workflow(payload, workflow="complete-plan", language="en")
    balance = output["result"]["salt_balance_assessment"]
    assert balance["status"] == "assessed"
    assert balance["measurement_context_status"] == (
        "verified_matching_period_and_field_boundary"
    )
    assert balance["measurement_context"]["irrigation"] == context
    assert balance["measurement_context"]["drainage"] == context
    assert output["report"]["salt_balance_assessment"] == balance
    dashboard = build_complete_plan_dashboard_data(
        output["result"], output["report"], language="en"
    )
    assert dashboard["salt_balance_assessment"]["measurement_context_status"] == (
        "verified_matching_period_and_field_boundary"
    )


def test_complete_plan_flags_salt_balance_without_measurement_context():
    payload = load_example_payload("complete-plan")
    payload["salt_balance_parameters"] = {
        "irrigation_tds_mg_l": 1200,
        "irrigation_volume_m3": 18,
        "drainage_tds_mg_l": 2400,
        "drainage_volume_m3": 6,
    }

    output = run_workflow(payload, workflow="complete-plan", language="en")
    balance = output["result"]["salt_balance_assessment"]
    assert balance["status"] == "assessed"
    assert balance["measurement_context_status"] == (
        "not_provided_user_attestation_required"
    )


def test_complete_plan_keeps_theoretical_drip_leaching_separate_from_calendar():
    payload = load_example_payload("complete-plan")
    base_output = run_workflow(payload, workflow="complete-plan", language="en")
    payload["leaching_parameters"] = {
        "irrigation_water_ec_ds_m": 1.2,
        "crop_max_soil_ec_ds_m": 4.0,
        "net_irrigation_depth_mm": 5.0,
        "irrigated_area_m2": 100.0,
        "application_efficiency_percent": 90.0,
        "sector_flow_lph": 1000.0,
    }

    output = run_workflow(payload, workflow="complete-plan", language="en")
    assessment = output["result"]["leaching_requirement_assessment"]
    assert assessment["status"] == "assessed"
    assert assessment["execution_scope"] == "screening_only_not_irrigation_calendar"
    assert assessment["leaching"]["required_leaching_fraction"] == pytest.approx(0.15)
    assert assessment["leaching"]["additional_net_leaching_depth_mm"] > 0
    assert assessment["application"]["gross_application_volume_l"] > 0
    assert output["result"]["irrigation_calendar"] == base_output["result"]["irrigation_calendar"]
    assert output["report"]["leaching_requirement_assessment"] == assessment
    assert "Drip leaching requirement estimate" in output["report"]["markdown"]
    dashboard = build_complete_plan_dashboard_data(
        output["result"], output["report"], language="en"
    )
    assert dashboard["leaching_requirement_assessment"] == assessment


def test_complete_plan_rejects_leaching_ec_mismatch_with_salinity_plan():
    payload = load_example_payload("complete-plan")
    payload["leaching_parameters"] = {
        "irrigation_water_ec_ds_m": 1.0,
        "crop_max_soil_ec_ds_m": 4.0,
        "net_irrigation_depth_mm": 5.0,
        "irrigated_area_m2": 100.0,
        "application_efficiency_percent": 90.0,
        "sector_flow_lph": 1000.0,
    }
    with pytest.raises(ValueError, match="must match salinity_parameters"):
        run_workflow(payload, workflow="complete-plan", language="en")


def test_complete_plan_integrates_crop_specific_leaching_without_sector_volume_or_calendar_changes():
    payload = load_example_payload("complete-plan")
    baseline = run_workflow(payload, workflow="complete-plan", language="en")
    payload["crop_salinity_parameters"] = {
        "ecw_ds_m": 1.2,
        "crops": [
            {"name": "orange"},
            {"name": "date_palm"},
            {"name": "mango", "target_ece_ds_m": 2.0},
        ],
        "target_yield_percent": 90,
    }

    for language, heading in (
        ("en", "Theoretical crop-specific leaching assessment"),
        ("fr", "Évaluation théorique du lessivage par culture"),
        ("ar", "التقييم النظري للغسل حسب المحصول"),
    ):
        output = run_workflow(payload, workflow="complete-plan", language=language)
        assessment = output["result"]["crop_salinity_assessment"]
        assert assessment["status"] == "assessed"
        assert assessment["execution_scope"] == "crop_specific_screening_only"
        assert assessment["volume_and_runtime_calculated"] is False
        crops = assessment["crops"]
        assert [crop["name"] for crop in crops] == ["orange", "date_palm", "mango"]
        assert crops[0]["target_root_zone_ece_ds_m"] == pytest.approx(2.3)
        assert crops[0]["profile_source"] == "FAO_29_Rev1_Table_4"
        assert crops[1]["target_root_zone_ece_ds_m"] == pytest.approx(6.8)
        assert crops[2]["profile_source"] == "user_supplied_crop_specific_target"
        assert crops[2]["target_root_zone_ece_ds_m"] == pytest.approx(2.0)
        assert "application" not in assessment
        assert output["result"]["irrigation_calendar"] == baseline["result"]["irrigation_calendar"]
        assert output["report"]["crop_salinity_assessment"] == assessment
        assert heading in output["report"]["markdown"]
        assert "Source du seuil ECe" in output["report"]["markdown"] or language != "fr"
        dashboard = build_complete_plan_dashboard_data(
            output["result"], output["report"], language=language
        )
        assert dashboard["crop_salinity_assessment"] == assessment


def test_complete_plan_crop_salinity_reports_missing_inputs_without_fabricating_results():
    payload = load_example_payload("complete-plan")
    payload["crop_salinity_parameters"] = {"crops": [{"name": "orange"}]}
    output = run_workflow(payload, workflow="complete-plan", language="en")
    assessment = output["result"]["crop_salinity_assessment"]
    assert assessment["status"] == "not_assessed_missing_required_inputs"
    assert assessment["missing_inputs"] == ["ecw_ds_m"]
    assert "crops" not in assessment
    assert output["report"]["crop_salinity_assessment"] == assessment


def test_complete_plan_crop_salinity_requires_ecw_to_match_shared_water_quality():
    payload = load_example_payload("complete-plan")
    payload["crop_salinity_parameters"] = {
        "ecw_ds_m": 1.0,
        "crops": [{"name": "orange"}],
    }
    with pytest.raises(ValueError, match="must match salinity_parameters"):
        run_workflow(payload, workflow="complete-plan", language="en")


def test_complete_plan_crop_salinity_does_not_guess_unknown_crop_tolerance():
    payload = load_example_payload("complete-plan")
    payload["crop_salinity_parameters"] = {
        "ecw_ds_m": 1.2,
        "crops": [{"name": "mango"}],
    }
    with pytest.raises(ValueError, match="No built-in FAO ECe profile"):
        run_workflow(payload, workflow="complete-plan", language="en")


def test_complete_plan_crop_salinity_flags_outside_equation_range_per_crop():
    payload = load_example_payload("complete-plan")
    payload.pop("salinity_parameters", None)
    payload.pop("water_quality_parameters", None)
    payload["crop_salinity_parameters"] = {
        "ecw_ds_m": 5.0,
        "crops": [{"name": "strawberry"}, {"name": "date_palm"}],
        "target_yield_percent": 100,
    }
    output = run_workflow(payload, workflow="complete-plan", language="en")
    crops = output["result"]["crop_salinity_assessment"]["crops"]
    assert crops[0]["required_leaching_fraction"] is None
    assert crops[0]["screening_status"] == "outside_equation_range_requires_alternative_assessment"
    assert crops[1]["screening_status"] == "within_equation_range"



@pytest.mark.parametrize(
    ("operating_flow_factor", "expected_flow_check"),
    [(1.0, "passed"), (1.25, "failed")],
)
def test_complete_plan_validates_network_pump_operating_flow_against_selected_sector(
    operating_flow_factor, expected_flow_check
):
    payload = load_example_payload("complete-plan")
    baseline = run_workflow(payload, workflow="complete-plan", language="en")
    sector_flow = baseline["result"]["sector_design"]["sectors"][0]["analysis"][
        "design_duty"
    ]["sector_design_flow_m3_s"]
    target_flow = sector_flow * operating_flow_factor

    pump_curve = payload["pump_data"]["pump_curve"]
    (flow_a, head_a), (flow_b, head_b) = pump_curve[0], pump_curve[1]
    pump_head_at_target = head_a + (
        (target_flow - flow_a) / (flow_b - flow_a)
    ) * (head_b - head_a)
    root_pressure_bar = pump_head_at_target * 0.0980665

    payload["network_pump_parameters"] = {
        "sector_name": "trees",
        "network_parameters": {
            "nodes": [{"id": "root", "demand_lph": sector_flow * 3600000.0}],
            "pipes": [],
            "root_node_id": "root",
            "sector_pressure_requirements": [
                {
                    "name": "trees",
                    "node_id": "root",
                    "minimum_pressure_bar": root_pressure_bar,
                }
            ],
        },
        "flow_rates_m3_s": [target_flow * 0.9, target_flow * 1.1],
        "static_elevation_difference_m": 0.0,
        "upstream_pipe_length_m": 0.0,
        "upstream_pipe_diameter_m": 0.04,
    }

    output = run_workflow(payload, workflow="complete-plan", language="en")
    network = output["result"]["network_pump_analysis"]
    check = network["operating_point_assessment"]["checks"][
        "selected_sector_flow_match"
    ]
    assert check["status"] == expected_flow_check
    assert network["operating_point_hydraulics"]["flow_m3_s"] == pytest.approx(
        target_flow, rel=1e-6
    )
    assert check["sector_design_flow_m3_s"] == pytest.approx(sector_flow)
    if expected_flow_check == "failed":
        assert "selected_sector_flow_match" in network["operating_point_assessment"]["failed_checks"]
        assert output["result"]["decision_summary"]["network_pump_assessment"]["status"] == "failed"
    else:
        assert check["flow_difference_percent"] <= check["tolerance_percent"]



def test_complete_plan_requires_network_pump_sector_selection_for_multiple_sectors():
    payload = load_example_payload("complete-plan")
    second_sector = dict(payload["sectors"][0])
    second_sector["name"] = "second_trees"
    payload["sectors"].append(second_sector)
    payload["soil_water_by_sector"]["second_trees"] = dict(
        payload["soil_water_by_sector"]["trees"]
    )
    payload["network_pump_parameters"] = {"network_parameters": {}}

    with pytest.raises(ValueError, match="sector_name is required"):
        run_workflow(payload, workflow="complete-plan", language="en")


def test_complete_plan_rejects_network_pump_sector_not_in_hydraulic_design():
    payload = load_example_payload("complete-plan")
    payload["network_pump_parameters"] = {
        "sector_name": "unknown_sector",
        "network_parameters": {},
    }

    with pytest.raises(ValueError, match="does not match a designed sector"):
        run_workflow(payload, workflow="complete-plan", language="en")


def test_complete_plan_rejects_conflicting_nested_and_shared_pump_data():
    payload = load_example_payload("complete-plan")
    payload["network_pump_parameters"] = {
        "sector_name": "trees",
        "pump_data": {"pump_curve": [[0.0001, 99.0], [0.0005, 50.0]]},
        "network_parameters": {},
    }

    with pytest.raises(ValueError, match="network_pump_parameters.pump_data must match"):
        run_workflow(payload, workflow="complete-plan", language="en")
