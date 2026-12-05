import pytest

from irrigation.calculations import calculate_drip_wetted_zone_application_depth


def test_wetted_zone_depth_adjusts_field_average_by_wetted_fraction():
    result = calculate_drip_wetted_zone_application_depth(
        net_irrigation_volume_l=1000,
        total_field_area_m2=100,
        wetted_fraction=0.25,
    )
    application = result["application"]
    assert application["estimated_wetted_area_m2"] == pytest.approx(25)
    assert application["field_average_net_depth_mm"] == pytest.approx(10)
    assert application["estimated_wetted_zone_net_depth_mm"] == pytest.approx(40)
    assert application["wetted_zone_depth_to_field_average_ratio"] == pytest.approx(4)


def test_full_wetted_fraction_gives_equal_field_and_wetted_depths():
    result = calculate_drip_wetted_zone_application_depth(1000, 100, 1)
    assert result["application"]["estimated_wetted_zone_net_depth_mm"] == pytest.approx(10)


@pytest.mark.parametrize(
    "volume, area, fraction",
    [
        (0, 100, 0.5),
        (100, 0, 0.5),
        (100, 100, 0),
        (100, 100, -0.1),
        (100, 100, 1.1),
        (100, 100, True),
        (float("inf"), 100, 0.5),
    ],
)
def test_invalid_wetted_zone_depth_inputs_are_rejected(volume, area, fraction):
    with pytest.raises(ValueError):
        calculate_drip_wetted_zone_application_depth(volume, area, fraction)


def test_non_finite_wetted_zone_depth_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_drip_wetted_zone_application_depth(1e308, 1e-308, 0.1)
