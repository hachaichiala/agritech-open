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
