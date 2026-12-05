import pytest

from irrigation.calculations import calculate_actual_fertigation_concentration


def test_actual_fertigation_concentration_includes_source_nutrient():
    result = calculate_actual_fertigation_concentration(
        stock_nutrient_concentration_mg_l=80000,
        measured_injector_flow_lph=3,
        irrigation_flow_m3_h=3,
        source_nutrient_concentration_mg_l=20,
    )
    delivered = result["delivered_concentration"]
    assert delivered["added_nutrient_concentration_mg_l"] == pytest.approx(80)
    assert delivered["final_nutrient_concentration_mg_l"] == pytest.approx(100)


def test_zero_stock_concentration_returns_source_concentration():
    result = calculate_actual_fertigation_concentration(0, 3, 3, 25)
    assert result["delivered_concentration"]["final_nutrient_concentration_mg_l"] == 25


def test_higher_irrigation_flow_reduces_added_concentration():
    low = calculate_actual_fertigation_concentration(80000, 3, 3)
    high = calculate_actual_fertigation_concentration(80000, 3, 6)
    assert high["delivered_concentration"]["added_nutrient_concentration_mg_l"] == pytest.approx(
        low["delivered_concentration"]["added_nutrient_concentration_mg_l"] / 2
    )


@pytest.mark.parametrize(
    "kwargs",
    [
        {"stock_nutrient_concentration_mg_l": -1},
        {"measured_injector_flow_lph": 0},
        {"irrigation_flow_m3_h": 0},
        {"source_nutrient_concentration_mg_l": -1},
        {"stock_nutrient_concentration_mg_l": True},
        {"irrigation_flow_m3_h": float("inf")},
    ],
)
def test_invalid_actual_fertigation_inputs_are_rejected(kwargs):
    values = {
        "stock_nutrient_concentration_mg_l": 80000,
        "measured_injector_flow_lph": 3,
        "irrigation_flow_m3_h": 3,
    }
    values.update(kwargs)
    with pytest.raises(ValueError):
        calculate_actual_fertigation_concentration(**values)


def test_non_finite_fertigation_concentration_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_actual_fertigation_concentration(1e308, 1e308, 1e-308)
