import pytest

from irrigation.calculations import analyze_branched_pipe_network


def test_branched_network_balances_downstream_demands_and_node_pressures():
    result = analyze_branched_pipe_network(
        nodes=[
            {"id": "source", "elevation_m": 0.0},
            {"id": "junction", "elevation_m": 1.0},
            {"id": "north", "elevation_m": 2.0, "demand_lph": 600.0},
            {"id": "south", "elevation_m": 0.0, "demand_lph": 400.0},
        ],
        pipes=[
            {
                "id": "main", "from_node": "source", "to_node": "junction",
                "length_m": 40.0, "diameter_m": 0.040,
                "local_loss_coefficient": 1.0,
            },
            {
                "id": "branch_north", "from_node": "junction", "to_node": "north",
                "length_m": 25.0, "diameter_m": 0.025,
            },
            {
                "id": "branch_south", "from_node": "junction", "to_node": "south",
                "length_m": 35.0, "diameter_m": 0.032,
            },
        ],
        root_node_id="source",
        root_pressure_bar=2.5,
        minimum_node_pressure_bar=1.0,
        maximum_pipe_velocity_m_s=2.0,
        sector_pressure_requirements=[
            {"name": "north_sector", "node_id": "north", "minimum_pressure_bar": 1.0},
            {"name": "south_sector", "node_id": "south", "minimum_pressure_bar": 1.0},
        ],
    )

    nodes = {item["node_id"]: item for item in result["nodes"]}
    pipes = {item["id"]: item for item in result["pipes"]}

    assert result["total_network_demand_lph"] == pytest.approx(1000.0)
    assert pipes["main"]["flow_lph"] == pytest.approx(1000.0)
    assert pipes["branch_north"]["flow_lph"] == pytest.approx(600.0)
    assert pipes["branch_south"]["flow_lph"] == pytest.approx(400.0)
    main = pipes["main"]
    assert main["from_pressure_bar"] == pytest.approx(2.5)
    assert main["to_pressure_bar"] == pytest.approx(nodes["junction"]["pressure_bar"])
    assert main["pressure_change_bar"] == pytest.approx(
        main["to_pressure_bar"] - main["from_pressure_bar"]
    )
    assert main["elevation_change_m"] == pytest.approx(1.0)
    assert nodes["source"]["hydraulic_grade_line_m"] == pytest.approx(
        nodes["source"]["elevation_m"] + nodes["source"]["pressure_head_m"]
    )
    assert nodes["junction"]["hydraulic_grade_line_m"] == pytest.approx(
        nodes["junction"]["elevation_m"] + nodes["junction"]["pressure_head_m"]
    )
    assert main["velocity_head_m"] == pytest.approx(
        main["velocity_m_s"] ** 2 / (2.0 * 9.80665)
    )
    assert main["from_energy_grade_line_m"] == pytest.approx(
        main["from_hydraulic_grade_line_m"] + main["velocity_head_m"]
    )
    assert main["to_energy_grade_line_m"] == pytest.approx(
        main["to_hydraulic_grade_line_m"] + main["velocity_head_m"]
    )
    assert main["cumulative_friction_loss_m"] == pytest.approx(
        nodes["junction"]["cumulative_friction_loss_m"]
    )
    assert main["cumulative_local_loss_m"] == pytest.approx(
        nodes["junction"]["cumulative_local_loss_m"]
    )
    assert main["cumulative_total_head_loss_m"] == pytest.approx(
        main["cumulative_friction_loss_m"] + main["cumulative_local_loss_m"]
    )
    assert main["cumulative_elevation_change_m"] == pytest.approx(1.0)
    assert nodes["north"]["cumulative_elevation_change_m"] == pytest.approx(2.0)
    assert pipes["branch_south"]["cumulative_elevation_change_m"] == pytest.approx(0.0)
    assert nodes["north"]["pressure_bar"] < nodes["junction"]["pressure_bar"]
    assert nodes["south"]["pressure_bar"] > nodes["junction"]["pressure_bar"]
    assert result["minimum_node_pressure_bar"] == pytest.approx(
        min(item["pressure_bar"] for item in nodes.values())
    )

    assert result["hydraulic_criteria"]["pressure_compliant"] is True
    assert result["hydraulic_criteria"]["velocity_compliant"] is True
    assert result["hydraulic_criteria"]["overall_compliant"] is True
    assert result["hydraulic_criteria"]["violations"] == []

    supply = result["sector_supply_assessment"]
    assert supply["assessed_sector_count"] == 2
    assert supply["compliant_sector_count"] == 2
    assert supply["all_sectors_compliant"] is True
    assert supply["non_compliant_sector_names"] == []
    assert supply["sectors"][0]["pressure_margin_bar"] == pytest.approx(
        nodes["north"]["pressure_bar"] - 1.0
    )

    source_requirement = result["root_pressure_requirement"]
    sector_requirements = supply["sectors"]
    governing = max(
        sector_requirements,
        key=lambda item: item["required_root_pressure_bar"],
    )
    assert source_requirement["required_root_pressure_bar"] == pytest.approx(
        governing["required_root_pressure_bar"]
    )
    assert source_requirement["governing_sector"] == governing["name"]
    assert source_requirement["pressure_margin_bar"] == pytest.approx(
        2.5 - governing["required_root_pressure_bar"]
    )
    assert source_requirement["all_sector_requirements_met"] is True



def test_branched_network_rejects_underflowed_pipe_area():
    with pytest.raises(ValueError, match="cross-sectional area"):
        analyze_branched_pipe_network(
            nodes=[{"id": "source"}, {"id": "outlet"}],
            pipes=[{
                "id": "tiny_pipe",
                "from_node": "source",
                "to_node": "outlet",
                "length_m": 0.0,
                "diameter_m": 1e-200,
            }],
            root_node_id="source",
            root_pressure_bar=2.0,
        )


def test_branched_network_rejects_overflowed_root_pressure_head():
    with pytest.raises(ValueError, match="root pressure head"):
        analyze_branched_pipe_network(
            nodes=[{"id": "source"}],
            pipes=[],
            root_node_id="source",
            root_pressure_bar=1e308,
        )


@pytest.mark.parametrize("diameter", [1e-200, 1e200])
def test_branched_network_rejects_pipe_area_outside_finite_range(diameter):
    with pytest.raises(ValueError, match="cross-sectional area"):
        analyze_branched_pipe_network(
            nodes=[
                {"id": "source"},
                {"id": "outlet", "demand_lph": 100.0},
            ],
            pipes=[{
                "id": "extreme_pipe",
                "from_node": "source",
                "to_node": "outlet",
                "length_m": 0.0,
                "diameter_m": diameter,
                "local_loss_coefficient": 1.0,
            }],
            root_node_id="source",
            root_pressure_bar=2.0,
        )


def test_branched_network_rejects_overflowed_elevation_change():
    with pytest.raises(ValueError, match="elevation change"):
        analyze_branched_pipe_network(
            nodes=[
                {"id": "source", "elevation_m": 1e308},
                {"id": "outlet", "elevation_m": -1e308, "demand_lph": 1.0},
            ],
            pipes=[{
                "id": "main",
                "from_node": "source",
                "to_node": "outlet",
                "length_m": 0.0,
                "diameter_m": 0.05,
            }],
            root_node_id="source",
            root_pressure_bar=1e306,
        )


def test_branched_network_rejects_overflowed_cumulative_head_loss(monkeypatch):
    from irrigation.calculations import network

    monkeypatch.setattr(
        network, "calculate_hazen_williams_head_loss", lambda **kwargs: 1e308
    )
    monkeypatch.setattr(
        network, "calculate_minor_head_loss", lambda **kwargs: 0.0
    )

    with pytest.raises(ValueError, match="cumulative head losses"):
        analyze_branched_pipe_network(
            nodes=[
                {"id": "source", "elevation_m": 1e308},
                {"id": "middle", "elevation_m": 0.0},
                {"id": "outlet", "elevation_m": -1e308, "demand_lph": 1.0},
            ],
            pipes=[
                {
                    "id": "first", "from_node": "source", "to_node": "middle",
                    "length_m": 1.0, "diameter_m": 0.05,
                },
                {
                    "id": "second", "from_node": "middle", "to_node": "outlet",
                    "length_m": 1.0, "diameter_m": 0.05,
                },
            ],
            root_node_id="source",
            root_pressure_bar=1e305,
        )


def test_branched_network_rejects_overflowed_downstream_demand():
    with pytest.raises(ValueError, match="downstream demand"):
        analyze_branched_pipe_network(
            nodes=[
                {"id": "source", "demand_lph": 1e308},
                {"id": "outlet", "demand_lph": 1e308},
            ],
            pipes=[{
                "id": "main",
                "from_node": "source",
                "to_node": "outlet",
                "length_m": 0.0,
                "diameter_m": 0.05,
            }],
            root_node_id="source",
            root_pressure_bar=2.0,
        )


def test_branched_network_rejects_overflowed_cumulative_elevation_change(monkeypatch):
    from irrigation.calculations import network

    monkeypatch.setattr(
        network, "calculate_hazen_williams_head_loss", lambda **kwargs: 0.0
    )
    monkeypatch.setattr(
        network, "calculate_minor_head_loss", lambda **kwargs: 0.0
    )

    with pytest.raises(ValueError, match="cumulative head losses"):
        analyze_branched_pipe_network(
            nodes=[
                {"id": "source", "elevation_m": -1e308},
                {"id": "middle", "elevation_m": 0.0},
                {"id": "outlet", "elevation_m": 1e308, "demand_lph": 1.0},
            ],
            pipes=[
                {
                    "id": "first", "from_node": "source", "to_node": "middle",
                    "length_m": 0.0, "diameter_m": 0.05,
                },
                {
                    "id": "second", "from_node": "middle", "to_node": "outlet",
                    "length_m": 0.0, "diameter_m": 0.05,
                },
            ],
            root_node_id="source",
            root_pressure_bar=1e307,
        )


def test_branched_network_rejects_overflowed_velocity_head(monkeypatch):
    from irrigation.calculations import network

    monkeypatch.setattr(
        network, "calculate_hazen_williams_head_loss", lambda **kwargs: 0.0
    )
    monkeypatch.setattr(
        network, "calculate_minor_head_loss", lambda **kwargs: 0.0
    )
    with pytest.raises(ValueError, match="velocity head"):
        analyze_branched_pipe_network(
            nodes=[{"id": "source"}, {"id": "outlet", "demand_lph": 3.6e106}],
            pipes=[{
                "id": "fast", "from_node": "source", "to_node": "outlet",
                "length_m": 0.0, "diameter_m": 1e-50,
            }],
            root_node_id="source", root_pressure_bar=2.0,
        )





def test_branched_network_accounts_for_root_local_demand_without_routing_it_through_pipes():
    result = analyze_branched_pipe_network(
        nodes=[
            {"id": "source", "demand_lph": 100.0},
            {"id": "outlet", "demand_lph": 900.0},
        ],
        pipes=[{
            "id": "main",
            "from_node": "source",
            "to_node": "outlet",
            "length_m": 10.0,
            "diameter_m": 0.04,
        }],
        root_node_id="source",
        root_pressure_bar=2.0,
    )

    assert result["total_network_demand_lph"] == pytest.approx(1000.0)
    assert result["nodes"][0]["downstream_demand_lph"] == pytest.approx(1000.0)
    assert result["pipes"][0]["flow_lph"] == pytest.approx(900.0)


@pytest.mark.parametrize(
    "limits,expected_violation",
    [
        ({"maximum_node_pressure_bar": 2.0}, "maximum_node_pressure"),
        ({"minimum_pipe_velocity_m_s": 0.6}, "minimum_pipe_velocity"),
    ],
)
def test_branched_network_assesses_upper_pressure_and_minimum_velocity(
    limits, expected_violation
):
    result = analyze_branched_pipe_network(
        nodes=[
            {"id": "source"},
            {"id": "outlet", "demand_lph": 3600.0},
        ],
        pipes=[{
            "id": "main", "from_node": "source", "to_node": "outlet",
            "length_m": 0.0, "diameter_m": 0.05,
        }],
        root_node_id="source",
        root_pressure_bar=3.0,
        **limits,
    )

    criteria = result["hydraulic_criteria"]
    assert expected_violation in criteria["violations"]
    if expected_violation == "maximum_node_pressure":
        assert result["maximum_node_pressure_bar"] == pytest.approx(3.0)
        assert criteria["maximum_pressure_compliant"] is False
    else:
        assert result["minimum_pipe_velocity_m_s"] < 0.6
        assert criteria["minimum_velocity_compliant"] is False


def test_branched_network_reports_unassessed_pressure_and_velocity_bounds_when_omitted():
    result = analyze_branched_pipe_network(
        nodes=[{"id": "source"}, {"id": "outlet", "demand_lph": 3600.0}],
        pipes=[{
            "id": "main", "from_node": "source", "to_node": "outlet",
            "length_m": 0.0, "diameter_m": 0.05,
        }],
        root_node_id="source",
        root_pressure_bar=3.0,
    )

    criteria = result["hydraulic_criteria"]
    assert criteria["maximum_node_pressure_bar"] is None
    assert criteria["minimum_pipe_velocity_m_s"] is None
    assert criteria["maximum_pressure_compliant"] is None
    assert criteria["minimum_velocity_compliant"] is None


def test_branched_network_checks_each_pipe_against_its_working_pressure_rating():
    result = analyze_branched_pipe_network(
        nodes=[{"id": "source"}, {"id": "outlet", "demand_lph": 3600.0}],
        pipes=[{
            "id": "undersized-class",
            "from_node": "source",
            "to_node": "outlet",
            "length_m": 0.0,
            "diameter_m": 0.05,
            "maximum_working_pressure_bar": 2.5,
        }],
        root_node_id="source",
        root_pressure_bar=3.0,
    )

    pipe = result["pipes"][0]
    assert pipe["maximum_operating_pressure_bar"] == pytest.approx(3.0)
    assert pipe["pressure_rating_margin_bar"] == pytest.approx(-0.5)
    assert pipe["pressure_rating_compliant"] is False
    assert result["hydraulic_criteria"]["pipe_pressure_compliant"] is False
    assert result["hydraulic_criteria"]["overall_compliant"] is False
    assert "pipe_pressure_rating" in result["hydraulic_criteria"]["violations"]


def test_branched_network_accepts_pipe_pressure_rating_above_operating_pressure():
    result = analyze_branched_pipe_network(
        nodes=[{"id": "source"}, {"id": "outlet", "demand_lph": 3600.0}],
        pipes=[{
            "id": "rated-pipe",
            "from_node": "source",
            "to_node": "outlet",
            "length_m": 0.0,
            "diameter_m": 0.05,
            "maximum_working_pressure_bar": 4.0,
        }],
        root_node_id="source",
        root_pressure_bar=3.0,
    )

    assert result["pipes"][0]["pressure_rating_compliant"] is True
    assert result["hydraulic_criteria"]["pipe_pressure_compliant"] is True
    assert result["non_compliant_pipe_pressure_count"] == 0


@pytest.mark.parametrize("rating", [0, -1, float("nan"), float("inf"), True])
def test_branched_network_rejects_invalid_pipe_pressure_rating(rating):
    with pytest.raises(ValueError, match="Maximum working pressure"):
        analyze_branched_pipe_network(
            nodes=[{"id": "source"}, {"id": "outlet", "demand_lph": 3600.0}],
            pipes=[{
                "id": "pipe",
                "from_node": "source",
                "to_node": "outlet",
                "length_m": 0.0,
                "diameter_m": 0.05,
                "maximum_working_pressure_bar": rating,
            }],
            root_node_id="source",
            root_pressure_bar=3.0,
        )
