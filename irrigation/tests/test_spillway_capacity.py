import pytest

from irrigation.calculations import assess_spillway_capacity


def test_spillway_capacity_meets_design_flow_and_margin():
    result = assess_spillway_capacity(0.2, 0.3, 25)
    assessment = result["assessment"]
    assert assessment["required_spillway_capacity_m3_s"] == pytest.approx(0.25)
    assert assessment["actual_capacity_margin_percent"] == pytest.approx(50)
    assert assessment["status"] == "capacity_adequate"
    assert assessment["capacity_surplus_above_requirement_m3_s"] == pytest.approx(0.05)


def test_spillway_capacity_shortfall_is_reported():
    result = assess_spillway_capacity(0.2, 0.22, 25)
    assessment = result["assessment"]
    assert assessment["status"] == "capacity_insufficient"
    assert assessment["capacity_deficit_m3_s"] == pytest.approx(0.03)


def test_exact_required_capacity_is_adequate():
    result = assess_spillway_capacity(0.2, 0.25, 25)
    assert result["assessment"]["status"] == "capacity_adequate"


@pytest.mark.parametrize(
    "inflow, capacity, margin",
    [
        (0, 0.2, 10),
        (0.2, 0, 10),
        (-1, 0.2, 10),
        (0.2, -1, 10),
        (0.2, 0.3, -1),
        (True, 0.3, 10),
        (0.2, float("inf"), 10),
    ],
)
def test_invalid_spillway_capacity_inputs_are_rejected(inflow, capacity, margin):
    with pytest.raises(ValueError):
        assess_spillway_capacity(inflow, capacity, margin)


def test_non_finite_required_capacity_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        assess_spillway_capacity(1e308, 1e308, 1e308)
