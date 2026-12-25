import pytest

from irrigation.gui import load_example_payload, run_workflow
from irrigation.pages.complete_plan_dashboard import build_complete_plan_dashboard_data
from irrigation.calculations.complete_plan_input import CompletePlanInput


def _measured_pump_parameters():
    return {
        "measured_flow_m3_h": 10.0,
        "measured_total_dynamic_head_m": 20.0,
        "measured_electrical_input_power_kw": 1.5,
    }


def test_complete_plan_integrates_measured_pump_efficiency_into_report_and_dashboard():
    payload = load_example_payload("complete-plan")
    payload["measured_pump_parameters"] = _measured_pump_parameters()
    output = run_workflow(payload, workflow="complete-plan", language="en")

    measured = output["result"]["measured_pump_performance"]
    assert measured["performance"]["wire_to_water_efficiency_percent"] == pytest.approx(36.3209259)
    assert measured["performance"]["specific_energy_consumption_kwh_per_m3"] == pytest.approx(0.15)
    assert output["report"]["measured_pump_performance"] == measured
    assert "Field measurement of pump performance" in output["report"]["markdown"]

    dashboard = build_complete_plan_dashboard_data(output["result"], output["report"])
    assert dashboard["measured_pump_performance"] == measured


def test_complete_plan_reports_measured_pump_assessment_as_optional_when_absent():
    output = run_workflow(
        load_example_payload("complete-plan"),
        workflow="complete-plan",
        language="en",
    )
    assert output["result"]["measured_pump_performance"] is None
    assert output["report"]["measured_pump_performance"] is None
    dashboard = build_complete_plan_dashboard_data(output["result"], output["report"])
    assert dashboard["measured_pump_performance"] is None


@pytest.mark.parametrize("parameters", [
    {},
    {"measured_flow_m3_h": 10.0, "measured_total_dynamic_head_m": 20.0,
     "measured_electrical_input_power_kw": 1.5, "unexpected": 1},
])
def test_complete_plan_input_validates_measured_pump_parameter_fields(parameters):
    payload = {
        "sectors": [{"name": "trees", "sector_parameters": {"emitter_flow_lph": 2}}],
        "upstream_system_parameters": {"flow_rates_m3_s": [0.0001, 0.0002]},
        "pump_data": {"pump_curve": [[0.0001, 20], [0.0002, 15]]},
        "pressure_range": {"minimum_bar": 1, "maximum_bar": 4},
        "soil_water_by_sector": {"trees": {"root_depth_m": 0.5}},
        "available_runtime_hours_per_day": 6,
        "planning_horizon_days": 7,
        "measured_pump_parameters": parameters,
    }
    with pytest.raises(ValueError, match="measured_pump_parameters"):
        CompletePlanInput.from_mapping(payload)

def test_complete_plan_pump_operating_point_matches_report_and_dashboard():
    output = run_workflow(
        load_example_payload("complete-plan"),
        workflow="complete-plan",
        language="en",
    )
    result = output["result"]
    report = output["report"]
    network_analysis = result["network_pump_analysis"]
    expected_point = network_analysis["pump_analysis"]["operating_point"]
    expected_hydraulics = network_analysis["operating_point_hydraulics"]
    expected_assessment = network_analysis["operating_point_assessment"]

    assert report["pump_operating_point"] == expected_point
    assert report["network_pump_analysis"]["operating_point_hydraulics"] == expected_hydraulics
    assert report["network_pump_analysis"]["operating_point_assessment"] == expected_assessment

    dashboard = build_complete_plan_dashboard_data(result, report)
    assert dashboard["pump_operating_point"] == expected_point
    assert dashboard["network_pump_hydraulics"] == expected_hydraulics
    assert dashboard["pump_operating_assessment"] == expected_assessment
    assert dashboard["pump_power"] == report["pump_power"]
    assert dashboard["pump_operating_point"]["flow_m3_s"] == pytest.approx(
        dashboard["network_pump_hydraulics"]["flow_m3_s"]
    )
    assert dashboard["pump_operating_point"]["pump_head_m"] == pytest.approx(
        dashboard["network_pump_hydraulics"]["pump_head_m"]
    )
