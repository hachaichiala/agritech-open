"""Tests for the Complete Plan results dashboard page."""

from irrigation.gui import load_example_payload, run_workflow
from irrigation.pages.complete_plan_dashboard import (
    build_complete_plan_dashboard_data,
    build_emitter_uniformity_display_rows,
    build_sector_pump_compatibility_display_rows,
    localize_hydraulic_status,
    hydraulic_status_notice,
    _LABELS,
)


def test_complete_plan_dashboard_maps_engine_results_without_recalculation():
    output = run_workflow(
        load_example_payload("complete-plan"),
        workflow="complete-plan",
        language="ar",
    )
    dashboard = build_complete_plan_dashboard_data(output["result"], output["report"])

    assert len(dashboard["sectors"]) == output["report"]["sector_count"]
    assert dashboard["soil_sectors"] == output["report"]["soil_water_sectors"]
    assert dashboard["calendar_summary"] == output["report"]["irrigation_calendar_summary"]
    assert dashboard["warnings"] == output["report"]["warnings"]
    assert dashboard["water_quality"] == output["report"]["water_quality_assessment"]
    assert dashboard["network_pump"] == output["report"]["network_pump_assessment"]
    assert dashboard["reconciliation"] == output["report"]["soil_water_salinity_reconciliation"]
    assert dashboard["wetted_root_zone"] == output["report"]["drip_wetted_root_zone_assessment"]
    assert dashboard["depth_resolved"] == output["report"]["depth_resolved_wetted_root_zone_assessment"]


def test_complete_plan_dashboard_handles_optional_assessments_and_calendar():
    report = {
        "sectors": [],
        "soil_water_sectors": [],
        "salinity_sector_schedule": [],
        "irrigation_calendar_summary": {},
        "soil_water_summary": {},
        "salinity_assessment": None,
        "water_quality_assessment": None,
        "network_pump_assessment": None,
        "npsh_analysis": None,
        "soil_water_salinity_reconciliation": None,
        "drip_wetted_root_zone_assessment": None,
        "depth_resolved_wetted_root_zone_assessment": None,
        "warnings": [],
    }
    dashboard = build_complete_plan_dashboard_data({"irrigation_calendar": {"calendar": []}}, report)

    assert dashboard["calendar"] == []
    assert dashboard["salinity"] is None
    assert dashboard["water_quality"] is None
    assert dashboard["network_pump"] is None
    assert dashboard["npsh_analysis"] is None
    assert dashboard["reconciliation"] is None
    assert dashboard["wetted_root_zone"] is None
    assert dashboard["depth_resolved"] is None


def test_complete_plan_dashboard_rejects_non_object_inputs():
    import pytest

    with pytest.raises(ValueError, match="must be objects"):
        build_complete_plan_dashboard_data([], {})



def test_complete_plan_dashboard_preserves_false_and_zero_diagnostics():
    report = {
        "sectors": [],
        "soil_water_sectors": [],
        "salinity_sector_schedule": [],
        "irrigation_calendar_summary": {
            "total_irrigation_events": 0,
            "all_days_fit_available_runtime": False,
            "overloaded_days": [3],
        },
        "soil_water_summary": {"fits_available_runtime": False},
        "salinity_assessment": None,
        "water_quality_assessment": None,
        "network_pump_assessment": None,
        "soil_water_salinity_reconciliation": {
            "status": "mismatch",
            "matched": False,
            "unmatched_sectors": ["orchard"],
        },
        "drip_wetted_root_zone_assessment": {
            "status": "diagnostic_only",
            "irrigation_decision": "not_assessed",
        },
        "depth_resolved_wetted_root_zone_assessment": {
            "status": "diagnostic_only",
            "depth_bands": [],
        },
        "warnings": [],
    }
    dashboard = build_complete_plan_dashboard_data({}, report)

    assert dashboard["calendar_summary"]["total_irrigation_events"] == 0
    assert dashboard["calendar_summary"]["all_days_fit_available_runtime"] is False
    assert dashboard["soil_summary"]["fits_available_runtime"] is False
    assert dashboard["reconciliation"]["matched"] is False
    assert dashboard["wetted_root_zone"]["irrigation_decision"] == "not_assessed"
    assert dashboard["depth_resolved"]["status"] == "diagnostic_only"



def test_complete_plan_dashboard_exposes_emitter_uniformity_rows():
    report = {
        "sectors": [{
            "name": "orchard",
            "emitter_flow_uniformity": {
                "status": "modeled",
                "low_quarter_distribution_uniformity_percent": 92.0,
                "minimum_to_maximum_flow_ratio_percent": 85.0,
                "field_measurement_required": True,
            },
        }],
    }
    dashboard = build_complete_plan_dashboard_data({}, report)

    assert dashboard["emitter_uniformity"] == [{
        "name": "orchard",
        "status": "modeled",
        "low_quarter_distribution_uniformity_percent": 92.0,
        "minimum_to_maximum_flow_ratio_percent": 85.0,
        "field_measurement_required": True,
    }]


def test_emitter_uniformity_dashboard_columns_are_localized_and_distinguish_estimates():
    sectors = [
        {
            "name": "orchard",
            "emitter_flow_uniformity": {
                "status": "modeled",
                "low_quarter_distribution_uniformity_percent": 91.5,
                "minimum_to_maximum_flow_ratio_percent": 84.0,
                "minimum_emitter_flow_lph": 1.68,
                "maximum_emitter_flow_lph": 2.0,
                "minimum_emitter_pressure_bar": 0.82,
                "maximum_emitter_pressure_bar": 1.14,
                "field_measurement_required": True,
            },
        },
        {
            "name": "vegetables",
            "emitter_flow_uniformity": {
                "status": "not_estimated",
                "field_measurement_required": True,
            },
        },
    ]

    arabic = build_emitter_uniformity_display_rows(sectors, _LABELS["ar"])
    french = build_emitter_uniformity_display_rows(sectors, _LABELS["fr"])
    english = build_emitter_uniformity_display_rows(sectors, _LABELS["en"])

    assert arabic[0]["مصدر التقييم"] == "تقدير هيدروليكي"
    assert arabic[0]["DU للربع الأدنى (%)"] == 91.5
    assert arabic[0]["التحقق الحقلي"] == "قياس ميداني مطلوب"
    assert arabic[1]["مصدر التقييم"] == "غير مقدّر"
    assert french[0]["Source de l’évaluation"] == "Estimation hydraulique"
    assert french[1]["Source de l’évaluation"] == "Non estimé"
    assert english[0]["Assessment source"] == "Hydraulic estimate"
    assert english[1]["Assessment source"] == "Not estimated"

def test_complete_plan_report_reads_real_non_compensating_sector_model_output():
    payload = load_example_payload("complete-plan")
    parameters = payload["sectors"][0]["sector_parameters"]
    parameters.update({
        "emitter_type": "non_compensating",
        "reference_emitter_flow_lph": 2.0,
        "reference_emitter_pressure_bar": 1.5,
        "discharge_exponent": 0.5,
    })
    output = run_workflow(payload, workflow="complete-plan", language="ar")
    model = output["result"]["sector_design"]["sectors"][0]["analysis"]["sector_analysis"]
    uniformity = output["report"]["sectors"][0]["emitter_flow_uniformity"]

    assert model["manifold_converged"] is True
    assert uniformity["status"] == "modeled"
    assert uniformity["source"] == "hydraulic_model"
    assert uniformity["low_quarter_distribution_uniformity_percent"] == model["emitter_flow_distribution"]["low_quarter_distribution_uniformity_percentage"]
    assert uniformity["minimum_to_maximum_flow_ratio_percent"] == model["emitter_flow_distribution"]["minimum_to_maximum_flow_ratio_percentage"]
    assert uniformity["minimum_emitter_flow_lph"] == model["emitter_flow_distribution"]["minimum_flow_lph"]
    assert uniformity["maximum_emitter_flow_lph"] == model["emitter_flow_distribution"]["maximum_flow_lph"]
    assert uniformity["field_measurement_required"] is True


def test_dashboard_rows_show_measured_du_and_sample_count():
    sectors = [{
        "name": "orchard",
        "emitter_flow_uniformity": {
            "status": "modeled",
            "field_validation": "completed",
            "field_measurement_required": False,
            "field_measurement": {
                "sample": {"emitter_count": 4},
                "uniformity": {
                    "low_quarter_discharge_uniformity_percent": 80.0,
                    "flow_coefficient_of_variation_percent": 20.0,
                },
            },
        },
    }]
    rows = build_emitter_uniformity_display_rows(sectors, _LABELS["ar"])
    assert rows[0]["التحقق الحقلي"] == "قياسات ميدانية مدخلة"
    assert rows[0]["DU الحقلي (%)"] == 80.0
    assert rows[0]["معامل الاختلاف الحقلي (%)"] == 20.0
    assert rows[0]["عدد القياسات"] == 4


def test_complete_plan_dashboard_builds_field_validation_summary_with_evidence_basis():
    report = {
        "measured_pump_performance": {"performance": {"status": "measured"}},
        "filter_pressure_trend": None,
        "filter_cleaning_assessment": {"assessment": {"status": "effective"}},
        "filter_backwash_demand": {"daily": {}},
        "fertigation_design": {"rates": {}},
        "fertigation_injector_assessment": None,
        "actual_fertigation_assessment": {"delivered_concentration": {}},
        "metered_irrigation_event": {"meter": {}},
        "metered_irrigation_depth": None,
        "field_irrigation_application": {"soil_layers": []},
        "water_meter_accuracy_assessment": {"assessment": {}},
    }
    arabic = build_complete_plan_dashboard_data({}, report, language="ar")
    french = build_complete_plan_dashboard_data({}, report, language="fr")
    english = build_complete_plan_dashboard_data({}, report, language="en")

    rows = arabic["field_validation_summary"]
    by_name = {row["assessment"]: row for row in rows}
    assert len(rows) == 24
    assert by_name["أداء المضخة من القياسات الحقلية"]["data_status"] == "متوفر"
    assert by_name["أداء المضخة من القياسات الحقلية"]["evidence_basis"] == "قياسات ميدانية"
    assert by_name["متابعة ضغط المرشح"]["data_status"] == "لم تُدخل بيانات"
    assert by_name["احتياجات مياه الغسيل العكسي"]["evidence_basis"] == "حساب من المدخلات"
    assert by_name["كفاية ضغط السحب NPSH"]["evidence_basis"] == "تقدير هيدروليكي"
    assert by_name["تركيز التسميد الفعلي"]["evidence_basis"] == "نتيجة مشتقة من قياسات"
    assert by_name["تقييم جودة المياه"]["data_status"] == "لم تُدخل بيانات"
    assert by_name["كتلة الأملاح المقاسة"]["data_status"] == "لم تُدخل بيانات"
    assert by_name["موازنة الأملاح المقاسة"]["data_status"] == "لم تُدخل بيانات"
    assert by_name["تشخيص منطقة الجذور المبتلة"]["evidence_basis"] == "تشخيص وصفي"
    assert french["field_validation_summary"][0]["data_status"] == "Disponible"
    assert english["field_validation_summary"][0]["assessment"] == "Pump performance from field measurements"
    assert any(row["assessment"] == "Measured irrigation salt load" for row in english["field_validation_summary"])
    assert any(row["assessment"] == "Theoretical drip leaching requirement" and row["evidence_basis"] == "Calculated from supplied inputs" for row in english["field_validation_summary"])


def test_complete_plan_validation_summary_distinguishes_field_and_hydraulic_emitter_evidence():
    report = {
        "sectors": [
            {
                "name": "orchard",
                "emitter_flow_uniformity": {
                    "status": "modeled",
                    "field_measurement": None,
                },
            },
            {
                "name": "vegetables",
                "emitter_flow_uniformity": {
                    "status": "not_estimated",
                    "field_measurement_required": True,
                },
            },
            {
                "name": "greenhouse",
                "emitter_flow_uniformity": {
                    "status": "modeled",
                    "field_validation": "completed",
                    "field_measurement": {
                        "uniformity": {"low_quarter_discharge_uniformity_percent": 90.0}
                    },
                },
            },
        ]
    }
    rows = build_complete_plan_dashboard_data({}, report, language="en")["field_validation_summary"]
    by_name = {row["assessment"]: row for row in rows}
    assert by_name["Emitter discharge uniformity: orchard"]["evidence_basis"] == "Hydraulic model estimate"
    assert by_name["Emitter discharge uniformity: vegetables"]["data_status"] == "Not estimated"
    assert by_name["Emitter discharge uniformity: greenhouse"]["data_status"] == "Available"
    assert by_name["Emitter discharge uniformity: greenhouse"]["evidence_basis"] == "Field measurements"


def test_complete_plan_dashboard_does_not_mark_empty_assessment_objects_as_available():
    report = {
        "measured_pump_performance": {},
        "water_quality_assessment": {},
        "salinity_assessment": None,
        "sectors": [],
    }
    rows = build_complete_plan_dashboard_data({}, report, language="en")["field_validation_summary"]
    by_name = {row["assessment"]: row for row in rows}
    assert by_name["Pump performance from field measurements"]["data_status"] == "Data not supplied"
    assert by_name["Water-quality assessment"]["data_status"] == "Data not supplied"
    assert by_name["Salinity and leaching assessment"]["data_status"] == "Data not supplied"


def test_dashboard_does_not_treat_empty_emitter_uniformity_as_field_measurement():
    report = {
        "sectors": [{
            "name": "orchard",
            "emitter_flow_uniformity": {
                "status": "modeled",
                "field_measurement": {"uniformity": {}},
            },
        }]
    }
    rows = build_complete_plan_dashboard_data({}, report, language="en")["field_validation_summary"]
    evidence = next(row for row in rows if row["assessment"] == "Emitter discharge uniformity: orchard")
    assert evidence["evidence_basis"] == "Hydraulic model estimate"


def test_dashboard_exposes_aggregated_spatial_raw_and_calibration_review_flags():
    report = {
        "sectors": [],
        "soil_water_sensor_plans_by_sector": None,
        "soil_moisture_sensor_plans_by_sector": {
            "orchard": {
                "sensor_aggregation": {
                    "measured_root_zone_average_vwc": 0.225,
                    "sensor_layers": [{"measured_vwc": 0.225}],
                    "spatial_review_required": True,
                    "raw_trigger_review_required": True,
                    "spatial_sensor_assessment": {
                        "spatial_review_required": False,
                    },
                },
                "sensor_calibration_assessment": {"status": "review_required"},
                "decision": {"status": "verify_sensor"},
                "irrigation_plan": {
                    "status": "requires_sensor_verification",
                    "gross_application_volume_l": 0.0,
                    "estimated_runtime_hours": 0.0,
                },
            }
        },
    }

    for language, spatial_label, raw_label, calibration_label in [
        ("ar", "تتطلب القراءات المكانية مراجعة", "اختلاف عتبة الري RAW", "حالة معايرة الحساسات"),
        ("fr", "Révision spatiale requise", "Désaccord sur le seuil RAW", "État de l’étalonnage des capteurs"),
        ("en", "Spatial review required", "RAW threshold disagreement", "Sensor calibration status"),
    ]:
        dashboard = build_complete_plan_dashboard_data({}, report, language=language)
        row = dashboard["root_zone_sensor_rows"][0]
        assert row[spatial_label] is True
        assert row[raw_label] is True
        assert row[calibration_label] == "review_required"
        assert row[_LABELS[language]["sensor_status"]] == "requires_sensor_verification"


def test_dashboard_preserves_false_sensor_review_flags():
    report = {
        "sectors": [],
        "soil_moisture_sensor_plans_by_sector": {
            "orchard": {
                "sensor_aggregation": {
                    "sensor_layers": [{"measured_vwc": 0.25}],
                    "spatial_review_required": False,
                    "raw_trigger_review_required": False,
                    "spatial_sensor_assessment": {"spatial_review_required": True},
                },
                "decision": {"status": "monitor"},
                "irrigation_plan": {"status": "not_due"},
            }
        },
    }

    dashboard = build_complete_plan_dashboard_data({}, report, language="en")
    row = dashboard["root_zone_sensor_rows"][0]

    assert row["Spatial review required"] is False
    assert row["RAW threshold disagreement"] is False
    assert row["Sensor calibration status"] == "not_supplied"


def test_complete_plan_dashboard_exposes_upstream_filter_and_valve_loss_breakdown():
    result = {"irrigation_calendar": {"calendar": []}}
    report = {
        "sectors": [],
        "network_pump_analysis": {
            "operating_point_hydraulics": {
                "upstream_series_component_loss_m": 2.75,
                "upstream_series_component_assessment": {
                    "components": [
                        {"name": "dirty_filter", "estimated_head_loss_m": 2.0},
                        {"name": "control_valve", "estimated_head_loss_m": 0.75},
                    ],
                    "total_head_loss_m": 2.75,
                },
            }
        },
    }

    dashboard = build_complete_plan_dashboard_data(result, report, language="en")
    hydraulics = dashboard["network_pump_hydraulics"]
    assert hydraulics["upstream_series_component_loss_m"] == 2.75
    assert [
        item["name"]
        for item in hydraulics["upstream_series_component_assessment"]["components"]
    ] == ["dirty_filter", "control_valve"]

def test_dashboard_does_not_display_du_from_incomplete_field_sample():
    sectors = [{
        "name": "orchard",
        "emitter_flow_uniformity": {
            "status": "modeled",
            "field_validation": "incomplete",
            "field_measurement_required": True,
            "field_measurement": {
                "sample": {"emitter_count": 4},
                "uniformity": {"low_quarter_discharge_uniformity_percent": 80.0},
            },
        },
    }]

    rows = build_emitter_uniformity_display_rows(sectors, _LABELS["en"])
    assert rows[0]["Field validation"] == "Incomplete field measurements"
    assert rows[0]["Field DU (%)"] is None


def test_sector_pump_compatibility_dashboard_rows_are_localized():
    assessment = {
        "checks": {
            "sector_design_duties": {
                "sectors": [
                    {
                        "sector_name": "orchard",
                        "status": "passed",
                        "design_flow_lph": 1200.0,
                        "actual_sector_flow_lph": 1199.0,
                        "operating_flow_lph": 1198.0,
                        "flow_difference_percent": 0.17,
                        "available_pressure_bar": 1.32,
                        "design_inlet_pressure_bar": 1.3,
                        "minimum_required_pressure_bar": 1.0,
                        "minimum_emitter_pressure_bar": 1.1,
                        "maximum_emitter_pressure_bar": 1.8,
                        "maximum_allowed_pressure_bar": 4.0,
                        "pressure_margin_bar": 0.12,
                    },
                    {
                        "sector_name": "vegetables",
                        "status": "failed",
                        "design_flow_lph": 800.0,
                        "actual_sector_flow_lph": 800.0,
                        "operating_flow_lph": 650.0,
                        "flow_difference_percent": 18.75,
                        "available_pressure_bar": 0.8,
                        "design_inlet_pressure_bar": 1.3,
                        "minimum_required_pressure_bar": 1.0,
                        "minimum_emitter_pressure_bar": 0.8,
                        "maximum_emitter_pressure_bar": 1.4,
                        "maximum_allowed_pressure_bar": 4.0,
                        "pressure_margin_bar": -0.2,
                    },
                    {
                        "sector_name": "palms",
                        "status": "not_assessed",
                        "design_flow_lph": 500.0,
                        "operating_flow_lph": None,
                        "flow_difference_percent": None,
                        "pressure_margin_bar": None,
                    },
                ],
            },
        },
    }

    arabic = build_sector_pump_compatibility_display_rows(
        assessment, _LABELS["ar"]
    )
    french = build_sector_pump_compatibility_display_rows(
        assessment, _LABELS["fr"]
    )
    english = build_sector_pump_compatibility_display_rows(
        assessment, _LABELS["en"]
    )

    assert arabic[0]["حالة التوافق"] == "ناجح"
    assert arabic[1]["حالة التوافق"] == "فاشل"
    assert arabic[2]["حالة التوافق"] == "غير مقيم"
    assert french[0]["État"] == "Conforme"
    assert french[1]["État"] == "Échec"
    assert french[2]["État"] == "Non évalué"
    assert english[0]["Status"] == "Passed"
    assert english[1]["Status"] == "Failed"
    assert english[2]["Status"] == "Not assessed"
    assert english[0]["Calculated flow at available pressure (L/h)"] == 1199.0
    assert english[0]["Available inlet pressure (bar)"] == 1.32
    assert english[0]["Design inlet pressure (bar)"] == 1.3
    assert english[0]["Minimum emitter pressure (bar)"] == 1.0
    assert english[0]["Actual minimum emitter pressure (bar)"] == 1.1
    assert english[0]["Actual maximum emitter pressure (bar)"] == 1.8
    assert english[0]["Maximum allowed emitter pressure (bar)"] == 4.0
    assert english[2]["Operating flow (L/h)"] is None


def test_overall_hydraulic_status_is_localized_and_not_confused_with_execution_success():
    expected = {
        "ar": {
            "passed": "ناجح",
            "failed": "فاشل",
            "partially_assessed": "تقييم جزئي",
            None: "غير مقيم",
        },
        "fr": {
            "passed": "Conforme",
            "failed": "Échec",
            "partially_assessed": "Évaluation partielle",
            None: "Non évalué",
        },
        "en": {
            "passed": "Passed",
            "failed": "Failed",
            "partially_assessed": "Partially assessed",
            None: "Not assessed",
        },
    }

    for language, statuses in expected.items():
        labels = _LABELS[language]
        for status, translated in statuses.items():
            assert localize_hydraulic_status(status, labels) == translated

    assert _LABELS["ar"]["hydraulic_failed_message"] != _LABELS["ar"]["success"]
    assert _LABELS["fr"]["hydraulic_partial_message"] != _LABELS["fr"]["success"]
    assert _LABELS["en"]["hydraulic_unknown_message"] != _LABELS["en"]["success"]

    for language in ("ar", "fr", "en"):
        labels = _LABELS[language]
        assert hydraulic_status_notice("passed", labels)[0] == "success"
        assert hydraulic_status_notice("failed", labels)[0] == "error"
        assert hydraulic_status_notice("partially_assessed", labels)[0] == "warning"
        assert hydraulic_status_notice(None, labels)[0] == "info"



def test_complete_plan_dashboard_numeric_values_match_report_json_without_recalculation():
    import json

    output = run_workflow(
        load_example_payload("complete-plan"),
        workflow="complete-plan",
        language="en",
    )
    structured_report = json.loads(output["report"]["json"])
    dashboard = build_complete_plan_dashboard_data(
        output["result"], output["report"], language="en"
    )

    assert structured_report["sectors"] == output["report"]["sectors"]
    assert dashboard["sectors"] == structured_report["sectors"]
    assert dashboard["soil_sectors"] == structured_report["soil_water_sectors"]
    assert dashboard["calendar_summary"] == structured_report["irrigation_calendar_summary"]
    assert dashboard["pump_operating_point"] == structured_report["pump_operating_point"]
    assert dashboard["pump_power"] == structured_report["pump_power"]
