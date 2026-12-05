import pytest

from irrigation.calculations import assess_emitter_discharge_against_nominal


def test_emitter_samples_are_compared_with_nominal_flow():
    result = assess_emitter_discharge_against_nominal(
        nominal_emitter_flow_lph=4,
        measured_emitter_flows_lph=[3.0, 3.2, 3.5, 4.0],
        acceptable_mean_deviation_percent=10,
        minimum_individual_flow_percent=85,
    )
    measurements = result["measurements"]
    assert measurements["mean_measured_flow_lph"] == pytest.approx(3.425)
    assert measurements["mean_deviation_from_nominal_percent"] == pytest.approx(-14.375)
    assert measurements["mean_discharge_status"] == "mean_under_discharge"
    assert measurements["emitters_below_individual_flow_limit_count"] == 2


def test_mean_discharge_within_tolerance_is_reported():
    result = assess_emitter_discharge_against_nominal(4, [3.8, 4, 4.1, 4.1], 10, 75)
    assert result["measurements"]["mean_discharge_status"] == "mean_within_tolerance"


def test_mean_over_discharge_is_reported():
    result = assess_emitter_discharge_against_nominal(4, [4.5, 4.6, 4.7, 4.8], 10, 75)
    assert result["measurements"]["mean_discharge_status"] == "mean_over_discharge"


@pytest.mark.parametrize(
    "nominal, measured, tolerance, minimum",
    [
        (0, [4, 4, 4, 4], 10, 75),
        (4, [4, 4, 4], 10, 75),
        (4, [4, 4, 4, 4], 0, 75),
        (4, [4, 4, 4, 4], 10, 0),
        (4, [4, 4, 4, 4], 10, 101),
        (4, [4, 4, 4, 0], 10, 75),
        (4, [4, 4, 4, True], 10, 75),
    ],
)
def test_invalid_emitter_nominal_comparison_inputs_are_rejected(
    nominal, measured, tolerance, minimum
):
    with pytest.raises(ValueError):
        assess_emitter_discharge_against_nominal(
            nominal, measured, tolerance, minimum
        )


def test_non_finite_emitter_comparison_is_rejected():
    with pytest.raises(ValueError):
        assess_emitter_discharge_against_nominal(
            1e-308, [1e308, 1e308, 1e308, 1e308], 10, 75
        )
