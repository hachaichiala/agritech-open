import pytest

from irrigation.calculations import estimate_reservoir_sediment_capacity_loss


def test_sediment_depth_samples_estimate_capacity_loss():
    result = estimate_reservoir_sediment_capacity_loss(
        total_reservoir_capacity_m3=1000,
        reservoir_surface_area_m2=1000,
        sediment_depth_measurements_m=[0.2, 0.3, 0.4],
    )
    assessment = result["capacity_assessment"]
    assert result["measurements"]["mean_sediment_depth_m"] == pytest.approx(0.3)
    assert assessment["estimated_sediment_volume_m3"] == pytest.approx(300)
    assert assessment["estimated_capacity_loss_percent"] == pytest.approx(30)
    assert assessment["estimated_remaining_capacity_m3"] == pytest.approx(700)


def test_sediment_volume_exceeding_capacity_is_flagged():
    result = estimate_reservoir_sediment_capacity_loss(100, 100, [1.0, 1.2, 1.4])
    assessment = result["capacity_assessment"]
    assert assessment["estimated_sediment_volume_m3"] == pytest.approx(120)
    assert assessment["status"] == "sediment_estimate_exceeds_total_capacity"


def test_zero_sediment_depth_means_no_capacity_loss():
    result = estimate_reservoir_sediment_capacity_loss(100, 100, [0, 0, 0])
    assert result["capacity_assessment"]["estimated_capacity_loss_percent"] == 0
    assert result["capacity_assessment"]["estimated_remaining_capacity_m3"] == 100


@pytest.mark.parametrize(
    "capacity, area, depths",
    [
        (0, 100, [0.1, 0.2, 0.3]),
        (100, 0, [0.1, 0.2, 0.3]),
        (100, 100, []),
        (100, 100, [0.1, 0.2]),
        (100, 100, [0.1, -0.2, 0.3]),
        (100, 100, [0.1, True, 0.3]),
        (100, 100, [0.1, 0.2, float("inf")]),
    ],
)
def test_invalid_reservoir_sediment_inputs_are_rejected(capacity, area, depths):
    with pytest.raises(ValueError):
        estimate_reservoir_sediment_capacity_loss(capacity, area, depths)


def test_non_finite_sediment_volume_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        estimate_reservoir_sediment_capacity_loss(1e308, 1e308, [1e308, 1e308, 1e308])
