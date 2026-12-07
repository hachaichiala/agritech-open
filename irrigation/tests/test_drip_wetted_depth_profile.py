import pytest

from irrigation.calculations import assess_depth_resolved_wetted_root_zone


def _readings():
    return [
        {"position": "near_emitter", "depth_top_m": 0.0, "depth_bottom_m": 0.2,
         "measured_vwc": 0.30, "represented_volume_m3": 2.0},
        {"position": "outer_bulb", "depth_top_m": 0.0, "depth_bottom_m": 0.2,
         "measured_vwc": 0.22, "represented_volume_m3": 2.0},
        {"position": "near_emitter", "depth_top_m": 0.2, "depth_bottom_m": 0.5,
         "measured_vwc": 0.24, "represented_volume_m3": 3.0},
        {"position": "outer_bulb", "depth_top_m": 0.2, "depth_bottom_m": 0.5,
         "measured_vwc": 0.14, "represented_volume_m3": 3.0},
    ]


def test_depth_resolved_diagnostic_reports_layer_and_position_conditions():
    result = assess_depth_resolved_wetted_root_zone(
        _readings(), 10.0, field_capacity_vwc=0.28, wilting_point_vwc=0.12
    )
    shallow, deep = result["depth_bands"]
    assert shallow["volume_weighted_mean_vwc"] == pytest.approx(0.26)
    assert shallow["mean_condition"] == "within_available_water"
    assert shallow["position_readings"][0]["condition"] == "above_field_capacity"
    assert deep["mixed_local_conditions"] is False
    assert result["assessment"]["irrigation_decision"] == "not_assessed"
    assert result["assessment"]["wetting_front_depth_estimated"] is False


def test_depth_resolved_diagnostic_flags_depth_contrast():
    readings = _readings()
    readings[2]["measured_vwc"] = 0.10
    readings[-1]["measured_vwc"] = 0.10
    result = assess_depth_resolved_wetted_root_zone(
        readings, 10.0, field_capacity_vwc=0.28, wilting_point_vwc=0.12
    )
    assert result["depth_bands"][1]["mean_condition"] == "at_or_below_wilting_point"
    assert result["assessment"]["spatial_or_depth_review_required"] is True


@pytest.mark.parametrize(
    "mutate, message",
    [
        (lambda x: x[0].update(depth_top_m=0.3), "bottom depth must exceed"),
        (lambda x: x[2].update(depth_top_m=0.1), "overlap"),
        (lambda x: x.pop(), "same explicit depth bands"),
        (lambda x: x[0].update(measured_vwc=1.1), "must not exceed 1"),
        (lambda x: x[0].update(represented_volume_m3=1.0), "must sum"),
    ],
)
def test_depth_resolved_diagnostic_rejects_invalid_geometry_or_measurements(mutate, message):
    readings = _readings()
    mutate(readings)
    with pytest.raises(ValueError, match=message):
        assess_depth_resolved_wetted_root_zone(
            readings, 10.0, field_capacity_vwc=0.28, wilting_point_vwc=0.12
        )


def test_depth_resolved_diagnostic_rejects_empty_readings():
    with pytest.raises(ValueError, match="non-empty"):
        assess_depth_resolved_wetted_root_zone([], 1.0, 0.28, 0.12)
