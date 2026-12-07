import pytest

from irrigation.calculations import analyze_catchment_runoff_events


def test_multiple_events_produce_rainfall_volume_weighted_coefficient():
    result = analyze_catchment_runoff_events([
        {
            "name": "small_event",
            "rainfall_mm": 10,
            "catchment_area_m2": 100,
            "measured_collected_volume_l": 500,
        },
        {
            "name": "large_event",
            "rainfall_mm": 30,
            "catchment_area_m2": 100,
            "measured_collected_volume_l": 2400,
        },
    ])
    summary = result["summary"]
    assert summary["event_count"] == 2
    assert summary["rainfall_volume_weighted_runoff_coefficient"] == pytest.approx(0.725)
    assert summary["arithmetic_mean_event_coefficient"] == pytest.approx(0.65)
    assert summary["median_event_coefficient"] == pytest.approx(0.65)
    assert result["events"][0]["runoff_coefficient"] == pytest.approx(0.5)
    assert result["events"][1]["runoff_coefficient"] == pytest.approx(0.8)


def test_collection_efficiency_is_corrected_per_event():
    result = analyze_catchment_runoff_events([
        {
            "rainfall_mm": 10,
            "catchment_area_m2": 10,
            "measured_collected_volume_l": 40,
            "collection_efficiency_percent": 80,
        },
        {
            "rainfall_mm": 20,
            "catchment_area_m2": 10,
            "measured_collected_volume_l": 100,
            "collection_efficiency_percent": 100,
        },
    ])
    assert result["events"][0]["runoff_coefficient"] == pytest.approx(0.5)
    assert result["events"][1]["runoff_coefficient"] == pytest.approx(0.5)
    assert result["summary"]["rainfall_volume_weighted_runoff_coefficient"] == pytest.approx(0.5)


@pytest.mark.parametrize(
    "events",
    [
        [],
        [{"rainfall_mm": 10, "catchment_area_m2": 10, "measured_collected_volume_l": 10}],
        [
            {"rainfall_mm": 10, "catchment_area_m2": 10, "measured_collected_volume_l": 10},
            {"rainfall_mm": 0, "catchment_area_m2": 10, "measured_collected_volume_l": 10},
        ],
        [
            {"rainfall_mm": 10, "catchment_area_m2": 10, "measured_collected_volume_l": 10},
            {"rainfall_mm": 10, "catchment_area_m2": 10, "measured_collected_volume_l": 110},
        ],
        [
            {"rainfall_mm": 10, "catchment_area_m2": 10, "measured_collected_volume_l": 10},
            {"rainfall_mm": 10, "catchment_area_m2": 10, "measured_collected_volume_l": 10, "collection_efficiency_percent": 0},
        ],
    ],
)
def test_invalid_event_history_is_rejected(events):
    with pytest.raises(ValueError):
        analyze_catchment_runoff_events(events)


def test_boolean_and_non_finite_event_inputs_are_rejected():
    with pytest.raises(ValueError):
        analyze_catchment_runoff_events([
            {"rainfall_mm": True, "catchment_area_m2": 10, "measured_collected_volume_l": 10},
            {"rainfall_mm": 10, "catchment_area_m2": 10, "measured_collected_volume_l": 10},
        ])
    with pytest.raises(ValueError):
        analyze_catchment_runoff_events([
            {"rainfall_mm": float("inf"), "catchment_area_m2": 10, "measured_collected_volume_l": 10},
            {"rainfall_mm": 10, "catchment_area_m2": 10, "measured_collected_volume_l": 10},
        ])
