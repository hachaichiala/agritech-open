import pytest

from irrigation.calculations import assess_metered_irrigation_depth


def test_metered_volume_converts_to_gross_and_net_depth():
    result = assess_metered_irrigation_depth(
        measured_volume_m3=10,
        irrigated_area_m2=1000,
        target_net_depth_mm=8,
        application_efficiency_percent=80,
    )
    application = result["application"]
    assert application["gross_applied_depth_mm"] == pytest.approx(10)
    assert application["estimated_net_depth_mm"] == pytest.approx(8)
    assert application["net_depth_deviation_percent"] == pytest.approx(0)
    assert application["status"] == "within_tolerance"


def test_under_and_over_application_are_classified():
    under = assess_metered_irrigation_depth(5, 1000, 8, 80, 5)
    over = assess_metered_irrigation_depth(15, 1000, 8, 80, 5)
    assert under["application"]["status"] == "under_applied"
    assert over["application"]["status"] == "over_applied"


def test_exact_tolerance_boundary_is_accepted():
    result = assess_metered_irrigation_depth(9, 1000, 8, 100, 12.5)
    assert result["application"]["status"] == "within_tolerance"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"measured_volume_m3": 0},
        {"irrigated_area_m2": 0},
        {"target_net_depth_mm": 0},
        {"application_efficiency_percent": 0},
        {"application_efficiency_percent": 101},
        {"acceptable_deviation_percent": -1},
        {"measured_volume_m3": True},
    ],
)
def test_invalid_metered_depth_inputs_are_rejected(kwargs):
    values = {
        "measured_volume_m3": 10,
        "irrigated_area_m2": 1000,
        "target_net_depth_mm": 8,
        "application_efficiency_percent": 80,
    }
    values.update(kwargs)
    with pytest.raises(ValueError):
        assess_metered_irrigation_depth(**values)


def test_non_finite_depth_result_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        assess_metered_irrigation_depth(1e308, 1e-308, 1)
