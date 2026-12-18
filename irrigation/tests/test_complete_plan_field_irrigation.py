import pytest

from irrigation.calculations.complete_plan_input import CompletePlanInput
from irrigation.gui import load_example_payload, run_workflow
from irrigation.pages.complete_plan_dashboard import build_complete_plan_dashboard_data


def _field_application_parameters():
    return {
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
    }


def test_complete_plan_uses_metered_event_volume_for_root_zone_storage_balance():
    payload = load_example_payload("complete-plan")
    payload["metered_irrigation_parameters"] = {
        "event": {
            "target_volume_m3": 20,
            "meter_start_m3": 100,
            "meter_end_m3": 120,
            "duration_minutes": 60,
        }
    }
    payload["field_irrigation_application_parameters"] = _field_application_parameters()
    output = run_workflow(payload, workflow="complete-plan", language="en")

    result = output["result"]["field_irrigation_application"]
    assert result["applied_volume_m3"] == pytest.approx(20)
    assert result["applied_water_depth_mm"] == pytest.approx(200)
    assert result["root_zone_stored_water_depth_mm"] == pytest.approx(50)
    assert result["root_zone_stored_water_volume_m3"] == pytest.approx(5)
    assert result["apparent_application_efficiency_percentage"] == pytest.approx(25)
    assert result["unaccounted_water_volume_m3"] == pytest.approx(15)
    assert output["report"]["field_irrigation_application"] == result
    assert "Root-zone water balance after irrigation" in output["report"]["markdown"]
    dashboard = build_complete_plan_dashboard_data(output["result"], output["report"])
    assert dashboard["field_irrigation_application"] == result


def test_complete_plan_accepts_explicit_applied_volume_without_meter_event():
    payload = load_example_payload("complete-plan")
    parameters = _field_application_parameters()
    parameters["applied_volume_m3"] = 20
    payload["field_irrigation_application_parameters"] = parameters
    output = run_workflow(payload, workflow="complete-plan", language="en")
    assert output["result"]["field_irrigation_application"]["applied_volume_m3"] == pytest.approx(20)
    assert output["result"]["metered_irrigation_event"] is None


def test_complete_plan_keeps_field_application_optional():
    output = run_workflow(load_example_payload("complete-plan"), workflow="complete-plan", language="en")
    assert output["result"]["field_irrigation_application"] is None
    assert output["report"]["field_irrigation_application"] is None


def test_complete_plan_requires_one_source_for_field_applied_volume():
    payload = load_example_payload("complete-plan")
    payload["field_irrigation_application_parameters"] = _field_application_parameters()
    with pytest.raises(ValueError, match="requires applied_volume_m3"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_rejects_duplicate_meter_and_explicit_applied_volume():
    payload = load_example_payload("complete-plan")
    payload["metered_irrigation_parameters"] = {
        "event": {
            "target_volume_m3": 2,
            "meter_start_m3": 10,
            "meter_end_m3": 12,
            "duration_minutes": 30,
        }
    }
    parameters = _field_application_parameters()
    parameters["applied_volume_m3"] = 2
    payload["field_irrigation_application_parameters"] = parameters
    with pytest.raises(ValueError, match="not both"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_validates_soil_layer_measurement_fields():
    payload = load_example_payload("complete-plan")
    parameters = _field_application_parameters()
    parameters["applied_volume_m3"] = 20
    parameters["soil_layers"][0].pop("moisture_after_m3_m3")
    payload["field_irrigation_application_parameters"] = parameters
    with pytest.raises(ValueError, match="soil_layers"):
        CompletePlanInput.from_mapping(payload)
