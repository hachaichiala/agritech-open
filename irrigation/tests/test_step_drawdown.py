import pytest

from irrigation.calculations import analyze_step_drawdown_test


def test_step_drawdown_regression_recovers_jacob_coefficients():
    result = analyze_step_drawdown_test([
        {"flow_m3_h": 1, "drawdown_m": 2.5},
        {"flow_m3_h": 2, "drawdown_m": 6},
    ])
    assert result["coefficients"]["aquifer_loss_B_m_per_m3_h"] == pytest.approx(2)
    assert result["coefficients"]["well_loss_C_m_per_m3_h_squared"] == pytest.approx(0.5)
    first, second = result["fit"]["steps"]
    assert first["aquifer_loss_m"] == pytest.approx(2)
    assert first["well_loss_m"] == pytest.approx(0.5)
    assert first["modeled_well_efficiency_percent"] == pytest.approx(80)
    assert second["predicted_drawdown_m"] == pytest.approx(6)
    assert result["fit"]["r_squared"] == pytest.approx(1)


def test_step_drawdown_regression_handles_three_steps():
    result = analyze_step_drawdown_test([
        {"flow_m3_h": 1, "drawdown_m": 2.5},
        {"flow_m3_h": 2, "drawdown_m": 6},
        {"flow_m3_h": 3, "drawdown_m": 10.5},
    ])
    assert result["coefficients"]["aquifer_loss_B_m_per_m3_h"] == pytest.approx(2)
    assert result["coefficients"]["well_loss_C_m_per_m3_h_squared"] == pytest.approx(0.5)
    assert result["fit"]["r_squared"] == pytest.approx(1)


@pytest.mark.parametrize(
    "steps",
    [
        [],
        [{"flow_m3_h": 1, "drawdown_m": 2}],
        [{"flow_m3_h": 1, "drawdown_m": 2}, {"flow_m3_h": 1, "drawdown_m": 3}],
        [{"flow_m3_h": 0, "drawdown_m": 2}, {"flow_m3_h": 1, "drawdown_m": 3}],
        [{"flow_m3_h": 1, "drawdown_m": 0}, {"flow_m3_h": 2, "drawdown_m": 3}],
        [{"flow_m3_h": 1, "drawdown_m": 2}, {"flow_m3_h": 2, "drawdown_m": 1}],
    ],
)
def test_invalid_step_drawdown_data_are_rejected(steps):
    with pytest.raises(ValueError):
        analyze_step_drawdown_test(steps)


def test_non_finite_step_values_are_rejected():
    with pytest.raises(ValueError):
        analyze_step_drawdown_test([
            {"flow_m3_h": float("inf"), "drawdown_m": 2},
            {"flow_m3_h": 2, "drawdown_m": 3},
        ])


def test_negative_regression_coefficients_are_rejected():
    with pytest.raises(ValueError, match="coefficients are negative"):
        analyze_step_drawdown_test([
            {"flow_m3_h": 1, "drawdown_m": 4},
            {"flow_m3_h": 2, "drawdown_m": 5},
        ])


def test_extreme_finite_flow_that_overflows_squared_term_is_rejected():
    with pytest.raises(ValueError, match="Squared pumping flow"):
        analyze_step_drawdown_test([
            {"flow_m3_h": 1e308, "drawdown_m": 1},
            {"flow_m3_h": 1e307, "drawdown_m": 2},
        ])
