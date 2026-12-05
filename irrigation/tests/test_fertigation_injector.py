import pytest

from irrigation.calculations import assess_fertigation_injector_flow


def test_measured_injector_flow_matches_nominal_rate():
    result = assess_fertigation_injector_flow(2, 30, 4)
    assessment = result["assessment"]
    assert assessment["measured_injector_flow_lph"] == pytest.approx(4)
    assert assessment["flow_deviation_percent"] == pytest.approx(0)
    assert assessment["status"] == "within_tolerance"


def test_under_and_over_injection_are_classified():
    under = assess_fertigation_injector_flow(1.5, 30, 4, 5)
    over = assess_fertigation_injector_flow(2.5, 30, 4, 5)
    assert under["assessment"]["status"] == "under_injection"
    assert over["assessment"]["status"] == "over_injection"


def test_exact_deviation_boundary_is_accepted():
    result = assess_fertigation_injector_flow(1.8, 30, 4, 10)
    assert result["assessment"]["status"] == "within_tolerance"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"measured_stock_volume_l": 0},
        {"measurement_duration_minutes": 0},
        {"nominal_injector_flow_lph": 0},
        {"acceptable_deviation_percent": -1},
        {"measured_stock_volume_l": True},
        {"measurement_duration_minutes": float("inf")},
    ],
)
def test_invalid_injector_calibration_inputs_are_rejected(kwargs):
    values = {
        "measured_stock_volume_l": 2,
        "measurement_duration_minutes": 30,
        "nominal_injector_flow_lph": 4,
    }
    values.update(kwargs)
    with pytest.raises(ValueError):
        assess_fertigation_injector_flow(**values)


def test_non_finite_injector_flow_result_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        assess_fertigation_injector_flow(1e308, 1e-308, 1)
