import pytest

from irrigation.gui import load_example_payload, run_workflow
from irrigation.pages.complete_plan_dashboard import build_complete_plan_dashboard_data
from irrigation.calculations.complete_plan_input import CompletePlanInput


def _filter_trend_parameters():
    return {
        "measurements": [
            {"date": "2026-01-01", "differential_pressure_bar": 0.10, "flow_m3_h": 5.0},
            {"date": "2026-01-08", "differential_pressure_bar": 0.20, "flow_m3_h": 5.1},
            {"date": "2026-01-15", "differential_pressure_bar": 0.30, "flow_m3_h": 5.0},
        ],
        "cleaning_threshold_bar": 0.40,
        "maximum_flow_variation_percent": 5.0,
    }


def _filter_cleaning_parameters():
    return {
        "pre_cleaning_pressure_drop_bar": 0.60,
        "post_cleaning_pressure_drop_bar": 0.15,
        "acceptable_post_cleaning_pressure_drop_bar": 0.20,
    }


def test_complete_plan_integrates_filter_trend_and_cleaning_into_report_and_dashboard():
    payload = load_example_payload("complete-plan")
    payload["filter_pressure_trend_parameters"] = _filter_trend_parameters()
    payload["filter_cleaning_parameters"] = _filter_cleaning_parameters()
    output = run_workflow(payload, workflow="complete-plan", language="en")

    trend = output["result"]["filter_pressure_trend"]
    cleaning = output["result"]["filter_cleaning_assessment"]
    assert trend["trend"]["status"] == "increasing_pressure_drop"
    assert trend["trend"]["projected_days_to_cleaning_threshold"] == pytest.approx(7.0)
    assert cleaning["assessment"]["cleaning_status"] == "cleaning_effective"
    assert output["report"]["filter_pressure_trend"] == trend
    assert output["report"]["filter_cleaning_assessment"] == cleaning
    assert "Filter differential-pressure monitoring" in output["report"]["markdown"]
    assert "Filter cleaning effectiveness assessment" in output["report"]["markdown"]

    dashboard = build_complete_plan_dashboard_data(output["result"], output["report"])
    assert dashboard["filter_pressure_trend"] == trend
    assert dashboard["filter_cleaning_assessment"] == cleaning


def test_complete_plan_keeps_filter_assessments_optional_when_not_supplied():
    output = run_workflow(load_example_payload("complete-plan"), workflow="complete-plan", language="en")
    assert output["result"]["filter_pressure_trend"] is None
    assert output["result"]["filter_cleaning_assessment"] is None
    assert output["report"]["filter_pressure_trend"] is None
    assert output["report"]["filter_cleaning_assessment"] is None
    dashboard = build_complete_plan_dashboard_data(output["result"], output["report"])
    assert dashboard["filter_pressure_trend"] is None
    assert dashboard["filter_cleaning_assessment"] is None


@pytest.mark.parametrize("field,parameters", [
    ("filter_pressure_trend_parameters", {"cleaning_threshold_bar": 0.4}),
    ("filter_cleaning_parameters", {"pre_cleaning_pressure_drop_bar": 0.6}),
])
def test_complete_plan_validates_filter_assessment_parameter_fields(field, parameters):
    payload = {
        "sectors": [{"name": "trees", "sector_parameters": {"emitter_flow_lph": 2}}],
        "upstream_system_parameters": {"flow_rates_m3_s": [0.0001, 0.0002]},
        "pump_data": {"pump_curve": [[0.0001, 20], [0.0002, 15]]},
        "pressure_range": {"minimum_bar": 1, "maximum_bar": 4},
        "soil_water_by_sector": {"trees": {"root_depth_m": 0.5}},
        "available_runtime_hours_per_day": 6,
        "planning_horizon_days": 7,
        field: parameters,
    }
    with pytest.raises(ValueError, match=field):
        CompletePlanInput.from_mapping(payload)
