import pytest

from irrigation.calculations.blend_volume import calculate_irrigation_blend_volumes


def test_blend_volume_plan_calculates_source_volumes_and_target_ecw():
    result = calculate_irrigation_blend_volumes(0.4, 2.0, 1.0, 10)
    assert result["low_source_volume_m3"] == pytest.approx(6.25)
    assert result["high_source_volume_m3"] == pytest.approx(3.75)
    assert result["estimated_blended_ecw_ds_m_at_25_c"] == pytest.approx(1.0)


@pytest.mark.parametrize(
    ("target", "expected_low", "expected_high"),
    [(0.4, 10.0, 0.0), (2.0, 0.0, 10.0)],
)
def test_blend_volume_plan_handles_source_endpoints(target, expected_low, expected_high):
    result = calculate_irrigation_blend_volumes(0.4, 2.0, target, 10)
    assert result["low_source_volume_m3"] == pytest.approx(expected_low)
    assert result["high_source_volume_m3"] == pytest.approx(expected_high)


@pytest.mark.parametrize(
    "args",
    [
        (2.0, 2.0, 1.0, 10),
        (2.1, 2.0, 1.5, 10),
        (0.4, 2.0, 0.3, 10),
        (0.4, 2.0, 2.1, 10),
        (0.4, 2.0, 1.0, 0),
        (0.4, 2.0, 1.0, float("inf")),
    ],
)
def test_blend_volume_plan_rejects_invalid_inputs(args):
    with pytest.raises(ValueError):
        calculate_irrigation_blend_volumes(*args)
