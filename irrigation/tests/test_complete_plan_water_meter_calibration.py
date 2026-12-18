import pytest

from irrigation.calculations.complete_plan_input import CompletePlanInput
from irrigation.gui import load_example_payload, run_workflow
from irrigation.pages.complete_plan_dashboard import build_complete_plan_dashboard_data


def _meter_accuracy_parameters():
    return {
        "meter_start_reading_m3": 100,
        "meter_end_reading_m3": 101.02,
        "reference_volume_m3": 1.0,
        "acceptable_error_percent": 2.0,
    }


def test_complete_plan_integrates_water_meter_accuracy_calibration():
    payload = load_example_payload("complete-plan")
    payload["water_meter_accuracy_parameters"] = _meter_accuracy_parameters()
    output = run_workflow(payload, workflow="complete-plan", language="en")

    assessment = output["result"]["water_meter_accuracy_assessment"]
    assert assessment["meter"]["indicated_volume_m3"] == pytest.approx(1.02)
    assert assessment["assessment"]["error_percent"] == pytest.approx(2)
    assert assessment["assessment"]["status"] == "within_tolerance"
    assert assessment["correction"]["multiplicative_correction_factor"] == pytest.approx(1 / 1.02)
    assert output["report"]["water_meter_accuracy_assessment"] == assessment
    assert "Water-meter accuracy calibration" in output["report"]["markdown"]

    dashboard = build_complete_plan_dashboard_data(output["result"], output["report"])
    assert dashboard["water_meter_accuracy_assessment"] == assessment


def test_meter_calibration_does_not_silently_modify_metered_irrigation_event():
    payload = load_example_payload("complete-plan")
    payload["metered_irrigation_parameters"] = {
        "event": {
            "target_volume_m3": 2,
            "meter_start_m3": 10,
            "meter_end_m3": 11.8,
            "duration_minutes": 30,
        }
    }
    payload["water_meter_accuracy_parameters"] = _meter_accuracy_parameters()
    output = run_workflow(payload, workflow="complete-plan", language="en")
    assert output["result"]["metered_irrigation_event"]["meter"]["measured_event_volume_m3"] == pytest.approx(1.8)
    assert output["result"]["water_meter_accuracy_assessment"]["correction"]["corrected_volume_estimate_m3"] == pytest.approx(1.0)
    assert "not automatically applied" in output["report"]["markdown"]


def test_complete_plan_keeps_meter_calibration_optional():
    output = run_workflow(load_example_payload("complete-plan"), workflow="complete-plan", language="en")
    assert output["result"]["water_meter_accuracy_assessment"] is None
    assert output["report"]["water_meter_accuracy_assessment"] is None


def test_complete_plan_validates_meter_calibration_schema():
    payload = load_example_payload("complete-plan")
    payload["water_meter_accuracy_parameters"] = {"reference_volume_m3": 1}
    with pytest.raises(ValueError, match="water_meter_accuracy_parameters"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_rejects_invalid_meter_calibration_values():
    payload = load_example_payload("complete-plan")
    parameters = _meter_accuracy_parameters()
    parameters["meter_end_reading_m3"] = parameters["meter_start_reading_m3"]
    payload["water_meter_accuracy_parameters"] = parameters
    with pytest.raises(ValueError, match="must exceed"):
        run_workflow(payload, workflow="complete-plan", language="en")
