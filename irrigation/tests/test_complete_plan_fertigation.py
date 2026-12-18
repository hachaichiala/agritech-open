import pytest

from irrigation.gui import load_example_payload, run_workflow
from irrigation.calculations.complete_plan_input import CompletePlanInput
from irrigation.pages.complete_plan_dashboard import build_complete_plan_dashboard_data


def _fertigation_parameters():
    return {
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
    }


def test_complete_plan_integrates_fertigation_design_and_field_assessments():
    payload = load_example_payload("complete-plan")
    payload["fertigation_parameters"] = _fertigation_parameters()
    output = run_workflow(payload, workflow="complete-plan", language="en")

    design = output["result"]["fertigation_design"]
    calibration = output["result"]["fertigation_injector_assessment"]
    actual = output["result"]["actual_fertigation_assessment"]
    assert design["rates"]["nutrient_mass_kg_h"] == pytest.approx(0.2)
    assert design["totals"]["fertilizer_mass_kg"] == pytest.approx(0.6 / 0.46)
    assert calibration["assessment"]["measured_injector_flow_lph"] == pytest.approx(4)
    assert calibration["assessment"]["status"] == "within_tolerance"
    delivered = actual["delivered_concentration"]
    assert delivered["added_nutrient_concentration_mg_l"] == pytest.approx(80)
    assert delivered["final_nutrient_concentration_mg_l"] == pytest.approx(100)

    for key, expected in (
        ("fertigation_design", design),
        ("fertigation_injector_assessment", calibration),
        ("actual_fertigation_assessment", actual),
    ):
        assert output["report"][key] == expected
    assert "Fertigation design" in output["report"]["markdown"]
    assert "Fertilizer injector calibration" in output["report"]["markdown"]
    assert "Measured nutrient concentration during fertigation" in output["report"]["markdown"]

    dashboard = build_complete_plan_dashboard_data(output["result"], output["report"])
    assert dashboard["fertigation_design"] == design
    assert dashboard["fertigation_injector_assessment"] == calibration
    assert dashboard["actual_fertigation_assessment"] == actual


def test_complete_plan_keeps_fertigation_assessments_optional():
    output = run_workflow(load_example_payload("complete-plan"), workflow="complete-plan", language="en")
    for key in ("fertigation_design", "fertigation_injector_assessment", "actual_fertigation_assessment"):
        assert output["result"][key] is None
        assert output["report"][key] is None


@pytest.mark.parametrize(
    "parameters",
    [
        {},
        {"design": {"target_nutrient_mg_l": 100}},
        {"injector_calibration": {"measured_stock_volume_l": 2}},
        {"actual_delivery": {"stock_nutrient_concentration_mg_l": 80000}},
        {"unknown": {}},
    ],
)
def test_complete_plan_validates_fertigation_sections(parameters):
    payload = load_example_payload("complete-plan")
    payload["fertigation_parameters"] = parameters
    with pytest.raises(ValueError, match="fertigation_parameters|fertigation section"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_rejects_invalid_fertigation_calibration_values():
    payload = load_example_payload("complete-plan")
    parameters = _fertigation_parameters()
    parameters["injector_calibration"]["measured_stock_volume_l"] = 0
    payload["fertigation_parameters"] = parameters
    with pytest.raises(ValueError, match="Measured stock volume"):
        run_workflow(payload, workflow="complete-plan", language="en")
