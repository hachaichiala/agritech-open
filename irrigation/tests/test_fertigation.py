import pytest

from irrigation.calculations import calculate_fertigation_injection_rate

def test_fertigation_rate_and_event_totals():
    result = calculate_fertigation_injection_rate(
        target_nutrient_mg_l=100, irrigation_flow_m3_h=2,
        fertilizer_nutrient_fraction=0.46,
        stock_solution_concentration_kg_l=0.2, irrigation_duration_hours=3)
    assert result["rates"]["nutrient_mass_kg_h"] == pytest.approx(0.2)
    assert result["rates"]["fertilizer_mass_kg_h"] == pytest.approx(0.2 / 0.46)
    assert result["rates"]["stock_solution_injection_l_h"] == pytest.approx((0.2 / 0.46) / 0.2)
    assert result["totals"]["nutrient_mass_kg"] == pytest.approx(0.6)
    assert result["totals"]["fertilizer_mass_kg"] == pytest.approx(0.6 / 0.46)

def test_zero_target_returns_zero_dose():
    result = calculate_fertigation_injection_rate(0, 1, 0.2, 0.1, 2)
    assert result["rates"]["stock_solution_injection_l_h"] == 0
    assert result["totals"]["fertilizer_mass_kg"] == 0

@pytest.mark.parametrize("fraction", [0, -0.1, 1.01, float("inf"), True])
def test_invalid_nutrient_fraction_is_rejected(fraction):
    with pytest.raises(ValueError, match="Fertilizer nutrient fraction"):
        calculate_fertigation_injection_rate(50, 1, fraction, 0.1, 1)

@pytest.mark.parametrize("flow", [0, -1, float("nan"), True])
def test_invalid_irrigation_flow_is_rejected(flow):
    with pytest.raises(ValueError, match="Irrigation flow"):
        calculate_fertigation_injection_rate(50, flow, 0.2, 0.1, 1)

def test_invalid_stock_concentration_and_duration_are_rejected():
    with pytest.raises(ValueError, match="Stock solution concentration"):
        calculate_fertigation_injection_rate(50, 1, 0.2, 0, 1)
    with pytest.raises(ValueError, match="Irrigation duration"):
        calculate_fertigation_injection_rate(50, 1, 0.2, 0.1, 0)