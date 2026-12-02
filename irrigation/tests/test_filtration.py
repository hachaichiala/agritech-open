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


def test_assesses_filter_cleaning_from_measured_differential_pressure():
    from irrigation.calculations import assess_filter_pressure_drop

    result = assess_filter_pressure_drop(
        inlet_pressure_bar=2.8,
        outlet_pressure_bar=2.3,
        cleaning_threshold_bar=0.4,
        maximum_differential_pressure_bar=0.7,
    )

    assert result["differential_pressure_bar"] == pytest.approx(0.5)
    assert result["status"] == "cleaning_required"

    maximum = assess_filter_pressure_drop(
        inlet_pressure_bar=2.8,
        outlet_pressure_bar=2.0,
        cleaning_threshold_bar=0.4,
        maximum_differential_pressure_bar=0.7,
    )
    assert maximum["status"] == "maximum_limit_reached"

    with pytest.raises(ValueError):
        assess_filter_pressure_drop(
            inlet_pressure_bar=2.0,
            outlet_pressure_bar=2.1,
            cleaning_threshold_bar=0.4,
        )
