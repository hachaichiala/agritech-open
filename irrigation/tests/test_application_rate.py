import pytest

from irrigation.calculations import calculate_irrigation_application_rate


def test_application_rate_uses_flow_per_wetted_area():
    result = calculate_irrigation_application_rate(800, 40)
    assert result["application"]["average_application_rate_mm_h"] == pytest.approx(20)
    assert result["infiltration_comparison"] is None


def test_application_rate_compares_with_measured_infiltration():
    result = calculate_irrigation_application_rate(800, 40, 15)
    comparison = result["infiltration_comparison"]
    assert comparison["application_to_infiltration_ratio"] == pytest.approx(20 / 15)
    assert comparison["status"] == "potential_surface_accumulation"


def test_application_rate_below_infiltration_rate_is_within_screening_limit():
    result = calculate_irrigation_application_rate(400, 40, 15)
    assert result["infiltration_comparison"]["status"] == "application_rate_within_infiltration_rate"


@pytest.mark.parametrize(
    "flow, area, infiltration",
    [
        (0, 40, None),
        (800, 0, None),
        (-1, 40, None),
        (800, 40, 0),
        (True, 40, None),
        (800, float("inf"), None),
    ],
)
def test_invalid_application_rate_inputs_are_rejected(flow, area, infiltration):
    with pytest.raises(ValueError):
        calculate_irrigation_application_rate(flow, area, infiltration)


def test_non_finite_application_rate_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_irrigation_application_rate(1e308, 1e-308)
