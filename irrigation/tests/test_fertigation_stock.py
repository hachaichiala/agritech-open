import pytest

from irrigation.calculations import calculate_fertigation_stock_solution


def test_stock_solution_mass_accounts_for_source_nutrient_and_injection_ratio():
    result = calculate_fertigation_stock_solution(
        target_nutrient_concentration_mg_l=100,
        source_nutrient_concentration_mg_l=20,
        irrigation_flow_m3_h=3,
        injector_flow_lph=3,
        stock_tank_volume_l=100,
        nutrient_mass_fraction=0.2,
    )
    stock = result["stock_solution"]
    assert stock["required_stock_nutrient_concentration_mg_l"] == pytest.approx(80000)
    assert stock["nutrient_mass_kg"] == pytest.approx(8)
    assert stock["fertilizer_product_mass_kg"] == pytest.approx(40)
    assert stock["fertilizer_product_concentration_kg_l"] == pytest.approx(0.4)
    assert stock["estimated_injection_duration_hours"] == pytest.approx(100 / 3)


def test_zero_net_nutrient_addition_requires_no_fertilizer():
    result = calculate_fertigation_stock_solution(
        100, 3, 3, 100, 0.2, source_nutrient_concentration_mg_l=100
    )
    assert result["stock_solution"]["fertilizer_product_mass_kg"] == 0


def test_higher_injector_flow_reduces_required_stock_concentration():
    slow = calculate_fertigation_stock_solution(100, 3, 3, 100, 0.2)
    fast = calculate_fertigation_stock_solution(100, 3, 6, 100, 0.2)
    assert fast["stock_solution"]["required_stock_nutrient_concentration_mg_l"] == pytest.approx(
        slow["stock_solution"]["required_stock_nutrient_concentration_mg_l"] / 2
    )


@pytest.mark.parametrize(
    "kwargs",
    [
        {"target_nutrient_concentration_mg_l": -1},
        {"source_nutrient_concentration_mg_l": 101},
        {"irrigation_flow_m3_h": 0},
        {"injector_flow_lph": 0},
        {"stock_tank_volume_l": 0},
        {"nutrient_mass_fraction": 0},
        {"nutrient_mass_fraction": 1.1},
        {"irrigation_flow_m3_h": True},
    ],
)
def test_invalid_fertigation_stock_inputs_are_rejected(kwargs):
    values = {
        "target_nutrient_concentration_mg_l": 100,
        "irrigation_flow_m3_h": 3,
        "injector_flow_lph": 3,
        "stock_tank_volume_l": 100,
        "nutrient_mass_fraction": 0.2,
    }
    values.update(kwargs)
    with pytest.raises(ValueError):
        calculate_fertigation_stock_solution(**values)


def test_non_finite_stock_solution_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_fertigation_stock_solution(1e308, 1e308, 1e-308, 1e308, 1e-308)
