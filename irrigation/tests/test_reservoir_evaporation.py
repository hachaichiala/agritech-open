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
