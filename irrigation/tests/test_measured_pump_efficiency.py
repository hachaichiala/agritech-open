import pytest

from irrigation.calculations import assess_measured_pump_efficiency


def test_measured_pump_efficiency_and_specific_energy():
    result = assess_measured_pump_efficiency(
        measured_flow_m3_h=10,
        measured_total_dynamic_head_m=20,
        measured_electrical_input_power_kw=1.5,
    )
    expected_hydraulic_power = 9.80665 * (10 / 3600) * 20
    assert result["performance"]["hydraulic_output_power_kw"] == pytest.approx(expected_hydraulic_power)
    assert result["performance"]["wire_to_water_efficiency_percent"] == pytest.approx(
        expected_hydraulic_power / 1.5 * 100
    )
    assert result["performance"]["specific_energy_consumption_kwh_per_m3"] == pytest.approx(0.15)
    assert result["performance"]["physical_consistency_status"] == "within_physical_range"


def test_efficiency_above_100_percent_flags_inconsistent_measurements():
    result = assess_measured_pump_efficiency(10, 100, 1)
    assert result["performance"]["wire_to_water_efficiency_percent"] > 100
    assert result["performance"]["physical_consistency_status"] == "physically_inconsistent"


@pytest.mark.parametrize(
    "flow, head, power",
    [
        (0, 20, 1),
        (10, 0, 1),
        (10, 20, 0),
        (-1, 20, 1),
        (10, float("inf"), 1),
        (True, 20, 1),
    ],
)
def test_invalid_measured_pump_inputs_are_rejected(flow, head, power):
    with pytest.raises(ValueError):
        assess_measured_pump_efficiency(flow, head, power)


def test_non_finite_pump_efficiency_result_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        assess_measured_pump_efficiency(1e308, 1e308, 1e-308)
