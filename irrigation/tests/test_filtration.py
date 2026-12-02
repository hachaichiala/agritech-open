import pytest

from irrigation.calculations import calculate_filter_capacity_requirement


def test_sizes_parallel_filter_bank_with_design_safety_margin():
    result = calculate_filter_capacity_requirement(
        design_flow_lph=2500.0,
        rated_filter_flow_lph=1000.0,
        safety_factor=1.2,
    )

    assert result["required_design_capacity_lph"] == pytest.approx(3000.0)
    assert result["recommended_number_of_filters"] == 3
    assert result["flow_per_filter_lph"] == pytest.approx(2500.0 / 3.0)
    assert result["total_rated_capacity_lph"] == pytest.approx(3000.0)
    assert result["spare_rated_capacity_lph"] == pytest.approx(500.0)
    assert result["actual_capacity_utilization_percent"] == pytest.approx(
        2500.0 / 3000.0 * 100.0
    )
    assert result["design_capacity_utilization_percent"] == pytest.approx(100.0)

    with pytest.raises(ValueError):
        calculate_filter_capacity_requirement(
            design_flow_lph=2500.0,
            rated_filter_flow_lph=1000.0,
            safety_factor=0.9,
        )
