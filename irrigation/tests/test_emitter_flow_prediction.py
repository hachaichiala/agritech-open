import math

import pytest

from irrigation.calculations import predict_emitter_flow_at_pressure


def test_emitter_flow_prediction_uses_reference_pressure_ratio():
    result = predict_emitter_flow_at_pressure(4, 1, 4, 0.5)
    prediction = result["prediction"]
    assert prediction["predicted_emitter_flow_lph"] == pytest.approx(8)
    assert prediction["predicted_to_reference_flow_ratio"] == pytest.approx(2)
    assert prediction["predicted_flow_change_percent"] == pytest.approx(100)


def test_zero_exponent_predicts_constant_flow():
    result = predict_emitter_flow_at_pressure(4, 1, 5, 0)
    assert result["prediction"]["predicted_emitter_flow_lph"] == pytest.approx(4)


def test_lower_pressure_reduces_flow_for_positive_exponent():
    result = predict_emitter_flow_at_pressure(4, 4, 1, 0.5)
    assert result["prediction"]["predicted_emitter_flow_lph"] == pytest.approx(2)


@pytest.mark.parametrize(
    "flow, reference_pressure, target_pressure, exponent",
    [
        (0, 1, 2, 0.5),
        (4, 0, 2, 0.5),
        (4, 1, 0, 0.5),
        (4, 1, 2, -0.1),
        (True, 1, 2, 0.5),
        (4, float("inf"), 2, 0.5),
        (4, 1, 2, float("nan")),
    ],
)
def test_invalid_emitter_flow_prediction_inputs_are_rejected(
    flow, reference_pressure, target_pressure, exponent
):
    with pytest.raises(ValueError):
        predict_emitter_flow_at_pressure(
            flow, reference_pressure, target_pressure, exponent
        )


def test_overflowing_predicted_emitter_flow_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        predict_emitter_flow_at_pressure(1e308, 1e-308, 1e308, 1e308)
