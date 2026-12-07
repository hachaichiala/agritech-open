import pytest

from irrigation.calculations import estimate_crop_yield_response_to_water_deficit


def test_fao_yield_response_estimates_reduction_from_et_deficit():
    result = estimate_crop_yield_response_to_water_deficit(
        potential_yield=10,
        yield_response_factor_ky=1.25,
        actual_crop_et_mm=400,
        maximum_crop_et_mm=500,
    )
    response = result["response"]
    assert response["relative_et_deficit_fraction"] == pytest.approx(0.2)
    assert response["relative_yield_reduction_fraction"] == pytest.approx(0.25)
    assert response["relative_yield_reduction_percent"] == pytest.approx(25)
    assert response["estimated_actual_yield"] == pytest.approx(7.5)
    assert response["status"] == "within_linear_response_range"


def test_no_water_deficit_gives_no_yield_reduction():
    result = estimate_crop_yield_response_to_water_deficit(10, 1.2, 500, 500)
    assert result["response"]["relative_yield_reduction_percent"] == 0
    assert result["response"]["estimated_actual_yield"] == pytest.approx(10)


def test_severe_deficit_outside_linear_response_range_is_flagged():
    result = estimate_crop_yield_response_to_water_deficit(10, 2, 0, 500)
    assert result["response"]["relative_yield_reduction_percent"] == 200
    assert result["response"]["estimated_actual_yield"] is None
    assert result["response"]["status"] == "outside_linear_response_range"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"potential_yield": 0},
        {"yield_response_factor_ky": -1},
        {"actual_crop_et_mm": -1},
        {"maximum_crop_et_mm": 0},
        {"actual_crop_et_mm": 501},
        {"potential_yield": True},
        {"maximum_crop_et_mm": float("inf")},
    ],
)
def test_invalid_yield_response_inputs_are_rejected(kwargs):
    values = {
        "potential_yield": 10,
        "yield_response_factor_ky": 1.2,
        "actual_crop_et_mm": 400,
        "maximum_crop_et_mm": 500,
    }
    values.update(kwargs)
    with pytest.raises(ValueError):
        estimate_crop_yield_response_to_water_deficit(**values)


def test_non_finite_yield_response_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        estimate_crop_yield_response_to_water_deficit(
            1e308, 1e308, 0, 1e-308
        )
