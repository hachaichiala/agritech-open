import copy

import pytest

from irrigation.calculations.complete_plan_report import build_complete_plan_report


def _plan():
    return {
        "sector_design": {
            "sectors": [{
                "name": "orchard",
                "analysis": {"design_duty": {
                    "sector_design_flow_lph": 1200.0,
                    "sector_design_flow_m3_s": 0.000333,
                    "operating_flow_m3_s": 0.00033,
                    "flow_difference_percent": 0.9,
                    "operating_flow_matches_sector_design": True,
                    "all_emitters_within_pressure_range": True,
                }},
            }],
        },
        "soil_water_plan": {
            "summary": {
                "fits_available_runtime": True,
                "total_sequential_runtime_hours": 2.0,
                "shortest_estimated_irrigation_interval_days": 2.0,
                "longest_estimated_irrigation_interval_days": 3.0,
            },
            "sectors": [{
                "name": "orchard",
                "estimated_runtime_hours": 2.0,
                "soil_water_trigger": {"irrigation": {
                    "gross_application_volume_l": 1800.0,
                    "estimated_interval_days": 2.5,
                }},
            }],
        },
        "salinity_plan": {"schedule": {"sectors": [{
            "name": "orchard",
            "daily_water_requirement_l": 720.0,
            "runtime_hours": 0.6,
        }]}},
        "soil_water_salinity_reconciliation": {"summary": {
            "sector_count": 1,
            "salinity_daily_demand_higher_count": 1,
            "salinity_daily_demand_lower_count": 0,
            "within_relative_tolerance_count": 0,
            "not_comparable_count": 0,
        }},
        "irrigation_calendar": {"summary": {
            "total_irrigation_events": 4,
            "overloaded_days": [],
            "all_days_fit_available_runtime": True,
        }},
        "decision_summary": {
            "overall_hydraulic_status": "passed",
            "warnings": [],
            "network_pump_assessment": {
                "status": "passed",
                "sector_name": "orchard",
                "flow_difference_percent": 1.2,
                "operating_head_m": 24.5,
                "failed_checks": [],
            },
            "water_quality_assessment": {
                "salinity_restriction": "none",
                "sar": 1.2,
                "infiltration_restriction": None,
            },
            "depth_resolved_wetted_root_zone_assessment": {
                "status": "diagnostic_only",
                "irrigation_decision": "not_assessed",
                "depth_band_count": 2,
                "spatial_or_depth_review_required": True,
            },
        },
    }


def test_complete_plan_report_summarizes_integrated_sections():
    report = build_complete_plan_report(_plan())
    assert report["overall_hydraulic_status"] == "passed"
    assert report["sector_count"] == 1
    assert report["sectors"][0]["design_flow_lph"] == 1200.0
    assert report["water_quality_assessment"]["sar"] == 1.2
    assert report["soil_water_sectors"][0]["gross_application_volume_l"] == 1800.0
    assert report["salinity_sector_schedule"][0]["daily_water_requirement_l"] == 720.0
    assert report["soil_water_salinity_reconciliation"]["sector_count"] == 1
    assert report["network_pump_assessment"]["operating_head_m"] == 24.5
    assert "مطابقة خطة مياه التربة مع خطة الملوحة" in report["markdown"]
    assert "مطابقة الشبكة والمضخة" in report["markdown"]
    assert report["depth_resolved_wetted_root_zone_assessment"]["irrigation_decision"] == "not_assessed"
    assert "تقرير فني متكامل" in report["markdown"]
    assert report["html"].startswith("<!doctype html>")
    assert 'lang="ar" dir="rtl"' in report["html"]
    assert "تقرير فني متكامل" in report["html"]
    assert "جودة المياه والملوحة" in report["markdown"]
    assert '"sector_count": 1' in report["json"]


@pytest.mark.parametrize("value", [None, [], "invalid"])
def test_complete_plan_report_rejects_non_object(value):
    with pytest.raises(ValueError, match="must be a dictionary"):
        build_complete_plan_report(value)


def test_complete_plan_report_requires_integrated_sections():
    with pytest.raises(ValueError, match="requires sector_design"):
        build_complete_plan_report({"sector_design": {}})

def test_complete_plan_report_html_escapes_untrusted_values():
    plan = _plan()
    plan["sector_design"]["sectors"][0]["name"] = "<script>alert(1)</script>"
    report = build_complete_plan_report(plan)
    assert "<script>alert(1)</script>" not in report["html"]
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in report["html"]


@pytest.mark.parametrize("language,expected,html_language,direction", [
    ("ar", "الحالة العامة", 'lang="ar"', 'dir="rtl"'),
    ("fr", "État général", 'lang="fr"', 'dir="ltr"'),
    ("en", "Overall status", 'lang="en"', 'dir="ltr"'),
])
def test_complete_plan_report_supports_arabic_french_and_english(language, expected, html_language, direction):
    report = build_complete_plan_report(_plan(), language=language)
    assert expected in report["markdown"]
    assert html_language in report["html"]
    assert direction in report["html"]
    assert report["language"] == language


def test_complete_plan_report_rejects_unsupported_language():
    with pytest.raises(ValueError, match="language must be one of"):
        build_complete_plan_report(_plan(), language="es")



def test_complete_plan_report_formats_share_data_without_embedding_html_in_json():
    report = build_complete_plan_report(_plan())
    structured = __import__("json").loads(report["json"])

    assert structured["sector_count"] == report["sector_count"]
    assert structured["sectors"] == report["sectors"]
    assert "JSON preserves source numeric precision" in report["markdown"]
    assert "JSON preserves source numeric precision" in report["html"]
    assert "html" not in structured
    assert "markdown" not in structured
    assert "<!doctype html>" not in report["json"]
    assert "1,200.00" in report["markdown"]
    assert "1,200.00" in report["html"]
    assert "<table>" in report["html"]
    assert "<th scope=\"col\">" in report["html"]
    assert "<pre>" not in report["html"]


def test_complete_plan_report_preserves_false_zero_and_warning_across_formats():
    plan = _plan()
    duty = plan["sector_design"]["sectors"][0]["analysis"]["design_duty"]
    duty["operating_flow_matches_sector_design"] = False
    duty["flow_difference_percent"] = 0
    plan["decision_summary"]["warnings"] = ["Review sector pressure"]

    report = build_complete_plan_report(plan)
    structured = __import__("json").loads(report["json"])

    assert structured["sectors"][0]["operating_flow_matches_sector_design"] is False
    assert structured["sectors"][0]["flow_difference_percent"] == 0
    assert "Review sector pressure" in report["markdown"]
    assert "Review sector pressure" in report["html"]
    assert "False" in report["markdown"] or "Non" in report["markdown"]


def test_complete_plan_report_html_uses_language_direction_and_escapes_table_values():
    plan = _plan()
    plan["sector_design"]["sectors"][0]["name"] = "<b>orchard</b>"
    report = build_complete_plan_report(plan, language="en")

    assert 'lang="en" dir="ltr"' in report["html"]
    assert "&lt;b&gt;orchard&lt;/b&gt;" in report["html"]
    assert "<b>orchard</b>" not in report["html"]
    assert "Design flow (L/h)" in report["html"]


def test_complete_plan_report_includes_full_pump_npsh_pressure_and_water_chemistry_details():
    plan = _plan()
    plan["network_pump_analysis"] = {
        "pump_analysis": {
            "operating_point": {
                "flow_m3_s": 0.00033,
                "flow_lph": 1188.0,
                "pump_head_m": 26.0,
                "system_head_m": 25.8,
            },
            "power": {
                "hydraulic_power_w": 83.5,
                "shaft_power_w": 139.2,
                "electrical_input_power_w": 174.0,
                "pump_efficiency_percent": 60.0,
                "motor_efficiency_percent": 80.0,
            },
        },
        "operating_point_hydraulics": {
            "available_root_pressure_bar": 2.1,
            "required_root_pressure_bar": 2.0,
            "upstream_friction_loss_m": 1.2,
            "upstream_local_loss_m": 0.3,
            "filtration_loss_m": 0.8,
        },
        "operating_point_assessment": {
            "checks": {
                "minimum_node_pressure": {"status": "passed"},
                "maximum_pipe_velocity": {"status": "not_assessed"},
            },
        },
        "npsh_analysis": {
            "available_npsh_m": 7.2,
            "required_npsh_m": 3.4,
            "npsh_margin_m": 3.8,
            "meets_npsh_requirement": True,
            "atmospheric_pressure_bar_absolute": 1.01,
            "vapor_pressure_bar_absolute": 0.023,
            "static_suction_head_m": 1.0,
            "suction_losses_m": 0.4,
        },
    }
    plan["water_quality_assessment"] = {
        "ecw_ds_m_at_25_c": 1.35,
        "salinity_restriction": "slight_to_moderate",
        "sar": 4.2,
        "infiltration_restriction": "none",
        "infiltration_assessment_basis": "drip_preliminary_screen_only",
        "method": "fao_ayers_westcot_1985_table_1_screening",
        "specific_ion_toxicity": {
            "sodium": {"restriction": "none", "input_meq_l": 3.0},
            "chloride": {"restriction": "slight", "input_meq_l": 4.0},
            "boron": {"restriction": "none", "input_mg_l": 0.2},
        },
    }

    report = build_complete_plan_report(plan)
    structured = __import__("json").loads(report["json"])

    assert structured["network_pump_analysis"] == plan["network_pump_analysis"]
    assert structured["pump_operating_point"]["flow_lph"] == 1188.0
    assert structured["pump_power"]["electrical_input_power_w"] == 174.0
    assert structured["npsh_analysis"]["npsh_margin_m"] == 3.8
    assert structured["water_quality_assessment"] == plan["water_quality_assessment"]
    for expected in (
        "NPSHa المتاح",
        "NPSHr المطلوب",
        "هامش NPSH",
        "القدرة الكهربائية الداخلة",
        "ضغط الجذر المتاح",
        "فاقد الترشيح",
        "ECw عند 25°C",
        "الكلوريد",
        "البورون",
        "not_assessed",
    ):
        assert expected in report["markdown"]
        assert expected in report["html"]


def test_complete_plan_report_marks_npsh_comparison_unassessed_without_manufacturer_npshr():
    plan = _plan()
    plan["network_pump_analysis"] = {
        "npsh_analysis": {
            "available_npsh_m": 6.5,
            "required_npsh_m": None,
            "npsh_margin_m": None,
            "meets_npsh_requirement": None,
        }
    }
    report = build_complete_plan_report(plan)

    assert "قيمة NPSHr غير متاحة للمقارنة" in report["markdown"]
    assert "6.500" in report["markdown"]
    assert "غير مستوفى" not in report["markdown"]



def test_complete_plan_report_includes_modeled_emitter_uniformity_and_field_validation():
    plan = _plan()
    analysis = plan["sector_design"]["sectors"][0]["analysis"]
    analysis["sector_analysis"] = {
        "emitter_type": "non_compensating",
        "manifold_converged": True,
        "minimum_emitter_pressure_bar": 0.82,
        "maximum_emitter_pressure_bar": 1.14,
        "emitter_flow_distribution": {
            "low_quarter_distribution_uniformity_percentage": 91.5,
            "minimum_to_maximum_flow_ratio_percentage": 84.0,
            "minimum_flow_lph": 1.68,
            "maximum_flow_lph": 2.0,
        },
    }

    report = build_complete_plan_report(plan)
    sector = report["sectors"][0]
    uniformity = sector["emitter_flow_uniformity"]
    structured = __import__("json").loads(report["json"])

    assert uniformity["status"] == "modeled"
    assert uniformity["low_quarter_distribution_uniformity_percent"] == 91.5
    assert uniformity["minimum_to_maximum_flow_ratio_percent"] == 84.0
    assert uniformity["minimum_emitter_pressure_bar"] == 0.82
    assert uniformity["maximum_emitter_pressure_bar"] == 1.14
    assert uniformity["field_measurement_required"] is True
    assert "Field measurements are required" in uniformity["limitations"]
    assert structured["sectors"][0]["emitter_flow_uniformity"] == uniformity
    assert "91.50" in report["markdown"]
    assert "91.50" in report["html"]


def test_complete_plan_report_keeps_field_measurements_separate_from_hydraulic_estimates():
    plan = _plan()
    plan["field_emitter_uniformity_by_sector"] = {
        "orchard": {
            "sample": {"emitter_count": 4, "minimum_flow_lph": 2.0, "maximum_flow_lph": 3.0},
            "uniformity": {
                "mean_emitter_flow_lph": 2.5,
                "low_quarter_discharge_uniformity_percent": 80.0,
                "flow_coefficient_of_variation_percent": 20.0,
            },
            "measurements": [
                {"sample_number": 1, "position": "head", "measured_flow_lph": 2.0},
                {"sample_number": 2, "position": "middle", "measured_flow_lph": 2.0},
                {"sample_number": 3, "position": "tail", "measured_flow_lph": 3.0},
                {"sample_number": 4, "position": "tail", "measured_flow_lph": 3.0},
            ],
        }
    }

    report = build_complete_plan_report(plan)
    uniformity = report["sectors"][0]["emitter_flow_uniformity"]
    assert uniformity["low_quarter_distribution_uniformity_percent"] is None
    assert uniformity["field_measurement_required"] is False
    assert uniformity["field_validation"] == "completed"
    assert uniformity["field_measurement"]["uniformity"]["low_quarter_discharge_uniformity_percent"] == 80.0
    assert "80.00" in report["markdown"]
    assert "80.00" in report["html"]


def test_complete_plan_report_does_not_assume_perfect_uniformity_without_model_data():
    plan = _plan()
    plan["sector_design"]["sectors"][0]["analysis"]["sector_analysis"] = {
        "emitter_type": "pressure_compensating",
        "minimum_emitter_pressure_bar": 0.9,
        "maximum_emitter_pressure_bar": 1.1,
    }

    uniformity = build_complete_plan_report(plan)["sectors"][0]["emitter_flow_uniformity"]
    assert uniformity["status"] == "not_estimated"
    assert uniformity["low_quarter_distribution_uniformity_percent"] is None
    assert uniformity["minimum_to_maximum_flow_ratio_percent"] is None
    assert uniformity["field_measurement_required"] is True


def test_complete_plan_report_displays_sensor_calibration_fit_metrics():
    plan = _plan()
    plan["soil_moisture_sensor_plans_by_sector"] = {
        "orchard": {
            "sensor_aggregation": {
                "measured_root_zone_average_vwc": 0.22,
                "sensor_layers": [{"measured_vwc": 0.22}],
            },
            "decision": {"status": "monitor"},
            "irrigation_plan": {
                "status": "not_due",
                "gross_application_volume_l": 0,
                "estimated_runtime_hours": 0,
            },
            "sensor_calibration_assessment": {
                "status": "applied",
                "equation": {"slope": 0.001, "intercept": 0.0},
                "fit": {
                    "sample_count": 5,
                    "r_squared": 0.98,
                    "root_mean_square_error_vwc": 0.012,
                },
            },
        }
    }
    report = build_complete_plan_report(plan, language="en")
    assert "Calibration: status=applied" in report["markdown"]
    assert "samples=5" in report["markdown"]


@pytest.mark.parametrize("language,expected", [
    ("ar", "يلزم التحقق من جودة المعايرة"),
    ("fr", "Vérification de l’étalonnage requise"),
    ("en", "Calibration review is required"),
])
def test_complete_plan_report_exposes_calibration_review_reasons(language, expected):
    plan = _plan()
    plan["soil_moisture_sensor_plans_by_sector"] = {
        "orchard": {
            "sensor_aggregation": {"measured_root_zone_average_vwc": 0.22, "sensor_layers": []},
            "decision": {"status": "verify_sensor"},
            "irrigation_plan": {"status": "requires_sensor_verification", "gross_application_volume_l": 0},
            "sensor_calibration_assessment": {
                "status": "review_required",
                "scope": "individual_sensors",
                "sensors": {
                    "near_emitter": {"fit": {
                        "sample_count": 3, "r_squared": 0.0,
                        "root_mean_square_error_vwc": 0.08,
                    }},
                },
                "review_reasons": [
                    "Sensor 'near_emitter' calibration has zero or negative R-squared."
                ],
            },
        }
    }
    result = build_complete_plan_report(plan, language=language)
    assert expected in result["markdown"]
    assert "zero or negative R-squared" in result["markdown"]
    assert expected in result["html"]


def test_complete_plan_report_lists_each_sensor_calibration_separately():
    plan = _plan()
    plan["soil_moisture_sensor_plans_by_sector"] = {
        "orchard": {
            "sensor_aggregation": {
                "measured_root_zone_average_vwc": 0.22,
                "sensor_layers": [{"measured_vwc": 0.22}],
            },
            "decision": {"status": "monitor"},
            "irrigation_plan": {"status": "not_due"},
            "sensor_calibration_assessment": {
                "status": "applied",
                "scope": "individual_sensors",
                "sensors": {
                    "near_emitter": {"fit": {
                        "sample_count": 4, "r_squared": 0.99,
                        "root_mean_square_error_vwc": 0.01,
                    }},
                    "between_trees": {"fit": {
                        "sample_count": 5, "r_squared": 0.97,
                        "root_mean_square_error_vwc": 0.02,
                    }},
                },
            },
        }
    }
    report = build_complete_plan_report(plan, language="en")
    assert "Sensor near_emitter" in report["markdown"]
    assert "Sensor between_trees" in report["markdown"]


@pytest.mark.parametrize("language,expected", [
    ("ar", "تفاوت الرطوبة بين المواقع"),
    ("fr", "Variation spatiale"),
    ("en", "Spatial variation"),
])
def test_complete_plan_report_displays_spatial_sensor_variation(language, expected):
    plan = _plan()
    plan["soil_moisture_sensor_plans_by_sector"] = {
        "orchard": {
            "sensor_aggregation": {
                "measured_root_zone_average_vwc": 0.22,
                "sensor_layers": [{"measured_vwc": 0.22}],
                "spatial_sensor_assessment": {
                    "spatial_review_required": False,
                    "sensor_vwc_spread": 0.08,
                    "available_water_fraction_spread": 0.5333,
                },
            },
            "decision": {"status": "monitor"},
            "irrigation_plan": {"status": "not_due"},
        }
    }
    report = build_complete_plan_report(plan, language=language)
    assert expected in report["markdown"]
    assert "0.0800" in report["markdown"]
    assert expected in report["html"]


@pytest.mark.parametrize("language,expected", [
    ("ar", "مراجعة عتبة RAW"),
    ("fr", "vérification du seuil RAW"),
    ("en", "RAW threshold review"),
])
def test_complete_plan_report_uses_aggregated_raw_trigger_review_flags(language, expected):
    plan = _plan()
    plan["soil_moisture_sensor_plans_by_sector"] = {
        "orchard": {
            "sensor_aggregation": {
                "measured_root_zone_average_vwc": 0.225,
                "sensor_layers": [{"measured_vwc": 0.225}],
                "spatial_review_required": True,
                "raw_trigger_review_required": True,
                "spatial_sensor_assessment": {
                    "spatial_review_required": False,
                    "sensor_vwc_spread": 0.03,
                    "available_water_fraction_spread": 0.20,
                },
            },
            "decision": {"status": "verify_sensor"},
            "irrigation_plan": {"status": "requires_sensor_verification"},
        }
    }

    report = build_complete_plan_report(plan, language=language)

    assert expected in report["markdown"]



@pytest.mark.parametrize("language,expected_label", [
    ("ar", "هامش NPSH الأدنى المطلوب للمشروع (م)"),
    ("fr", "Marge NPSH minimale requise par le projet (m)"),
    ("en", "Project minimum NPSH margin (m)"),
])
def test_complete_plan_report_exposes_project_npsh_margin(language, expected_label):
    plan = _plan()
    plan["network_pump_analysis"] = {
        "npsh_analysis": {
            "available_npsh_m": 8.0,
            "required_npsh_m": 4.0,
            "npsh_margin_m": 4.0,
            "minimum_npsh_margin_m": 5.0,
            "meets_npsh_requirement": True,
            "meets_npsh_margin_requirement": False,
            "atmospheric_pressure_bar_absolute": 1.01325,
            "vapor_pressure_bar_absolute": 0.02339,
            "static_suction_head_m": 2.0,
            "suction_losses_m": 1.0,
        },
        "operating_point_assessment": {
            "checks": {
                "npsh_adequacy": {
                    "status": "failed",
                    "minimum_margin_m": 5.0,
                    "meets_minimum_margin": False,
                }
            }
        },
    }

    report = build_complete_plan_report(plan, language=language)
    assert report["npsh_analysis"]["minimum_npsh_margin_m"] == pytest.approx(5.0)
    assert expected_label in report["markdown"]


def test_complete_plan_report_lists_each_upstream_filter_and_valve_loss_in_all_languages():
    plan = _plan()
    plan["network_pump_analysis"] = {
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
    }
    expected = {
        "ar": ("فاقد كل مرشح أو صمام أو مكون متسلسل", "dirty_filter", "control_valve"),
        "fr": ("Perte de charge de chaque filtre", "dirty_filter", "control_valve"),
        "en": ("Head loss for each filter", "dirty_filter", "control_valve"),
    }

    for language, (heading, filter_name, valve_name) in expected.items():
        report = build_complete_plan_report(plan, language=language)
        assert heading in report["markdown"]
        assert filter_name in report["markdown"]
        assert valve_name in report["markdown"]
        assert "2.750" in report["markdown"]

def test_complete_plan_report_marks_incomplete_field_uniformity_as_unverified():
    plan = _plan()
    plan["field_emitter_uniformity_by_sector"] = {
        "orchard": {
            "sample": {"emitter_count": 4},
            "uniformity": {
                "low_quarter_discharge_uniformity_percent": 80.0,
                "flow_coefficient_of_variation_percent": 20.0,
            },
            "measurements": [
                {"position": "tail", "measured_flow_lph": 2.0},
                {"position": "tail", "measured_flow_lph": 2.1},
                {"position": "tail", "measured_flow_lph": 2.2},
                {"position": "tail", "measured_flow_lph": 2.3},
            ],
        }
    }

    report = build_complete_plan_report(plan)
    uniformity = report["sectors"][0]["emitter_flow_uniformity"]

    assert uniformity["field_validation"] == "incomplete"
    assert uniformity["field_measurement_required"] is True
    assert uniformity["field_measurement"]["sample"]["emitter_count"] == 4
    assert "80.00" not in report["markdown"]
    assert "غير مكتمل" in report["markdown"]
    assert "غير مكتمل" in report["html"]
    assert "Incomplet" in build_complete_plan_report(plan, language="fr")["markdown"]
    assert "Incomplete" in build_complete_plan_report(plan, language="en")["markdown"]


def test_complete_plan_report_localizes_sector_pump_compatibility_statuses():
    expected = {
        "ar": ("نتائج توافق المضخة حسب القطاع", "فاشل"),
        "fr": ("Compatibilité de la pompe par secteur", "Échec"),
        "en": ("Pump compatibility by sector", "Failed"),
    }
    for language, (heading, status) in expected.items():
        plan = _plan()
        plan["decision_summary"]["network_pump_assessment"][
            "sector_design_flow_assessments"
        ] = [{
            "sector_name": "orchard",
            "status": "failed",
            "design_flow_lph": 1200.0,
            "actual_sector_flow_lph": 1100.0,
            "operating_flow_lph": 900.0,
            "flow_difference_percent": 25.0,
            "available_pressure_bar": 0.8,
            "minimum_required_pressure_bar": 1.0,
            "pressure_margin_bar": -0.2,
        }]
        report = build_complete_plan_report(plan, language=language)
        assert heading in report["markdown"]
        assert status in report["markdown"]
        assert "25.0" in report["markdown"]


@pytest.mark.parametrize(
    ("language", "expected"),
    [
        ("ar", {"passed": "ناجح", "failed": "فاشل", "partially_assessed": "تقييم جزئي"}),
        ("fr", {"passed": "Conforme", "failed": "Échec", "partially_assessed": "Évaluation partielle"}),
        ("en", {"passed": "Passed", "failed": "Failed", "partially_assessed": "Partially assessed"}),
    ],
)
def test_complete_plan_report_localizes_overall_and_network_status(language, expected):
    for status, label in expected.items():
        plan = copy.deepcopy(_plan())
        plan["decision_summary"]["overall_hydraulic_status"] = status
        plan["decision_summary"]["network_pump_assessment"]["status"] = status

        report = build_complete_plan_report(plan, language=language)

        assert f"Hydraulic status: {label}" in report["markdown"] if language == "en" else (
            label in report["markdown"]
        )
        assert label in report["html"]
        assert report["overall_hydraulic_status"] == status
        assert report["network_pump_assessment"]["status"] == status
        assert status in report["json"]
        assert label in report["markdown"]


def test_arabic_report_localizes_boolean_sector_checks():
    plan = copy.deepcopy(_plan())
    duty = plan["sector_design"]["sectors"][0]["analysis"]["design_duty"]
    duty["operating_flow_matches_sector_design"] = False
    duty["all_emitters_within_pressure_range"] = False

    report = build_complete_plan_report(plan, language="ar")

    assert "| لا | لا |" in report["markdown"]
    assert "True" not in report["markdown"]
    assert "False" not in report["markdown"]



def test_complete_plan_report_preserves_source_precision_and_documents_display_rounding():
    plan = _plan()
    duty = plan["sector_design"]["sectors"][0]["analysis"]["design_duty"]
    duty["sector_design_flow_lph"] = 1200.123456
    duty["operating_flow_m3_s"] = 0.000333456789
    duty["flow_difference_percent"] = 0.0049

    report = build_complete_plan_report(plan, language="en")
    structured = __import__("json").loads(report["json"])
    sector = structured["sectors"][0]

    assert sector["design_flow_lph"] == 1200.123456
    assert sector["operating_flow_m3_s"] == 0.000333456789
    assert sector["flow_difference_percent"] == 0.0049
    assert "1,200.12" in report["markdown"]
    assert "0.000333" in report["markdown"]
    assert "0.00" in report["markdown"]
    assert "1,200.12" in report["html"]
    assert "0.000333" in report["html"]
    assert "0.00" in report["html"]
    assert structured["sectors"] == report["sectors"]
