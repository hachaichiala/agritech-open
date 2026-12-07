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
