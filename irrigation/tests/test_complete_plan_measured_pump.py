import json
from pathlib import Path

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

def _network_pump_parameters(sector_nodes, sector_requirements):
    return {
        "network_parameters": {
            "nodes": [
                {"id": "root"},
                *sector_nodes,
            ],
            "pipes": [
                {
                    "id": f"branch_{item['id']}",
                    "from_node": "root",
                    "to_node": item["id"],
                    "length_m": 0.0,
                    "diameter_m": 0.05,
                }
                for item in sector_nodes
            ],
            "root_node_id": "root",
            "sector_pressure_requirements": sector_requirements,
        },
        "flow_rates_m3_s": [0.0001, 0.0004],
        "static_elevation_difference_m": 0.0,
        "upstream_pipe_length_m": 0.0,
        "upstream_pipe_diameter_m": 0.05,
    }


def _pump_curve_for_operating_flow(flow_m3_s, head_m):
    return {
        "manufacturer": "Test",
        "model": "Test pump",
        "pump_curve": [
            [0.0001, max(30.0, head_m + 1.0)],
            [flow_m3_s, head_m],
            [0.0004, 2.0],
        ],
    }


def test_complete_plan_pump_operating_point_matches_report_and_dashboard():
    payload = load_example_payload("complete-plan")
    required_pressure = payload["sectors"][0]["sector_parameters"]["inlet_pressure_bar"]
    payload["pump_efficiency_percent"] = 50.0
    payload["pump_data"] = _pump_curve_for_operating_flow(
        400.0 / 3_600_000.0,
        required_pressure * 10.197162129779,
    )
    payload["network_pump_parameters"] = _network_pump_parameters(
        [{"id": "trees_node", "demand_lph": 400.0}],
        [{
            "name": "trees",
            "node_id": "trees_node",
            "minimum_pressure_bar": required_pressure,
        }],
    )
    output = run_workflow(payload, workflow="complete-plan", language="en")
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
    sector_check = dashboard["network_pump"]["checks"]["sector_design_duties"]
    assert sector_check["status"] == "passed", sector_check
    assert sector_check["sectors"][0]["operating_flow_lph"] == pytest.approx(400.0)


def test_complete_plan_fails_only_the_sector_with_insufficient_inlet_pressure():
    payload = load_example_payload("complete-plan")
    second_sector = dict(payload["sectors"][0])
    second_sector["name"] = "second"
    second_sector["sector_parameters"] = dict(
        payload["sectors"][0]["sector_parameters"]
    )
    second_sector["sector_parameters"]["inlet_pressure_bar"] = 2.0
    second_sector["sector_parameters"]["lateral_takeoff_elevations_m"] = [
        6.0
    ] * second_sector["sector_parameters"]["number_of_laterals"]
    payload["sectors"].append(second_sector)
    payload["soil_water_by_sector"]["second"] = dict(
        payload["soil_water_by_sector"]["trees"]
    )
    payload["salinity_parameters"]["crops_by_sector"]["second"] = list(
        payload["salinity_parameters"]["crops_by_sector"]["trees"]
    )
    payload["pump_efficiency_percent"] = 50.0
    required_pressure = payload["sectors"][0]["sector_parameters"]["inlet_pressure_bar"]
    payload["pump_data"] = _pump_curve_for_operating_flow(
        800.0 / 3_600_000.0,
        required_pressure * 10.197162129779,
    )
    payload["upstream_system_parameters"]["flow_rates_m3_s"] = [
        0.0001, 0.0004
    ]
    payload["network_pump_parameters"] = _network_pump_parameters(
        [
            {"id": "trees_node", "demand_lph": 400.0},
            {"id": "second_node", "demand_lph": 400.0},
        ],
        [
            {
                "name": "trees",
                "node_id": "trees_node",
                "minimum_pressure_bar": required_pressure,
            },
            {
                "name": "second",
                "node_id": "second_node",
                "minimum_pressure_bar": required_pressure,
            },
        ],
    )

    output = run_workflow(payload, workflow="complete-plan", language="en")
    assessments = output["result"]["network_pump_analysis"][
        "sector_design_flow_assessments"
    ]
    by_name = {item["sector_name"]: item for item in assessments}

    assert by_name["trees"]["status"] == "passed"
    assert by_name["trees"]["operating_flow_lph"] == pytest.approx(400.0)
    assert by_name["second"]["status"] == "failed"
    assert by_name["second"]["operating_flow_lph"] == pytest.approx(400.0)
    assert by_name["second"]["flow_difference_percent"] == pytest.approx(0.0, abs=1e-9)
    assert by_name["second"]["pressure_margin_bar"] < 0
    assert by_name["second"]["pressure_compliant"] is False
    assert by_name["second"]["minimum_emitter_pressure_bar"] < by_name["second"][
        "minimum_required_pressure_bar"
    ]
    assert sum(item["operating_flow_lph"] for item in assessments) == pytest.approx(
        output["result"]["network_pump_analysis"]["operating_point_hydraulics"]["flow_lph"]
    )
    assert output["report"]["network_pump_assessment"][
        "sector_design_flow_assessments"
    ] == assessments
    assert output["result"]["network_pump_analysis"][
        "operating_point_assessment"
    ]["status"] == "failed"
    assert output["report"]["overall_hydraulic_status"] == "failed"


def test_complete_plan_marks_unmatched_sector_operating_data_not_assessed():
    payload = load_example_payload("complete-plan")
    payload["network_pump_parameters"] = _network_pump_parameters(
        [{"id": "unmatched_node", "demand_lph": 400.0}],
        [{
            "name": "different-sector-name",
            "node_id": "unmatched_node",
            "minimum_pressure_bar": 0.5,
        }],
    )
    payload["pump_efficiency_percent"] = 50.0
    payload["pump_data"] = _pump_curve_for_operating_flow(
        400.0 / 3_600_000.0,
        0.5 * 10.197162129779,
    )

    output = run_workflow(payload, workflow="complete-plan", language="en")
    assessment = output["result"]["network_pump_analysis"][
        "operating_point_assessment"
    ]
    assert assessment["checks"]["sector_design_duties"]["status"] == "not_assessed"
    assert assessment["status"] != "passed"
    assert output["report"]["overall_hydraulic_status"] != "passed"


def test_selected_sector_does_not_mark_other_designed_sectors_as_passed():
    payload = load_example_payload("complete-plan")
    second_sector = dict(payload["sectors"][0])
    second_sector["name"] = "second"
    payload["sectors"].append(second_sector)
    payload["soil_water_by_sector"]["second"] = dict(
        payload["soil_water_by_sector"]["trees"]
    )
    payload["salinity_parameters"]["crops_by_sector"]["second"] = list(
        payload["salinity_parameters"]["crops_by_sector"]["trees"]
    )
    required_pressure = payload["sectors"][0]["sector_parameters"]["inlet_pressure_bar"]
    payload["pump_efficiency_percent"] = 50.0
    payload["pump_data"] = _pump_curve_for_operating_flow(
        400.0 / 3_600_000.0,
        required_pressure * 10.197162129779,
    )
    parameters = _network_pump_parameters(
        [{"id": "trees_node", "demand_lph": 400.0}],
        [{
            "name": "trees",
            "node_id": "trees_node",
            "minimum_pressure_bar": required_pressure,
        }],
    )
    parameters["sector_name"] = "trees"
    payload["network_pump_parameters"] = parameters

    output = run_workflow(payload, workflow="complete-plan", language="en")
    assessments = output["result"]["network_pump_analysis"][
        "sector_design_flow_assessments"
    ]
    by_name = {item["sector_name"]: item for item in assessments}

    assert by_name["trees"]["status"] == "passed"
    assert by_name["second"]["status"] == "not_assessed"
    assert output["result"]["network_pump_analysis"][
        "operating_point_assessment"
    ]["status"] != "passed"
    assert output["report"]["overall_hydraulic_status"] != "passed"


def test_complete_plan_fails_sector_flow_mismatch_when_pressure_is_met():
    payload = load_example_payload("complete-plan")
    second_sector = dict(payload["sectors"][0])
    second_sector["name"] = "second"
    second_sector["sector_parameters"] = dict(
        payload["sectors"][0]["sector_parameters"]
    )
    payload["sectors"].append(second_sector)
    payload["soil_water_by_sector"]["second"] = dict(
        payload["soil_water_by_sector"]["trees"]
    )
    payload["salinity_parameters"]["crops_by_sector"]["second"] = list(
        payload["salinity_parameters"]["crops_by_sector"]["trees"]
    )
    required_pressure = payload["sectors"][0]["sector_parameters"]["inlet_pressure_bar"]
    payload["pump_efficiency_percent"] = 50.0
    payload["pump_data"] = _pump_curve_for_operating_flow(
        900.0 / 3_600_000.0,
        required_pressure * 10.197162129779,
    )
    payload["upstream_system_parameters"]["flow_rates_m3_s"] = [0.0001, 0.0004]
    payload["network_pump_parameters"] = _network_pump_parameters(
        [
            {"id": "trees_node", "demand_lph": 400.0},
            {"id": "second_node", "demand_lph": 500.0},
        ],
        [
            {
                "name": "trees",
                "node_id": "trees_node",
                "minimum_pressure_bar": required_pressure,
            },
            {
                "name": "second",
                "node_id": "second_node",
                "minimum_pressure_bar": required_pressure,
            },
        ],
    )

    output = run_workflow(payload, workflow="complete-plan", language="en")
    assessments = output["result"]["network_pump_analysis"][
        "sector_design_flow_assessments"
    ]
    by_name = {item["sector_name"]: item for item in assessments}

    assert by_name["trees"]["status"] == "passed"
    assert by_name["second"]["status"] == "failed"
    assert by_name["second"]["flow_matches_design"] is False
    assert by_name["second"]["pressure_compliant"] is True
    assert by_name["second"]["pressure_margin_bar"] > 0
    assert output["report"]["overall_hydraulic_status"] == "failed"


def test_complete_plan_fails_sector_when_available_pressure_exceeds_emitter_limit():
    payload = load_example_payload("complete-plan")
    payload["pump_efficiency_percent"] = 50.0
    payload["pump_data"] = _pump_curve_for_operating_flow(
        400.0 / 3_600_000.0,
        4.5 * 10.197162129779,
    )
    payload["network_pump_parameters"] = _network_pump_parameters(
        [{"id": "trees_node", "demand_lph": 400.0}],
        [{
            "name": "trees",
            "node_id": "trees_node",
            "minimum_pressure_bar": 4.5,
        }],
    )

    output = run_workflow(payload, workflow="complete-plan", language="en")
    assessment = output["result"]["network_pump_analysis"][
        "sector_design_flow_assessments"
    ][0]

    assert assessment["available_pressure_bar"] == pytest.approx(4.5, abs=1e-5)
    assert assessment["maximum_allowed_pressure_bar"] == pytest.approx(
        payload["pressure_range"]["maximum_bar"]
    )
    assert assessment["pressure_margin_bar"] < 0
    assert assessment["pressure_compliant"] is False
    assert assessment["status"] == "failed"
    assert output["report"]["overall_hydraulic_status"] == "failed"


def test_complete_plan_network_pump_example_assesses_its_sector_end_to_end():
    example_path = (
        Path(__file__).resolve().parents[2]
        / "examples"
        / "complete_plan_network_pump.json"
    )
    payload = json.loads(example_path.read_text(encoding="utf-8"))

    output = run_workflow(payload, workflow="complete-plan", language="en")
    result = output["result"]
    assessments = result["network_pump_analysis"]["sector_design_flow_assessments"]

    assert len(assessments) == 1
    assert assessments[0]["sector_name"] == "trees"
    assert assessments[0]["status"] == "passed"
    assert assessments[0]["pressure_compliant"] is True
    assert assessments[0]["flow_matches_actual_sector_demand"] is True
    assert output["report"]["network_pump_assessment"][
        "sector_design_flow_assessments"
    ] == assessments
    dashboard = build_complete_plan_dashboard_data(result, output["report"], language="en")
    assert len(dashboard["sector_pump_compatibility_rows"]) == 1
