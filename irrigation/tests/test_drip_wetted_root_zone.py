import pytest

from irrigation.calculations import assess_drip_wetted_root_zone


def _readings():
    return [
        {
            "position": "near_emitter",
            "measured_vwc": 0.24,
            "represented_volume_m3": 6.0,
        },
        {
            "position": "outer_wetted_zone",
            "measured_vwc": 0.18,
            "represented_volume_m3": 6.0,
        },
    ]


def test_drip_wetted_root_zone_reports_area_and_independent_volume_diagnostic():
    result = assess_drip_wetted_root_zone(
        total_represented_field_area_m2=100.0,
        wetted_fraction=0.30,
        effective_wetted_root_zone_volume_m3=12.0,
        sensor_readings=_readings(),
        field_capacity_vwc=0.28,
        wilting_point_vwc=0.12,
    )

    assert result["geometry"]["estimated_wetted_ground_area_m2"] == pytest.approx(30.0)
    assert result["geometry"]["implied_mean_wetted_root_zone_depth_m"] == pytest.approx(0.4)
    assert result["spatial_sensor_assessment"]["measured_root_zone_average_vwc"] == pytest.approx(0.21)
    assert result["assessment"]["status"] == "diagnostic_only"
    assert result["assessment"]["irrigation_decision"] == "not_assessed"
    assert result["assessment"]["field_area_et_scaling_applied"] is False
    assert result["assessment"]["wetted_fraction_applied_to_etc_or_taw"] is False


def test_drip_wetted_root_zone_rejects_sensor_volume_not_matching_effective_volume():
    readings = _readings()
    readings[1]["represented_volume_m3"] = 5.0

    with pytest.raises(ValueError, match="represented volumes must sum"):
        assess_drip_wetted_root_zone(
            total_represented_field_area_m2=100.0,
            wetted_fraction=0.30,
            effective_wetted_root_zone_volume_m3=12.0,
            sensor_readings=readings,
            field_capacity_vwc=0.28,
            wilting_point_vwc=0.12,
        )


@pytest.mark.parametrize("fraction", [0, -0.1, 1.01, float("nan"), True, "0.3"])
def test_drip_wetted_root_zone_rejects_invalid_wetted_fraction(fraction):
    with pytest.raises(ValueError, match="Wetted fraction"):
        assess_drip_wetted_root_zone(
            total_represented_field_area_m2=100.0,
            wetted_fraction=fraction,
            effective_wetted_root_zone_volume_m3=12.0,
            sensor_readings=_readings(),
            field_capacity_vwc=0.28,
            wilting_point_vwc=0.12,
        )


def test_drip_wetted_root_zone_rejects_invalid_root_zone_volume():
    with pytest.raises(ValueError, match="Effective wetted root-zone volume"):
        assess_drip_wetted_root_zone(
            total_represented_field_area_m2=100.0,
            wetted_fraction=0.30,
            effective_wetted_root_zone_volume_m3=0.0,
            sensor_readings=_readings(),
            field_capacity_vwc=0.28,
            wilting_point_vwc=0.12,
        )
