import pytest

from irrigation.calculations import calculate_reservoir_evaporation_loss


def test_reservoir_evaporation_converts_depth_to_daily_volume():
    result = calculate_reservoir_evaporation_loss(
        et0_mm_day=5,
        water_surface_area_m2=20,
        reservoir_evaporation_coefficient=1.1,
    )
    assert result["evaporation"]["estimated_depth_mm_day"] == pytest.approx(5.5)
    assert result["evaporation"]["estimated_volume_l_day"] == pytest.approx(110)
    assert result["evaporation"]["estimated_volume_m3_day"] == pytest.approx(0.11)


def test_zero_reference_et_or_coefficient_gives_zero_loss():
    result = calculate_reservoir_evaporation_loss(0, 20, 1.1)
    assert result["evaporation"]["estimated_volume_l_day"] == 0
    result = calculate_reservoir_evaporation_loss(5, 20, 0)
    assert result["evaporation"]["estimated_volume_l_day"] == 0


@pytest.mark.parametrize(
    "et0, area, coefficient",
    [
        (-1, 20, 1),
        (5, 0, 1),
        (5, 20, -1),
        (float("inf"), 20, 1),
        (5, float("nan"), 1),
        (True, 20, 1),
    ],
)
def test_invalid_reservoir_evaporation_inputs_are_rejected(et0, area, coefficient):
    with pytest.raises(ValueError):
        calculate_reservoir_evaporation_loss(et0, area, coefficient)


def test_overflowing_evaporation_calculation_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_reservoir_evaporation_loss(1e308, 1e308, 1e308)


import pytest

from irrigation.calculations import estimate_reservoir_evaporation


def test_reservoir_evaporation_depth_and_volume():
    result = estimate_reservoir_evaporation(
        pan_evaporation_mm_day=8,
        reservoir_pan_coefficient=0.7,
        reservoir_surface_area_m2=100,
    )
    evaporation = result["evaporation"]
    assert evaporation["estimated_reservoir_evaporation_mm_day"] == pytest.approx(5.6)
    assert evaporation["estimated_reservoir_evaporation_volume_m3_day"] == pytest.approx(0.56)
    assert evaporation["estimated_reservoir_evaporation_volume_l_day"] == pytest.approx(560)


def test_zero_pan_evaporation_produces_zero_reservoir_loss():
    result = estimate_reservoir_evaporation(0, 0.7, 100)
    assert result["evaporation"]["estimated_reservoir_evaporation_volume_m3_day"] == 0


@pytest.mark.parametrize(
    "pan, coefficient, area",
    [
        (-1, 0.7, 100),
        (8, 0, 100),
        (8, -0.1, 100),
        (8, 0.7, 0),
        (True, 0.7, 100),
        (8, float("inf"), 100),
    ],
)
def test_invalid_reservoir_evaporation_inputs_are_rejected(pan, coefficient, area):
    with pytest.raises(ValueError):
        estimate_reservoir_evaporation(pan, coefficient, area)


def test_non_finite_reservoir_evaporation_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        estimate_reservoir_evaporation(1e308, 1e308, 1e308)
