"""Tests for the Complete Plan results dashboard page."""

from irrigation.gui import load_example_payload, run_workflow
from irrigation.pages.complete_plan_dashboard import build_complete_plan_dashboard_data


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
        "warnings": [],
    }
    dashboard = build_complete_plan_dashboard_data({"irrigation_calendar": {"calendar": []}}, report)

    assert dashboard["calendar"] == []
    assert dashboard["salinity"] is None
    assert dashboard["water_quality"] is None
    assert dashboard["network_pump"] is None


def test_complete_plan_dashboard_rejects_non_object_inputs():
    import pytest

    with pytest.raises(ValueError, match="must be objects"):
        build_complete_plan_dashboard_data([], {})
