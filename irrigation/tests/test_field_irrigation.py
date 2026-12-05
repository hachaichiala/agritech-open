import pytest

from irrigation.calculations.field_irrigation import (
    assess_field_irrigation_application,
)


def test_calculates_applied_depth_storage_and_efficiency():
    result = assess_field_irrigation_application(
        applied_volume_m3=20,
        irrigated_area_m2=100,
        soil_layers=[
            {
                "depth_m": 0.3,
                "moisture_before_m3_m3": 0.20,
                "moisture_after_m3_m3": 0.30,
            },
            {
                "depth_m": 0.4,
                "moisture_before_m3_m3": 0.18,
                "moisture_after_m3_m3": 0.23,
            },
        ],
    )
    assert result["applied_water_depth_mm"] == pytest.approx(200)
    assert result["root_zone_stored_water_depth_mm"] == pytest.approx(50)
    assert result["root_zone_stored_water_volume_m3"] == pytest.approx(5)
    assert result["apparent_application_efficiency_percentage"] == pytest.approx(25)
    assert result["unaccounted_water_depth_mm"] == pytest.approx(150)
    assert result["unaccounted_water_volume_m3"] == pytest.approx(15)
    assert result["storage_exceeds_applied_water"] is False


def test_reports_storage_greater_than_applied_without_clipping_efficiency():
    result = assess_field_irrigation_application(
        1,
        10,
        [{"depth_m": 2.0, "moisture_before_m3_m3": 0.1,
          "moisture_after_m3_m3": 0.2}],
    )
    assert result["apparent_application_efficiency_percentage"] == pytest.approx(200)
    assert result["storage_exceeds_applied_water"] is True
    assert "Review sampling" in result["interpretation"]


def test_handles_multiple_layers_and_zero_moisture_gain():
    result = assess_field_irrigation_application(
        2,
        100,
        [{"depth_m": 0.5, "moisture_before_m3_m3": 0.2,
          "moisture_after_m3_m3": 0.2}],
    )
    assert result["root_zone_stored_water_depth_mm"] == 0
    assert result["apparent_application_efficiency_percentage"] == 0
    assert result["unaccounted_water_volume_m3"] == pytest.approx(2)


@pytest.mark.parametrize(
    "volume,area,layers",
    [
        (0, 10, [{"depth_m": 0.2, "moisture_before_m3_m3": 0.1,
                  "moisture_after_m3_m3": 0.2}]),
        (-1, 10, [{"depth_m": 0.2, "moisture_before_m3_m3": 0.1,
                   "moisture_after_m3_m3": 0.2}]),
        (1, 0, [{"depth_m": 0.2, "moisture_before_m3_m3": 0.1,
                 "moisture_after_m3_m3": 0.2}]),
        (1, -1, [{"depth_m": 0.2, "moisture_before_m3_m3": 0.1,
                  "moisture_after_m3_m3": 0.2}]),
        (1, 10, []),
        (1, 10, "not layers"),
        (1, 10, [{"depth_m": 0, "moisture_before_m3_m3": 0.1,
                  "moisture_after_m3_m3": 0.2}]),
        (1, 10, [{"depth_m": 0.2, "moisture_before_m3_m3": 0.3,
                  "moisture_after_m3_m3": 0.2}]),
        (1, 10, [{"depth_m": 0.2, "moisture_before_m3_m3": 1.1,
                  "moisture_after_m3_m3": 1.2}]),
        (1, 10, [{"depth_m": 0.2, "moisture_before_m3_m3": True,
                  "moisture_after_m3_m3": 0.2}]),
        (float("nan"), 10, [{"depth_m": 0.2, "moisture_before_m3_m3": 0.1,
                             "moisture_after_m3_m3": 0.2}]),
    ],
)
def test_rejects_invalid_inputs(volume, area, layers):
    with pytest.raises(ValueError):
        assess_field_irrigation_application(volume, area, layers)


def test_rejects_overflow_in_applied_depth():
    with pytest.raises(ValueError, match="depth is not finite"):
        assess_field_irrigation_application(
            1e308,
            1e-308,
            [{"depth_m": 0.2, "moisture_before_m3_m3": 0.1,
              "moisture_after_m3_m3": 0.2}],
        )


def test_rejects_overflow_in_layer_storage():
    with pytest.raises(ValueError, match="not finite"):
        assess_field_irrigation_application(
            1,
            1,
            [{"depth_m": 1e308, "moisture_before_m3_m3": 0,
              "moisture_after_m3_m3": 1}],
        )
