import pytest

from irrigation.calculations import assess_field_pressure_uniformity


def test_pressure_spread_predicts_flow_variation_for_half_power_emitter():
    result = assess_field_pressure_uniformity([1.0, 1.5, 2.0], 0.5)
    pressure = result["pressure"]
    flow = result["emitter_flow_implication"]
    assert pressure["mean_pressure_bar"] == pytest.approx(1.5)
    assert pressure["pressure_spread_percent_of_mean"] == pytest.approx(66.6666667)
    assert flow["predicted_minimum_to_maximum_emitter_flow_ratio"] == pytest.approx(
        (1 / 2) ** 0.5
    )
    assert flow["predicted_flow_variation_percent"] == pytest.approx(
        (1 - (1 / 2) ** 0.5) * 100
    )


def test_zero_pressure_exponent_predicts_no_flow_variation():
    result = assess_field_pressure_uniformity([1, 2, 3], 0)
    assert result["emitter_flow_implication"]["predicted_flow_variation_percent"] == 0


@pytest.mark.parametrize(
    "pressures, exponent",
    [
        ([], 0.5),
        ([1], 0.5),
        ([0, 1], 0.5),
        ([1, -1], 0.5),
        ([1, float("inf")], 0.5),
        ([1, 2], -0.1),
        ([1, 2], float("nan")),
        ([1, 2], True),
    ],
)
def test_invalid_field_pressure_inputs_are_rejected(pressures, exponent):
    with pytest.raises(ValueError):
        assess_field_pressure_uniformity(pressures, exponent)


def test_extreme_pressure_ratio_reports_negligible_predicted_flow():
    result = assess_field_pressure_uniformity([1e-308, 1e308], 1e308)
    assert result["emitter_flow_implication"]["predicted_minimum_to_maximum_emitter_flow_ratio"] == 0
    assert result["emitter_flow_implication"]["predicted_flow_variation_percent"] == 100
