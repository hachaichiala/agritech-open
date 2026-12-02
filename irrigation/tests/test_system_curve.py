import math
import pytest

from irrigation.calculations.system_curve import build_system_curve


def _build(**overrides):
    values = {
        "flow_rates_m3_s": [0.0, 0.0005, 0.001],
        "static_elevation_difference_m": 2.0,
        "required_sector_inlet_pressure_bar": 2.0,
        "upstream_pipe_length_m": 100.0,
        "upstream_pipe_diameter_m": 0.05,
        "hazen_williams_c": 150,
        "local_loss_coefficient": 3.0,
    }
    values.update(overrides)
    return build_system_curve(**values)


def test_builds_curve_with_friction_and_local_losses():
    result = _build()
    curve = result["system_curve"]
    details = result["flow_details"]

    assert len(curve) == 3
    assert curve[0][0] == 0.0
    assert curve[0][1] == pytest.approx(2.0 + 2.0 * 10.197162129779)
    assert curve[1][1] > curve[0][1]
    assert curve[2][1] > curve[1][1]
    assert details[0]["friction_loss_m"] == 0.0
    assert details[0]["local_loss_m"] == 0.0
    assert details[2]["velocity_m_s"] > details[1]["velocity_m_s"]


def test_builds_curve_without_local_losses():
    result = _build(local_loss_coefficient=0.0)
    assert result["flow_details"][1]["local_loss_m"] == 0.0
    assert result["flow_details"][1]["friction_loss_m"] > 0.0


def test_curve_head_increases_with_flow():
    result = _build(flow_rates_m3_s=[0.0001, 0.0003, 0.0008])
    heads = [head for _, head in result["system_curve"]]
    assert heads[0] < heads[1] < heads[2]


@pytest.mark.parametrize("flows", [
    [], [0.0], [0.0, 0.0], [0.001, 0.0005],
    [-0.001, 0.001], [0.0, float("nan")],
    [0.0, float("inf")], [0.0, True],
])
def test_rejects_invalid_flow_points(flows):
    with pytest.raises(ValueError):
        _build(flow_rates_m3_s=flows)


@pytest.mark.parametrize("overrides", [
    {"upstream_pipe_length_m": -1.0},
    {"upstream_pipe_diameter_m": 0.0},
    {"hazen_williams_c": 0.0},
    {"local_loss_coefficient": -1.0},
    {"local_loss_coefficient": float("nan")},
    {"static_elevation_difference_m": float("inf")},
    {"required_sector_inlet_pressure_bar": 0.0},
])
def test_rejects_invalid_system_parameters(overrides):
    with pytest.raises(ValueError):
        _build(**overrides)


def test_all_returned_hydraulic_details_are_finite():
    result = _build()
    for item in result["flow_details"]:
        assert all(math.isfinite(value) for value in item.values())


def test_returns_model_assumptions():
    result = _build()
    assert result["method"] == "hazen_williams_friction_plus_k_factor_local_losses"
    assert len(result["assumptions"]) == 4


@pytest.mark.parametrize("diameter", [1e-200, 1e200])
def test_rejects_unrepresentable_pipe_cross_section_area(diameter):
    with pytest.raises(ValueError, match="cross-sectional area"):
        _build(upstream_pipe_diameter_m=diameter)


def test_rejects_unrepresentable_pipe_velocity():
    with pytest.raises(ValueError, match="pipe velocity"):
        _build(
            flow_rates_m3_s=[0.0, 0.001],
            upstream_pipe_length_m=0.0,
            upstream_pipe_diameter_m=1e-160,
            local_loss_coefficient=0.0,
        )


def test_rejects_overflow_in_local_head_loss_calculation():
    with pytest.raises(ValueError, match="local head loss"):
        _build(
            flow_rates_m3_s=[0.0, 1e155],
            upstream_pipe_length_m=0.0,
            upstream_pipe_diameter_m=1.0,
            local_loss_coefficient=1.0,
        )


def test_local_head_loss_matches_velocity_head_formula():
    result = _build(
        flow_rates_m3_s=[0.0005, 0.001],
        upstream_pipe_length_m=0.0,
        local_loss_coefficient=3.0,
    )
    for item in result["flow_details"]:
        expected = 3.0 * item["velocity_m_s"] ** 2 / (2.0 * 9.80665)
        assert item["local_loss_m"] == pytest.approx(expected)


def test_doubling_local_loss_coefficient_doubles_local_head_loss():
    single = _build(local_loss_coefficient=2.0)
    doubled = _build(local_loss_coefficient=4.0)
    for first, second in zip(single["flow_details"], doubled["flow_details"]):
        assert second["local_loss_m"] == pytest.approx(
            2.0 * first["local_loss_m"]
        )


def test_zero_length_pipe_removes_friction_but_preserves_local_losses():
    result = _build(upstream_pipe_length_m=0.0)
    for item in result["flow_details"]:
        assert item["friction_loss_m"] == 0.0
        if item["flow_m3_s"] > 0.0:
            assert item["local_loss_m"] > 0.0
        else:
            assert item["local_loss_m"] == 0.0



def test_filtration_train_losses_are_included_in_system_curve():
    baseline = _build(flow_rates_m3_s=[0.0, 0.001])
    filtered = _build(
        flow_rates_m3_s=[0.0, 0.001],
        filtration_components=[{
            "name": "disc_filter",
            "rated_flow_lph": 3600.0,
            "reference_head_loss_m": 1.0,
            "exponent": 2.0,
        }],
    )

    assert filtered["flow_details"][0]["filtration_loss_m"] == 0.0
    assert filtered["flow_details"][1]["filtration_loss_m"] == pytest.approx(1.0)
    assert filtered["system_curve"][1][1] - baseline["system_curve"][1][1] == pytest.approx(1.0)
    assert filtered["method"] == "hazen_williams_friction_plus_local_and_filtration_losses"
