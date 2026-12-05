import pytest

from irrigation.calculations import calculate_irrigation_runtime_from_target_depth


def test_runtime_from_target_depth_accounts_for_efficiency_and_flow():
    result = calculate_irrigation_runtime_from_target_depth(
        target_net_depth_mm=10,
        irrigated_area_m2=100,
        application_efficiency_percent=80,
        sector_flow_lph=500,
    )
    irrigation = result["irrigation"]
    assert irrigation["net_refill_volume_l"] == pytest.approx(1000)
    assert irrigation["gross_application_volume_l"] == pytest.approx(1250)
    assert irrigation["estimated_runtime_hours"] == pytest.approx(2.5)
    assert irrigation["estimated_runtime_minutes"] == pytest.approx(150)


def test_full_efficiency_gives_equal_net_and_gross_volumes():
    result = calculate_irrigation_runtime_from_target_depth(5, 100, 100, 250)
    assert result["irrigation"]["net_refill_volume_l"] == pytest.approx(500)
    assert result["irrigation"]["gross_application_volume_l"] == pytest.approx(500)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"target_net_depth_mm": 0},
        {"irrigated_area_m2": 0},
        {"application_efficiency_percent": 0},
        {"application_efficiency_percent": 101},
        {"sector_flow_lph": 0},
        {"target_net_depth_mm": True},
        {"sector_flow_lph": float("inf")},
    ],
)
def test_invalid_runtime_from_depth_inputs_are_rejected(kwargs):
    values = {
        "target_net_depth_mm": 10,
        "irrigated_area_m2": 100,
        "application_efficiency_percent": 80,
        "sector_flow_lph": 500,
    }
    values.update(kwargs)
    with pytest.raises(ValueError):
        calculate_irrigation_runtime_from_target_depth(**values)


def test_non_finite_runtime_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_irrigation_runtime_from_target_depth(
            1e308, 1e308, 0.1, 1e-308
        )
