import pytest

from irrigation import __main__ as irrigation_cli


def test_calculate_cli_exposes_measured_pump_efficiency():
    result = irrigation_cli._run_calculation({
        "function": "assess_measured_pump_efficiency",
        "parameters": {
            "measured_flow_m3_h": 10.0,
            "measured_total_dynamic_head_m": 20.0,
            "measured_electrical_input_power_kw": 1.5,
        },
    })
    assert result["performance"]["physical_consistency_status"] == "within_physical_range"
    assert result["performance"]["specific_energy_consumption_kwh_per_m3"] == pytest.approx(0.15)


def test_calculate_cli_exposes_filter_pressure_trend():
    result = irrigation_cli._run_calculation({
        "function": "analyze_filter_pressure_drop_trend",
        "parameters": {
            "measurements": [
                {"date": "2026-01-01", "differential_pressure_bar": 0.10, "flow_m3_h": 5.0},
                {"date": "2026-01-08", "differential_pressure_bar": 0.20, "flow_m3_h": 5.1},
                {"date": "2026-01-15", "differential_pressure_bar": 0.30, "flow_m3_h": 5.0},
            ],
            "cleaning_threshold_bar": 0.40,
            "maximum_flow_variation_percent": 5.0,
        },
    })
    assert result["trend"]["status"] == "increasing_pressure_drop"
    assert result["trend"]["projected_days_to_cleaning_threshold"] == pytest.approx(7.0)


def test_calculate_cli_exposes_filter_cleaning_effectiveness():
    result = irrigation_cli._run_calculation({
        "function": "assess_filter_cleaning_effectiveness",
        "parameters": {
            "pre_cleaning_pressure_drop_bar": 0.60,
            "post_cleaning_pressure_drop_bar": 0.15,
            "acceptable_post_cleaning_pressure_drop_bar": 0.20,
        },
    })
    assert result["assessment"]["cleaning_status"] == "cleaning_effective"
    assert result["assessment"]["pressure_drop_reduction_percent"] == pytest.approx(75.0)


def test_calculate_cli_rejects_unknown_function_name():
    with pytest.raises(ValueError, match="Unsupported calculation function"):
        irrigation_cli._run_calculation({"function": "unknown", "parameters": {}})


def test_calculate_cli_main_executes_field_pump_assessment(monkeypatch, capsys):
    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {
            "function": "assess_measured_pump_efficiency",
            "parameters": {
                "measured_flow_m3_h": 10.0,
                "measured_total_dynamic_head_m": 20.0,
                "measured_electrical_input_power_kw": 1.5,
            },
        },
    )
    assert irrigation_cli.main(["calculate", "field_measurement.json"]) == 0
    output = capsys.readouterr().out
    assert '"wire_to_water_efficiency_percent"' in output
    assert '"specific_energy_consumption_kwh_per_m3": 0.15' in output


def test_calculate_cli_exposes_fertigation_design():
    result = irrigation_cli._run_calculation({
        "function": "calculate_fertigation_injection_rate",
        "parameters": {
            "target_nutrient_mg_l": 100,
            "irrigation_flow_m3_h": 2,
            "fertilizer_nutrient_fraction": 0.46,
            "stock_solution_concentration_kg_l": 0.2,
            "irrigation_duration_hours": 3,
        },
    })
    assert result["rates"]["nutrient_mass_kg_h"] == pytest.approx(0.2)


def test_calculate_cli_exposes_fertigation_injector_calibration():
    result = irrigation_cli._run_calculation({
        "function": "assess_fertigation_injector_flow",
        "parameters": {
            "measured_stock_volume_l": 2,
            "measurement_duration_minutes": 30,
            "nominal_injector_flow_lph": 4,
        },
    })
    assert result["assessment"]["status"] == "within_tolerance"


def test_calculate_cli_exposes_actual_fertigation_concentration():
    result = irrigation_cli._run_calculation({
        "function": "calculate_actual_fertigation_concentration",
        "parameters": {
            "stock_nutrient_concentration_mg_l": 80000,
            "measured_injector_flow_lph": 3,
            "irrigation_flow_m3_h": 3,
            "source_nutrient_concentration_mg_l": 20,
        },
    })
    assert result["delivered_concentration"]["final_nutrient_concentration_mg_l"] == pytest.approx(100)


def test_calculate_cli_exposes_metered_irrigation_event_assessment():
    result = irrigation_cli._run_calculation({
        "function": "assess_metered_irrigation_event",
        "parameters": {
            "target_volume_m3": 2,
            "meter_start_m3": 10,
            "meter_end_m3": 12,
            "duration_minutes": 30,
        },
    })
    assert result["operation"]["status"] == "within_tolerance"


def test_calculate_cli_exposes_metered_irrigation_depth_assessment():
    result = irrigation_cli._run_calculation({
        "function": "assess_metered_irrigation_depth",
        "parameters": {
            "measured_volume_m3": 10,
            "irrigated_area_m2": 1000,
            "target_net_depth_mm": 8,
            "application_efficiency_percent": 80,
        },
    })
    assert result["application"]["estimated_net_depth_mm"] == pytest.approx(8)


def test_calculate_cli_exposes_field_irrigation_storage_assessment():
    result = irrigation_cli._run_calculation({
        "function": "assess_field_irrigation_application",
        "parameters": {
            "applied_volume_m3": 20,
            "irrigated_area_m2": 100,
            "soil_layers": [{
                "depth_m": 0.3,
                "moisture_before_m3_m3": 0.2,
                "moisture_after_m3_m3": 0.3,
            }],
        },
    })
    assert result["root_zone_stored_water_depth_mm"] == pytest.approx(30)


def test_calculate_cli_exposes_water_meter_accuracy_assessment():
    result = irrigation_cli._run_calculation({
        "function": "assess_water_meter_accuracy",
        "parameters": {
            "meter_start_reading_m3": 100,
            "meter_end_reading_m3": 101.02,
            "reference_volume_m3": 1,
        },
    })
    assert result["assessment"]["error_percent"] == pytest.approx(2)
