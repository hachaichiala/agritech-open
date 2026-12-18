import pytest

from irrigation.calculations.complete_plan_input import CompletePlanInput
from irrigation.gui import load_example_payload, run_workflow
from irrigation.pages.complete_plan_dashboard import build_complete_plan_dashboard_data


def _metered_parameters():
    return {
        "event": {
            "target_volume_m3": 2.0,
            "meter_start_m3": 125.4,
            "meter_end_m3": 127.2,
            "duration_minutes": 30,
            "planned_sector_flow_m3_h": 3.6,
            "acceptable_deviation_percent": 10,
        },
        "depth": {
            "irrigated_area_m2": 1000,
            "target_net_depth_mm": 8,
            "application_efficiency_percent": 80,
            "acceptable_deviation_percent": 10,
        },
    }


def test_complete_plan_integrates_metered_event_and_applied_depth():
    payload = load_example_payload("complete-plan")
    payload["metered_irrigation_parameters"] = _metered_parameters()
    output = run_workflow(payload, workflow="complete-plan", language="en")

    event = output["result"]["metered_irrigation_event"]
    depth = output["result"]["metered_irrigation_depth"]
    assert event["meter"]["measured_event_volume_m3"] == pytest.approx(1.8)
    assert event["operation"]["measured_average_flow_m3_h"] == pytest.approx(3.6)
    assert event["operation"]["status"] == "within_tolerance"
    assert event["flow_comparison"]["flow_difference_percent"] == pytest.approx(0)
    assert depth["inputs"]["measured_volume_m3"] == pytest.approx(1.8)
    assert depth["application"]["gross_applied_depth_mm"] == pytest.approx(1.8)
    assert depth["application"]["estimated_net_depth_mm"] == pytest.approx(1.44)
    assert depth["application"]["status"] == "under_applied"

    assert output["report"]["metered_irrigation_event"] == event
    assert output["report"]["metered_irrigation_depth"] == depth
    assert "Metered irrigation event volume check" in output["report"]["markdown"]
    assert "Irrigation depth calculated from metered volume" in output["report"]["markdown"]
    dashboard = build_complete_plan_dashboard_data(output["result"], output["report"])
    assert dashboard["metered_irrigation_event"] == event
    assert dashboard["metered_irrigation_depth"] == depth


def test_complete_plan_keeps_metered_irrigation_assessments_optional():
    output = run_workflow(load_example_payload("complete-plan"), workflow="complete-plan", language="en")
    assert output["result"]["metered_irrigation_event"] is None
    assert output["result"]["metered_irrigation_depth"] is None
    assert output["report"]["metered_irrigation_event"] is None
    assert output["report"]["metered_irrigation_depth"] is None


@pytest.mark.parametrize(
    "parameters",
    [
        {},
        {"depth": {"irrigated_area_m2": 100}},
        {"event": {"target_volume_m3": 2}},
        {"event": {}, "unknown": {}},
    ],
)
def test_complete_plan_validates_metered_irrigation_sections(parameters):
    payload = load_example_payload("complete-plan")
    payload["metered_irrigation_parameters"] = parameters
    with pytest.raises(ValueError, match="metered_irrigation_parameters|metered-irrigation section"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_rejects_invalid_meter_readings():
    payload = load_example_payload("complete-plan")
    parameters = _metered_parameters()
    parameters["event"]["meter_end_m3"] = parameters["event"]["meter_start_m3"]
    payload["metered_irrigation_parameters"] = parameters
    with pytest.raises(ValueError, match="Measured irrigation volume"):
        run_workflow(payload, workflow="complete-plan", language="en")
