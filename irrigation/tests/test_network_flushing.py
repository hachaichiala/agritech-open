import math

import pytest

from irrigation.calculations import calculate_network_flushing_plan


def test_plans_flushing_for_different_network_segments():
    segments = [
        {"name": "main", "internal_diameter_m": 0.05, "length_m": 100, "flushing_velocity_m_s": 0.8},
        {"name": "manifold", "internal_diameter_m": 0.032, "length_m": 40, "flushing_velocity_m_s": 0.5, "pipe_volume_exchanges": 3},
    ]
    result = calculate_network_flushing_plan(segments, available_flow_lph=6000)
    main_area = math.pi * 0.05 ** 2 / 4
    manifold_area = math.pi * 0.032 ** 2 / 4
    expected_volume = (main_area * 100 * 2 + manifold_area * 40 * 3) * 1000
    assert result["network_totals"]["total_flushing_water_volume_l"] == pytest.approx(expected_volume)
    assert result["network_totals"]["sequential_runtime_minutes"] == pytest.approx(2 * 100 / 0.8 / 60 + 3 * 40 / 0.5 / 60)
    assert result["network_totals"]["simultaneous_required_flow_lph"] == pytest.approx((0.8 * main_area + 0.5 * manifold_area) * 3600000)
    assert result["source_capacity"]["all_segments_individually_feasible"] is True


def test_insufficient_source_flow_is_reported_per_segment_and_for_parallel_operation():
    result = calculate_network_flushing_plan([
        {"name": "large", "internal_diameter_m": 0.05, "length_m": 100, "flushing_velocity_m_s": 1},
        {"name": "small", "internal_diameter_m": 0.02, "length_m": 30, "flushing_velocity_m_s": 0.5},
    ], available_flow_lph=1000)
    assert result["source_capacity"]["all_segments_individually_feasible"] is False
    assert result["source_capacity"]["all_segments_simultaneously_feasible"] is False
    assert result["source_capacity"]["segments_exceeding_available_flow"] == ["large"]


@pytest.mark.parametrize("segments", [[], None, "pipe", [1], [{}]])
def test_invalid_segment_collections_are_rejected(segments):
    with pytest.raises(ValueError):
        calculate_network_flushing_plan(segments)


def test_duplicate_segment_names_are_rejected():
    segment = {"name": "pipe", "internal_diameter_m": 0.02, "length_m": 20, "flushing_velocity_m_s": 0.5}
    with pytest.raises(ValueError, match="unique"):
        calculate_network_flushing_plan([segment, segment])


def test_non_finite_aggregate_is_rejected():
    with pytest.raises(ValueError, match="non-finite"):
        calculate_network_flushing_plan([
            {"internal_diameter_m": 1e150, "length_m": 1e150, "flushing_velocity_m_s": 1}
        ])
