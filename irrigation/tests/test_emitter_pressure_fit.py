import math

import pytest

from irrigation.calculations import fit_emitter_pressure_exponent


def test_pressure_exponent_fit_recovers_square_root_flow_response():
    result = fit_emitter_pressure_exponent([
        {"pressure_bar": 1, "emitter_flow_lph": 3},
        {"pressure_bar": 2, "emitter_flow_lph": 3 * math.sqrt(2)},
        {"pressure_bar": 4, "emitter_flow_lph": 6},
    ])
    assert result["model"]["pressure_exponent_x"] == pytest.approx(0.5)
    assert result["model"]["flow_coefficient_k"] == pytest.approx(3)
    assert result["fit"]["r_squared_log_space"] == pytest.approx(1)


def test_pressure_compensating_like_response_has_low_exponent():
    result = fit_emitter_pressure_exponent([
        {"pressure_bar": 1, "emitter_flow_lph": 4},
        {"pressure_bar": 2, "emitter_flow_lph": 4.05},
        {"pressure_bar": 4, "emitter_flow_lph": 4.1},
    ])
    assert result["model"]["pressure_exponent_x"] < 0.1


def test_pressure_flow_measurements_are_sorted():
    result = fit_emitter_pressure_exponent([
        {"pressure_bar": 4, "emitter_flow_lph": 6},
        {"pressure_bar": 1, "emitter_flow_lph": 3},
        {"pressure_bar": 2, "emitter_flow_lph": 3 * math.sqrt(2)},
    ])
    assert [item["pressure_bar"] for item in result["fit"]["measurements"]] == [1, 2, 4]


@pytest.mark.parametrize(
    "measurements",
    [
        [],
        [{"pressure_bar": 1, "emitter_flow_lph": 3}],
        [
            {"pressure_bar": 1, "emitter_flow_lph": 3},
            {"pressure_bar": 1, "emitter_flow_lph": 4},
            {"pressure_bar": 2, "emitter_flow_lph": 5},
        ],
        [
            {"pressure_bar": 0, "emitter_flow_lph": 3},
            {"pressure_bar": 2, "emitter_flow_lph": 4},
            {"pressure_bar": 4, "emitter_flow_lph": 5},
        ],
        [
            {"pressure_bar": 1, "emitter_flow_lph": 0},
            {"pressure_bar": 2, "emitter_flow_lph": 4},
            {"pressure_bar": 4, "emitter_flow_lph": 5},
        ],
    ],
)
def test_invalid_emitter_pressure_measurements_are_rejected(measurements):
    with pytest.raises(ValueError):
        fit_emitter_pressure_exponent(measurements)


def test_non_finite_pressure_response_is_rejected():
    with pytest.raises(ValueError):
        fit_emitter_pressure_exponent([
            {"pressure_bar": 1e-308, "emitter_flow_lph": 1e308},
            {"pressure_bar": 1, "emitter_flow_lph": 1e-308},
            {"pressure_bar": 1e308, "emitter_flow_lph": 1e308},
        ])
