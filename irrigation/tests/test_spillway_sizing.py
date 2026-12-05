import pytest

from irrigation.calculations import (
    calculate_rectangular_spillway_flow,
    calculate_required_rectangular_spillway_width,
)


def test_required_spillway_width_reverses_discharge_equation():
    target_flow = 0.25
    head = 0.2
    coefficient = 0.62
    result = calculate_required_rectangular_spillway_width(
        target_flow, head, coefficient
    )
    width = result["design"]["required_clear_weir_width_m"]
    check = calculate_rectangular_spillway_flow(width, head, coefficient)
    assert check["discharge"]["flow_m3_s"] == pytest.approx(target_flow)
    assert result["design"]["target_discharge_m3_h"] == pytest.approx(900)


@pytest.mark.parametrize(
    "flow, head, coefficient",
    [
        (0, 0.2, 0.62),
        (0.25, 0, 0.62),
        (0.25, 0.2, 0),
        (-1, 0.2, 0.62),
        (float("inf"), 0.2, 0.62),
        (0.25, True, 0.62),
    ],
)
def test_invalid_spillway_sizing_inputs_are_rejected(flow, head, coefficient):
    with pytest.raises(ValueError):
        calculate_required_rectangular_spillway_width(flow, head, coefficient)


def test_non_finite_required_width_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_required_rectangular_spillway_width(1e308, 1e-308, 1e-308)
