import math

import pytest

from irrigation.calculations import calculate_rectangular_spillway_flow


def test_rectangular_spillway_flow_matches_weir_equation():
    result = calculate_rectangular_spillway_flow(
        weir_width_m=1.0,
        head_over_crest_m=0.2,
        discharge_coefficient=0.62,
    )
    expected = (2 / 3) * 0.62 * 1.0 * math.sqrt(2 * 9.80665) * 0.2 ** 1.5
    assert result["discharge"]["flow_m3_s"] == pytest.approx(expected)
    assert result["discharge"]["flow_m3_h"] == pytest.approx(expected * 3600)
    assert result["discharge"]["flow_l_s"] == pytest.approx(expected * 1000)


def test_spillway_flow_scales_linearly_with_width():
    one = calculate_rectangular_spillway_flow(1, 0.2, 0.62)
    two = calculate_rectangular_spillway_flow(2, 0.2, 0.62)
    assert two["discharge"]["flow_m3_s"] == pytest.approx(
        2 * one["discharge"]["flow_m3_s"]
    )


def test_spillway_flow_scales_with_head_to_three_halves():
    one = calculate_rectangular_spillway_flow(1, 0.2, 0.62)
    two = calculate_rectangular_spillway_flow(1, 0.4, 0.62)
    assert two["discharge"]["flow_m3_s"] == pytest.approx(
        2 ** 1.5 * one["discharge"]["flow_m3_s"]
    )


@pytest.mark.parametrize(
    "width, head, coefficient",
    [
        (0, 0.2, 0.62),
        (1, 0, 0.62),
        (1, 0.2, 0),
        (-1, 0.2, 0.62),
        (1, float("inf"), 0.62),
        (True, 0.2, 0.62),
    ],
)
def test_invalid_spillway_inputs_are_rejected(width, head, coefficient):
    with pytest.raises(ValueError):
        calculate_rectangular_spillway_flow(width, head, coefficient)


def test_non_finite_spillway_flow_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_rectangular_spillway_flow(1e308, 1e308, 1)
