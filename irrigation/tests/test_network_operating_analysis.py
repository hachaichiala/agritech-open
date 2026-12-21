import pytest

from irrigation.calculations import analyze_branched_network_pump_operation


def test_integrates_scaled_branched_network_with_pump_curve():
    result = analyze_branched_network_pump_operation(
        network_parameters={
            "nodes": [
                {"id": "root", "elevation_m": 0.0},
                {"id": "manifold", "elevation_m": 0.5},
                {"id": "sector_a", "elevation_m": 1.0, "demand_lph": 2400.0},
                {"id": "sector_b", "elevation_m": 0.0, "demand_lph": 1200.0},
            ],
            "pipes": [
                {
                    "id": "main", "from_node": "root", "to_node": "manifold",
                    "length_m": 30.0, "diameter_m": 0.04,
                },
                {
                    "id": "branch_a", "from_node": "manifold", "to_node": "sector_a",
                    "length_m": 20.0, "diameter_m": 0.025,
                },
                {
                    "id": "branch_b", "from_node": "manifold", "to_node": "sector_b",
                    "length_m": 25.0, "diameter_m": 0.032,
                },
            ],
            "root_node_id": "root",
            "sector_pressure_requirements": [
                {"name": "A", "node_id": "sector_a", "minimum_pressure_bar": 1.0},
                {"name": "B", "node_id": "sector_b", "minimum_pressure_bar": 1.0},
            ],
        },
        flow_rates_m3_s=[0.0005, 0.001, 0.0015],
        pump_data={
            "pump_curve": [(0.0005, 30.0), (0.0015, 10.0)],
            "efficiency_curve": [(0.0005, 45.0), (0.0015, 60.0)],
            "npsh_curve": [(0.0005, 3.0), (0.0015, 5.0)],
        },
        static_elevation_difference_m=2.0,
        upstream_pipe_length_m=15.0,
        upstream_pipe_diameter_m=0.05,
        upstream_local_loss_coefficient=2.0,
        motor_efficiency_percent=80.0,
        suction_parameters={
            "atmospheric_pressure_bar": 1.01325,
            "vapor_pressure_bar": 0.02339,
            "static_suction_head_m": 2.0,
            "suction_losses_m": 0.5,
        },
    )

    assert len(result["system_curve"]) == 3
    assert result["system_curve"][0][1] < result["system_curve"][1][1]
    assert result["system_curve"][1][1] < result["system_curve"][2][1]
    assert result["flow_details"][1]["flow_lph"] == pytest.approx(3600.0)
    assert result["flow_details"][1]["network_analysis"]["total_network_demand_lph"] == pytest.approx(3600.0)
    point = result["pump_analysis"]["operating_point"]
    assert point["pump_head_m"] == pytest.approx(point["system_head_m"])
    assert 0.0005 <= point["flow_m3_s"] <= 0.0015
    operating = result["operating_point_hydraulics"]
    assert operating["flow_m3_s"] == pytest.approx(point["flow_m3_s"])
    assert operating["network_analysis"]["total_network_demand_lph"] == pytest.approx(
        operating["flow_lph"]
    )
    assert operating["network_analysis"]["root_pressure_bar"] == pytest.approx(
        operating["available_root_pressure_bar"]
    )
    assert operating["required_root_pressure_bar"] == pytest.approx(
        operating["network_analysis"]["root_pressure_requirement"]["required_root_pressure_bar"]
    )
    assert operating["recalculated_system_head_m"] > 0
    assert operating["curve_interpolation_residual_m"] == pytest.approx(
        operating["recalculated_system_head_m"] - operating["interpolated_system_head_m"]
    )
    assert operating["pump_to_recalculated_head_margin_m"] == pytest.approx(
        point["pump_head_m"] - operating["recalculated_system_head_m"]
    )
    assert result["pump_analysis"]["pump_efficiency_source"] == "interpolated_efficiency_curve"
    npsh = result["npsh_analysis"]
    assert npsh["required_npsh_m"] == pytest.approx(
        3.0 + (point["flow_m3_s"] - 0.0005) / 0.001 * 2.0
    )
    assert npsh["meets_npsh_requirement"] is True
    assessment = result["operating_point_assessment"]
    assert assessment["status"] == "partially_assessed"
    assert assessment["checks"]["pump_system_intersection"]["status"] == "passed"
    assert assessment["checks"]["minimum_node_pressure"]["status"] == "not_assessed"
    assert assessment["checks"]["maximum_pipe_velocity"]["status"] == "not_assessed"
    assert assessment["checks"]["sector_inlet_pressures"]["status"] == "passed"
    assert assessment["checks"]["motor_rated_power"]["status"] == "not_assessed"
    assert assessment["checks"]["npsh_adequacy"]["status"] == "passed"
    assert "minimum_node_pressure" in assessment["not_assessed_checks"]
    assert result["method"] == "scaled_tree_network_recalculation_plus_upstream_losses"


def test_rejects_zero_flow_in_network_system_curve():
    with pytest.raises(ValueError, match="must be positive"):
        analyze_branched_network_pump_operation(
            network_parameters={
                "nodes": [{"id": "root", "demand_lph": 100.0}],
                "pipes": [],
                "root_node_id": "root",
                "sector_pressure_requirements": [
                    {"name": "root_sector", "node_id": "root", "minimum_pressure_bar": 1.0}
                ],
            },
            flow_rates_m3_s=[0.0, 0.001],
            pump_data={"pump_curve": [(0.0, 20.0), (0.001, 10.0)]},
            static_elevation_difference_m=1.0,
            upstream_pipe_length_m=0.0,
            upstream_pipe_diameter_m=0.05,
        )



def test_out_of_range_manufacturer_npsh_curve_keeps_network_analysis_available():
    result = analyze_branched_network_pump_operation(
        network_parameters={
            "nodes": [
                {"id": "root"},
                {"id": "sector", "demand_lph": 3600.0},
            ],
            "pipes": [{
                "id": "main", "from_node": "root", "to_node": "sector",
                "length_m": 10.0, "diameter_m": 0.04,
            }],
            "root_node_id": "root",
            "sector_pressure_requirements": [
                {"name": "Sector A", "node_id": "sector", "minimum_pressure_bar": 1.0}
            ],
        },
        flow_rates_m3_s=[0.0005, 0.0015],
        pump_data={
            "pump_curve": [(0.0005, 30.0), (0.0015, 10.0)],
            "efficiency_curve": [(0.0005, 50.0), (0.0015, 60.0)],
            "npsh_curve": [(0.0005, 2.0), (0.0008, 3.0)],
        },
        static_elevation_difference_m=1.0,
        upstream_pipe_length_m=0.0,
        upstream_pipe_diameter_m=0.05,
        suction_parameters={
            "atmospheric_pressure_bar": 1.01325,
            "vapor_pressure_bar": 0.02339,
            "static_suction_head_m": 1.0,
            "suction_losses_m": 0.2,
            "minimum_npsh_margin_m": 1.5,
        },
    )

    assert result["pump_analysis"]["operating_point"]["flow_m3_s"] > 0.0008
    assert result["npsh_analysis"]["available_npsh_m"] > 0
    assert result["npsh_analysis"]["required_npsh_m"] is None
    assert result["npsh_analysis"]["minimum_npsh_margin_m"] == pytest.approx(1.5)
    assert result["npsh_analysis"]["meets_npsh_margin_requirement"] is None
    assessment = result["operating_point_assessment"]
    assert assessment["checks"]["npsh_adequacy"]["status"] == "insufficient_data"
    assert "npsh_adequacy" in assessment["insufficient_data_checks"]
    assert assessment["status"] == "partially_assessed"


def test_reports_recalculated_system_head_margin_as_an_operating_check():
    result = analyze_branched_network_pump_operation(
        network_parameters={
            "nodes": [{"id": "root", "demand_lph": 3600.0}],
            "pipes": [],
            "root_node_id": "root",
            "sector_pressure_requirements": [
                {"name": "Root sector", "node_id": "root", "minimum_pressure_bar": 1.0}
            ],
        },
        flow_rates_m3_s=[0.0005, 0.0015],
        pump_data={
            "pump_curve": [(0.0005, 30.0), (0.0015, 10.0)],
            "efficiency_curve": [(0.0005, 50.0), (0.0015, 60.0)],
        },
        static_elevation_difference_m=1.0,
        upstream_pipe_length_m=0.0,
        upstream_pipe_diameter_m=0.05,
    )

    check = result["operating_point_assessment"]["checks"]["recalculated_system_head_margin"]
    operating = result["operating_point_hydraulics"]
    assert check["margin_m"] == pytest.approx(
        operating["pump_head_m"] - operating["recalculated_system_head_m"]
    )
    assert check["status"] == (
        "passed" if check["margin_m"] >= 0 else "failed"
    )


def test_includes_manufacturer_operating_flow_limit_in_integrated_assessment():
    result = analyze_branched_network_pump_operation(
        network_parameters={
            "nodes": [{"id": "root", "demand_lph": 3600.0}],
            "pipes": [],
            "root_node_id": "root",
            "sector_pressure_requirements": [
                {"name": "Root sector", "node_id": "root", "minimum_pressure_bar": 1.0}
            ],
        },
        flow_rates_m3_s=[0.0005, 0.0015],
        pump_data={
            "pump_curve": [(0.0005, 30.0), (0.0015, 10.0)],
            "minimum_operating_flow_m3_s": 0.0015,
        },
        static_elevation_difference_m=1.0,
        upstream_pipe_length_m=0.0,
        upstream_pipe_diameter_m=0.05,
        pump_efficiency_percent=50.0,
    )
    check = result["operating_point_assessment"]["checks"]["manufacturer_operating_flow"]
    assert check["status"] == "failed"
    assert check["within_manufacturer_limits"] is False
    assert "manufacturer_operating_flow" in result["operating_point_assessment"]["failed_checks"]



def test_integrated_pump_assessment_fails_when_project_npsh_margin_is_not_met():
    result = analyze_branched_network_pump_operation(
        network_parameters={
            "nodes": [{"id": "root", "demand_lph": 3600.0}],
            "pipes": [],
            "root_node_id": "root",
            "sector_pressure_requirements": [
                {"name": "Root sector", "node_id": "root", "minimum_pressure_bar": 1.0}
            ],
        },
        flow_rates_m3_s=[0.0005, 0.0015],
        pump_data={
            "pump_curve": [(0.0005, 30.0), (0.0015, 10.0)],
            "npsh_curve": [(0.0005, 3.0), (0.0015, 5.0)],
        },
        static_elevation_difference_m=1.0,
        upstream_pipe_length_m=0.0,
        upstream_pipe_diameter_m=0.05,
        pump_efficiency_percent=50.0,
        suction_parameters={
            "atmospheric_pressure_bar": 1.01325,
            "vapor_pressure_bar": 0.02339,
            "static_suction_head_m": 1.0,
            "suction_losses_m": 0.2,
            "minimum_npsh_margin_m": 10.0,
        },
    )

    check = result["operating_point_assessment"]["checks"]["npsh_adequacy"]
    assert result["npsh_analysis"]["meets_npsh_requirement"] is True
    assert result["npsh_analysis"]["meets_npsh_margin_requirement"] is False
    assert check["minimum_margin_m"] == pytest.approx(10.0)
    assert check["status"] == "failed"
    assert "npsh_adequacy" in result["operating_point_assessment"]["failed_checks"]


def test_integrated_operating_point_checks_upper_pressure_and_minimum_pipe_velocity():
    result = analyze_branched_network_pump_operation(
        network_parameters={
            "nodes": [
                {"id": "root"},
                {"id": "sector", "demand_lph": 3600.0},
            ],
            "pipes": [{
                "id": "main", "from_node": "root", "to_node": "sector",
                "length_m": 0.0, "diameter_m": 0.05,
            }],
            "root_node_id": "root",
            "sector_pressure_requirements": [
                {"name": "Sector", "node_id": "sector", "minimum_pressure_bar": 1.0}
            ],
            "maximum_node_pressure_bar": 0.5,
            "minimum_pipe_velocity_m_s": 1.0,
        },
        flow_rates_m3_s=[0.0005, 0.0015],
        pump_data={"pump_curve": [(0.0005, 30.0), (0.0015, 10.0)]},
        static_elevation_difference_m=1.0,
        upstream_pipe_length_m=0.0,
        upstream_pipe_diameter_m=0.05,
        pump_efficiency_percent=50.0,
    )

    checks = result["operating_point_assessment"]["checks"]
    assert checks["maximum_node_pressure"]["status"] == "failed"
    assert checks["maximum_node_pressure"]["limit_bar"] == pytest.approx(0.5)
    assert checks["minimum_pipe_velocity"]["status"] == "failed"
    assert checks["minimum_pipe_velocity"]["limit_m_s"] == pytest.approx(1.0)
    assert "maximum_node_pressure" in result["operating_point_assessment"]["failed_checks"]
    assert "minimum_pipe_velocity" in result["operating_point_assessment"]["failed_checks"]


def test_integrated_pump_assessment_fails_for_pipe_below_operating_pressure_rating():
    result = analyze_branched_network_pump_operation(
        network_parameters={
            "nodes": [
                {"id": "root"},
                {"id": "sector", "demand_lph": 3600.0},
            ],
            "pipes": [{
                "id": "low-pressure-class",
                "from_node": "root",
                "to_node": "sector",
                "length_m": 0.0,
                "diameter_m": 0.05,
                "maximum_working_pressure_bar": 0.5,
            }],
            "root_node_id": "root",
            "sector_pressure_requirements": [
                {"name": "Sector", "node_id": "sector", "minimum_pressure_bar": 1.0}
            ],
        },
        flow_rates_m3_s=[0.0005, 0.0015],
        pump_data={"pump_curve": [(0.0005, 30.0), (0.0015, 10.0)]},
        static_elevation_difference_m=1.0,
        upstream_pipe_length_m=0.0,
        upstream_pipe_diameter_m=0.05,
        pump_efficiency_percent=50.0,
    )

    check = result["operating_point_assessment"]["checks"]["pipe_pressure_ratings"]
    assert check["status"] == "failed"
    assert check["assessed_pipe_count"] == 1
    assert check["non_compliant_pipe_ids"] == ["low-pressure-class"]
    assert "pipe_pressure_ratings" in result["operating_point_assessment"]["failed_checks"]


def test_upstream_series_components_include_filter_and_valve_losses_in_pump_curve_once():
    base = {
        "network_parameters": {
            "nodes": [{"id": "root", "demand_lph": 3600.0}],
            "pipes": [],
            "root_node_id": "root",
            "sector_pressure_requirements": [
                {"name": "Root sector", "node_id": "root", "minimum_pressure_bar": 1.0}
            ],
        },
        "flow_rates_m3_s": [0.0005, 0.0015],
        "pump_data": {"pump_curve": [(0.0005, 30.0), (0.0015, 10.0)]},
        "static_elevation_difference_m": 1.0,
        "upstream_pipe_length_m": 0.0,
        "upstream_pipe_diameter_m": 0.05,
        "pump_efficiency_percent": 50.0,
    }
    baseline = analyze_branched_network_pump_operation(**base)
    with_components = analyze_branched_network_pump_operation(
        **base,
        upstream_series_components=[
            {
                "name": "media_filter_dirty_design",
                "rated_flow_lph": 10000.0,
                "reference_head_loss_m": 12.0,
                "exponent": 2.0,
            },
            {
                "name": "control_valve",
                "rated_flow_lph": 10000.0,
                "reference_head_loss_m": 5.0,
                "exponent": 2.0,
            },
        ],
    )

    details = with_components["flow_details"]
    assert all(item["upstream_series_component_loss_m"] > 0 for item in details)
    assert all(
        item["upstream_series_component_assessment"]["component_count"] == 2
        for item in details
    )
    operating = with_components["operating_point_hydraulics"]
    component_assessment = operating["upstream_series_component_assessment"]
    assert [item["name"] for item in component_assessment["components"]] == [
        "media_filter_dirty_design", "control_valve"
    ]
    assert operating["upstream_series_component_loss_m"] == pytest.approx(
        component_assessment["total_head_loss_m"]
    )
    assert operating["filtration_loss_m"] == pytest.approx(
        operating["upstream_series_component_loss_m"]
    )
    assert with_components["operating_point_hydraulics"]["flow_m3_s"] < (
        baseline["operating_point_hydraulics"]["flow_m3_s"]
    )


def test_network_pump_rejects_duplicate_legacy_and_generic_series_component_inputs():
    with pytest.raises(ValueError, match="not both"):
        analyze_branched_network_pump_operation(
            network_parameters={
                "nodes": [{"id": "root", "demand_lph": 3600.0}],
                "pipes": [],
                "root_node_id": "root",
                "sector_pressure_requirements": [
                    {"name": "Root sector", "node_id": "root", "minimum_pressure_bar": 1.0}
                ],
            },
            flow_rates_m3_s=[0.0005, 0.0015],
            pump_data={"pump_curve": [(0.0005, 30.0), (0.0015, 10.0)]},
            static_elevation_difference_m=1.0,
            upstream_pipe_length_m=0.0,
            upstream_pipe_diameter_m=0.05,
            filtration_components=[{
                "name": "filter", "rated_flow_lph": 10000.0,
                "reference_head_loss_m": 2.0,
            }],
            upstream_series_components=[{
                "name": "valve", "rated_flow_lph": 10000.0,
                "reference_head_loss_m": 1.0,
            }],
        )
