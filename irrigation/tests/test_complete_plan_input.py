import pytest

from irrigation.calculations.complete_plan_input import CompletePlanInput


def _payload():
    return {
        "sectors": [
            {"name": "trees", "sector_parameters": {"emitter_flow_lph": 2}}
        ],
        "upstream_system_parameters": {"flow_rates_m3_s": [0.0001, 0.0002]},
        "pump_data": {"pump_curve": [[0.0001, 20], [0.0002, 15]]},
        "pressure_range": {"minimum_bar": 1, "maximum_bar": 4},
        "soil_water_by_sector": {"trees": {"root_depth_m": 0.5}},
        "available_runtime_hours_per_day": 6,
        "planning_horizon_days": 7,
    }


def test_complete_plan_input_accepts_valid_integrated_envelope():
    payload = _payload()
    model = CompletePlanInput.from_mapping(payload)
    assert model.to_dict() == payload
    assert model.to_dict() is not payload


@pytest.mark.parametrize("payload", [None, [], "invalid"])
def test_complete_plan_input_requires_object(payload):
    with pytest.raises(ValueError, match="must contain an object"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_input_rejects_duplicate_sector_names():
    payload = _payload()
    payload["sectors"].append(dict(payload["sectors"][0]))
    with pytest.raises(ValueError, match="sector names must be unique"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_input_requires_matching_soil_water_sectors():
    payload = _payload()
    payload["soil_water_by_sector"] = {"other": {}}
    with pytest.raises(ValueError, match="sector mapping mismatch"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_input_rejects_unknown_crop_sector():
    payload = _payload()
    payload["salinity_parameters"] = {
        "crops_by_sector": {"other": []}
    }
    with pytest.raises(ValueError, match="contains unknown sectors"):
        CompletePlanInput.from_mapping(payload)


@pytest.mark.parametrize("runtime", [0, -1, float("nan"), True, "6"])
def test_complete_plan_input_requires_positive_finite_runtime(runtime):
    payload = _payload()
    payload["available_runtime_hours_per_day"] = runtime
    with pytest.raises(ValueError, match="available_runtime_hours_per_day"):
        CompletePlanInput.from_mapping(payload)


@pytest.mark.parametrize("horizon", [0, -1, 1.5, True])
def test_complete_plan_input_requires_positive_integer_horizon(horizon):
    payload = _payload()
    payload["planning_horizon_days"] = horizon
    with pytest.raises(ValueError, match="planning_horizon_days"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_input_rejects_negative_flow_tolerance():
    payload = _payload()
    payload["flow_match_tolerance_percent"] = -0.1
    with pytest.raises(ValueError, match="flow_match_tolerance_percent"):
        CompletePlanInput.from_mapping(payload)

@pytest.mark.parametrize("tolerance", [100, 100.1, float("inf")])
def test_complete_plan_input_rejects_flow_tolerance_outside_supported_range(tolerance):
    payload = _payload()
    payload["flow_match_tolerance_percent"] = tolerance
    with pytest.raises(ValueError, match="flow_match_tolerance_percent"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_input_rejects_unknown_top_level_fields():
    payload = _payload()
    payload["unexpected"] = True
    with pytest.raises(ValueError, match="Unknown complete-plan fields"):
        CompletePlanInput.from_mapping(payload)

def test_complete_plan_input_rejects_non_object_network_pump_parameters():
    payload = _payload()
    payload["network_pump_parameters"] = []
    with pytest.raises(ValueError, match="network_pump_parameters.*JSON object"):
        CompletePlanInput.from_mapping(payload)


@pytest.mark.parametrize("sector_name", [[], {}, 12, "   "])
def test_complete_plan_input_rejects_invalid_network_pump_sector_name(sector_name):
    payload = _payload()
    payload["network_pump_parameters"] = {
        "sector_name": sector_name,
        "network_parameters": {},
    }
    with pytest.raises(ValueError, match="network_pump_parameters.sector_name"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_input_rejects_unknown_emitter_measurement_sector():
    payload = _payload()
    payload["emitter_flow_measurements_by_sector"] = {"other": []}
    with pytest.raises(ValueError, match="emitter_flow_measurements_by_sector"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_input_rejects_emitter_measurement_with_missing_fields():
    payload = _payload()
    payload["emitter_flow_measurements_by_sector"] = {
        "trees": [{"collected_volume_ml": 100, "position": "head"}]
    }
    with pytest.raises(ValueError, match="missing required fields: collection_duration_minutes"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_input_requires_head_middle_and_tail_measurement_positions():
    payload = _payload()
    payload["emitter_flow_measurements_by_sector"] = {
        "trees": [
            {"collected_volume_ml": 100, "collection_duration_minutes": 3, "position": "head"},
            {"collected_volume_ml": 100, "collection_duration_minutes": 3, "position": "head"},
            {"collected_volume_ml": 100, "collection_duration_minutes": 3, "position": "tail"},
            {"collected_volume_ml": 100, "collection_duration_minutes": 3, "position": "tail"},
        ]
    }
    with pytest.raises(ValueError, match="cover head, middle, and tail"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_input_rejects_unknown_sensor_decision_sector():
    payload = _payload()
    payload["sensor_based_sector_decisions"] = {"other": "hold"}
    with pytest.raises(ValueError, match="sensor_based_sector_decisions"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_input_requires_object_for_each_soil_sector():
    payload = _payload()
    payload["soil_water_by_sector"]["trees"] = []
    with pytest.raises(ValueError, match="soil_water_by_sector values"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_input_rejects_invalid_emitter_measurement_position():
    payload = _payload()
    payload["emitter_flow_measurements_by_sector"] = {
        "trees": [
            {"collected_volume_ml": 100, "collection_duration_minutes": 3, "position": "start"},
            {"collected_volume_ml": 100, "collection_duration_minutes": 3, "position": "middle"},
            {"collected_volume_ml": 100, "collection_duration_minutes": 3, "position": "tail"},
            {"collected_volume_ml": 100, "collection_duration_minutes": 3, "position": "tail"},
        ]
    }
    with pytest.raises(ValueError, match="position must be head, middle, or tail"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_input_rejects_both_sensor_decision_input_modes():
    payload = _payload()
    payload["sensor_based_sector_decisions"] = {"trees": "hold"}
    payload["soil_moisture_assessments_by_sector"] = {"trees": {"readings": []}}
    with pytest.raises(ValueError, match="Provide only one of sensor_based_sector_decisions"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_input_accepts_root_zone_sensor_plan_by_sector():
    payload = _payload()
    payload["soil_moisture_sensor_plans_by_sector"] = {
        "trees": {
            "sensor_readings": [
                {"measured_vwc": 0.2, "layer_thickness_m": 0.2},
                {"measured_vwc": 0.22, "layer_thickness_m": 0.2},
            ],
            "field_capacity_vwc": 0.3,
            "wilting_point_vwc": 0.15,
            "root_depth_m": 0.4,
            "depletion_fraction": 0.5,
            "irrigated_area_m2": 100,
            "application_efficiency_percent": 85,
            "sector_flow_lph": 400,
        }
    }
    validated = CompletePlanInput.from_mapping(payload)
    assert validated.to_dict()["soil_moisture_sensor_plans_by_sector"] == payload["soil_moisture_sensor_plans_by_sector"]


def test_complete_plan_input_rejects_unknown_root_zone_sensor_sector():
    payload = _payload()
    payload["soil_moisture_sensor_plans_by_sector"] = {"other": {}}
    with pytest.raises(ValueError, match="soil_moisture_sensor_plans_by_sector"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_input_rejects_empty_root_zone_sensor_plan_mapping():
    payload = _payload()
    payload["soil_moisture_sensor_plans_by_sector"] = {}
    with pytest.raises(ValueError, match="at least one sector"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_input_rejects_conflicting_sensor_plan_and_decision_modes():
    payload = _payload()
    payload["sensor_based_sector_decisions"] = {"trees": "hold"}
    payload["soil_moisture_sensor_plans_by_sector"] = {"trees": {
        "sensor_readings": [], "field_capacity_vwc": 0.3, "wilting_point_vwc": 0.15,
        "root_depth_m": 0.4, "depletion_fraction": 0.5, "irrigated_area_m2": 100,
        "application_efficiency_percent": 85, "sector_flow_lph": 400,
    }}
    with pytest.raises(ValueError, match="Provide only one of sensor_based_sector_decisions"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_input_accepts_paired_spatial_sensor_readings():
    payload = _payload()
    payload["soil_moisture_sensor_plans_by_sector"] = {
        "trees": {
            "sensor_readings": [{"measured_vwc": 0.2, "layer_thickness_m": 0.4}],
            "field_capacity_vwc": 0.3,
            "wilting_point_vwc": 0.15,
            "root_depth_m": 0.4,
            "depletion_fraction": 0.5,
            "irrigated_area_m2": 100,
            "application_efficiency_percent": 85,
            "sector_flow_lph": 400,
            "spatial_sensor_readings": [
                {"position": "near_emitter", "measured_vwc": 0.25, "represented_volume_m3": 0.05},
                {"position": "between_trees", "measured_vwc": 0.20, "represented_volume_m3": 0.05},
            ],
            "effective_root_zone_volume_m3": 0.1,
        }
    }
    validated = CompletePlanInput.from_mapping(payload)
    assert "spatial_sensor_readings" in validated.to_dict()["soil_moisture_sensor_plans_by_sector"]["trees"]


def test_complete_plan_input_rejects_unpaired_spatial_sensor_volume():
    payload = _payload()
    payload["soil_moisture_sensor_plans_by_sector"] = {
        "trees": {
            "sensor_readings": [{"measured_vwc": 0.2, "layer_thickness_m": 0.4}],
            "field_capacity_vwc": 0.3,
            "wilting_point_vwc": 0.15,
            "root_depth_m": 0.4,
            "depletion_fraction": 0.5,
            "irrigated_area_m2": 100,
            "application_efficiency_percent": 85,
            "sector_flow_lph": 400,
            "spatial_sensor_readings": [],
        }
    }
    with pytest.raises(ValueError, match="spatial_sensor_readings and effective_root_zone_volume_m3 together"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_input_accepts_raw_sensor_readings_with_calibration_pairs():
    payload = _payload()
    payload["soil_moisture_sensor_plans_by_sector"] = {
        "trees": {
            "sensor_readings": [
                {"raw_sensor_reading": 200, "layer_thickness_m": 0.4},
            ],
            "field_capacity_vwc": 0.3,
            "wilting_point_vwc": 0.15,
            "root_depth_m": 0.4,
            "depletion_fraction": 0.5,
            "irrigated_area_m2": 100,
            "application_efficiency_percent": 85,
            "sector_flow_lph": 400,
            "sensor_calibration": {
                "paired_measurements": [
                    {"sensor_reading": 100, "reference_vwc": 0.1},
                    {"sensor_reading": 200, "reference_vwc": 0.2},
                    {"sensor_reading": 300, "reference_vwc": 0.3},
                ]
            },
        }
    }
    validated = CompletePlanInput.from_mapping(payload)
    assert "sensor_calibration" in validated.to_dict()["soil_moisture_sensor_plans_by_sector"]["trees"]


def test_complete_plan_input_rejects_mixed_raw_and_calibrated_sensor_values():
    payload = _payload()
    payload["soil_moisture_sensor_plans_by_sector"] = {
        "trees": {
            "sensor_readings": [
                {"raw_sensor_reading": 200, "measured_vwc": 0.2, "layer_thickness_m": 0.4},
            ],
            "field_capacity_vwc": 0.3,
            "wilting_point_vwc": 0.15,
            "root_depth_m": 0.4,
            "depletion_fraction": 0.5,
            "irrigated_area_m2": 100,
            "application_efficiency_percent": 85,
            "sector_flow_lph": 400,
            "sensor_calibration": {"paired_measurements": []},
        }
    }
    with pytest.raises(ValueError, match="must use raw_sensor_reading"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_input_accepts_distinct_calibration_per_sensor_id():
    payload = _payload()
    payload["soil_moisture_sensor_plans_by_sector"] = {
        "trees": {
            "sensor_readings": [
                {"sensor_id": "near", "raw_sensor_reading": 200, "layer_thickness_m": 0.2},
                {"sensor_id": "between", "raw_sensor_reading": 300, "layer_thickness_m": 0.2},
            ],
            "field_capacity_vwc": 0.3,
            "wilting_point_vwc": 0.15,
            "root_depth_m": 0.4,
            "depletion_fraction": 0.5,
            "irrigated_area_m2": 100,
            "application_efficiency_percent": 85,
            "sector_flow_lph": 400,
            "sensor_calibrations_by_id": {
                "near": {"paired_measurements": [
                    {"sensor_reading": 100, "reference_vwc": 0.1},
                    {"sensor_reading": 200, "reference_vwc": 0.2},
                    {"sensor_reading": 300, "reference_vwc": 0.3},
                ]},
                "between": {"paired_measurements": [
                    {"sensor_reading": 100, "reference_vwc": 0.05},
                    {"sensor_reading": 200, "reference_vwc": 0.15},
                    {"sensor_reading": 300, "reference_vwc": 0.25},
                ]},
            },
        }
    }
    validated = CompletePlanInput.from_mapping(payload)
    assert set(validated.to_dict()["soil_moisture_sensor_plans_by_sector"]["trees"]["sensor_calibrations_by_id"]) == {"near", "between"}


def test_complete_plan_input_rejects_missing_sensor_specific_calibration():
    payload = _payload()
    payload["soil_moisture_sensor_plans_by_sector"] = {
        "trees": {
            "sensor_readings": [
                {"sensor_id": "near", "raw_sensor_reading": 200, "layer_thickness_m": 0.4},
            ],
            "field_capacity_vwc": 0.3,
            "wilting_point_vwc": 0.15,
            "root_depth_m": 0.4,
            "depletion_fraction": 0.5,
            "irrigated_area_m2": 100,
            "application_efficiency_percent": 85,
            "sector_flow_lph": 400,
            "sensor_calibrations_by_id": {
                "between": {"paired_measurements": []},
            },
        }
    }
    with pytest.raises(ValueError, match="must match the sensor IDs"):
        CompletePlanInput.from_mapping(payload)

@pytest.mark.parametrize("field", ["salt_load_parameters", "salt_balance_parameters"])
def test_complete_plan_input_accepts_measured_salt_assessment_objects(field):
    payload = _payload()
    payload[field] = {}
    validated = CompletePlanInput.from_mapping(payload)
    assert validated.to_dict()[field] == {}


@pytest.mark.parametrize("field", ["salt_load_parameters", "salt_balance_parameters"])
def test_complete_plan_input_rejects_non_object_salt_assessment(field):
    payload = _payload()
    payload[field] = []
    with pytest.raises(ValueError, match="must be a JSON object"):
        CompletePlanInput.from_mapping(payload)


def _salt_measurement_context(start="2026-01-01", end="2026-01-31", boundary="field-c"):
    return {
        "accounting_period_start": start,
        "accounting_period_end": end,
        "field_boundary_id": boundary,
    }


def test_complete_plan_input_accepts_matching_salt_measurement_contexts():
    payload = _payload()
    payload["salt_balance_parameters"] = {
        "irrigation_measurement_context": _salt_measurement_context(),
        "drainage_measurement_context": _salt_measurement_context(),
    }
    validated = CompletePlanInput.from_mapping(payload)
    assert validated.to_dict()["salt_balance_parameters"]["irrigation_measurement_context"] == (
        validated.to_dict()["salt_balance_parameters"]["drainage_measurement_context"]
    )


def test_complete_plan_input_rejects_salt_balance_context_for_different_periods():
    payload = _payload()
    payload["salt_balance_parameters"] = {
        "irrigation_measurement_context": _salt_measurement_context(),
        "drainage_measurement_context": _salt_measurement_context(end="2026-02-01"),
    }
    with pytest.raises(ValueError, match="share the same accounting period"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_input_rejects_partial_salt_balance_context():
    payload = _payload()
    payload["salt_balance_parameters"] = {
        "irrigation_measurement_context": _salt_measurement_context(),
    }
    with pytest.raises(ValueError, match="must provide both"):
        CompletePlanInput.from_mapping(payload)


@pytest.mark.parametrize("start,end", [
    ("2026/01/01", "2026-01-31"),
    ("2026-02-01", "2026-01-31"),
])
def test_complete_plan_input_rejects_invalid_salt_balance_period(start, end):
    payload = _payload()
    context = _salt_measurement_context(start=start, end=end)
    payload["salt_balance_parameters"] = {
        "irrigation_measurement_context": context,
        "drainage_measurement_context": context.copy(),
    }
    with pytest.raises(ValueError, match="dates must use ISO|must not precede"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_input_accepts_leaching_parameters_object():
    payload = _payload()
    payload["leaching_parameters"] = {
        "irrigation_water_ec_ds_m": 1.0,
        "crop_max_soil_ec_ds_m": 4.0,
        "net_irrigation_depth_mm": 5.0,
        "irrigated_area_m2": 100.0,
        "application_efficiency_percent": 90.0,
        "sector_flow_lph": 1000.0,
    }
    assert CompletePlanInput.from_mapping(payload).to_dict()["leaching_parameters"] == (
        payload["leaching_parameters"]
    )


def test_complete_plan_input_rejects_non_object_leaching_parameters():
    payload = _payload()
    payload["leaching_parameters"] = []
    with pytest.raises(ValueError, match="leaching_parameters.*JSON object"):
        CompletePlanInput.from_mapping(payload)

@pytest.mark.parametrize("field", [
    "measured_pump_parameters",
    "filter_pressure_trend_parameters",
    "filter_cleaning_parameters",
    "filter_backwash_parameters",
    "fertigation_parameters",
    "metered_irrigation_parameters",
    "field_irrigation_application_parameters",
    "water_meter_accuracy_parameters",
])
def test_complete_plan_input_rejects_non_object_operational_assessment_parameters(field):
    payload = _payload()
    payload[field] = []

    with pytest.raises(ValueError, match=f"complete-plan field '{field}' must be a JSON object"):
        CompletePlanInput.from_mapping(payload)

@pytest.mark.parametrize("samples", [[], {}, [None]])
def test_complete_plan_input_rejects_invalid_emitter_measurement_collections(samples):
    payload = _payload()
    payload["emitter_flow_measurements_by_sector"] = {"trees": samples}
    with pytest.raises(ValueError, match="emitter_flow_measurements_by_sector"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_input_rejects_unknown_emitter_measurement_sector():
    payload = _payload()
    payload["emitter_flow_measurements_by_sector"] = {
        "other": [{
            "collected_volume_ml": 100,
            "collection_duration_minutes": 5,
            "position": "head",
        }]
    }
    with pytest.raises(ValueError, match="contains unknown sectors"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_input_requires_emitter_measurement_position():
    payload = _payload()
    payload["emitter_flow_measurements_by_sector"] = {
        "trees": [{
            "collected_volume_ml": 100,
            "collection_duration_minutes": 5,
        }]
    }
    with pytest.raises(ValueError, match="missing required fields: position"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_input_accepts_complete_emitter_measurements():
    payload = _payload()
    payload["emitter_flow_measurements_by_sector"] = {
        "trees": [
            {"collected_volume_ml": 100, "collection_duration_minutes": 5, "position": "head", "lateral_id": "L1"},
            {"collected_volume_ml": 95, "collection_duration_minutes": 5, "position": "middle", "lateral_id": "L1"},
            {"collected_volume_ml": 90, "collection_duration_minutes": 5, "position": "tail", "lateral_id": "L1"},
            {"collected_volume_ml": 102, "collection_duration_minutes": 5, "position": "head", "lateral_id": "L2"},
            {"collected_volume_ml": 97, "collection_duration_minutes": 5, "position": "middle", "lateral_id": "L2"},
            {"collected_volume_ml": 92, "collection_duration_minutes": 5, "position": "tail", "lateral_id": "L2"},
        ]
    }
    assert CompletePlanInput.from_mapping(payload).to_dict() == payload


def test_complete_plan_input_requires_four_emitter_measurements_per_sector():
    payload = _payload()
    payload["emitter_flow_measurements_by_sector"] = {
        "trees": [
            {"collected_volume_ml": 100, "collection_duration_minutes": 5, "position": "head"},
            {"collected_volume_ml": 95, "collection_duration_minutes": 5, "position": "middle"},
            {"collected_volume_ml": 90, "collection_duration_minutes": 5, "position": "tail"},
        ]
    }
    with pytest.raises(ValueError, match="require at least four samples"):
        CompletePlanInput.from_mapping(payload)

def test_complete_plan_input_rejects_partially_supplied_lateral_ids():
    payload = _payload()
    payload["emitter_flow_measurements_by_sector"] = {
        "trees": [
            {"collected_volume_ml": 100, "collection_duration_minutes": 5, "position": "head", "lateral_id": "L1"},
            {"collected_volume_ml": 95, "collection_duration_minutes": 5, "position": "middle"},
            {"collected_volume_ml": 90, "collection_duration_minutes": 5, "position": "tail", "lateral_id": "L1"},
            {"collected_volume_ml": 92, "collection_duration_minutes": 5, "position": "tail", "lateral_id": "L1"},
        ]
    }
    with pytest.raises(ValueError, match="lateral_id for every sample"):
        CompletePlanInput.from_mapping(payload)

@pytest.mark.parametrize(
    "field,value",
    [
        ("collected_volume_ml", 0),
        ("collected_volume_ml", -1),
        ("collected_volume_ml", True),
        ("collected_volume_ml", "100"),
        ("collected_volume_ml", float("nan")),
        ("collected_volume_ml", float("inf")),
        ("collection_duration_minutes", 0),
        ("collection_duration_minutes", -1),
        ("collection_duration_minutes", False),
        ("collection_duration_minutes", "5"),
        ("collection_duration_minutes", float("nan")),
        ("collection_duration_minutes", float("inf")),
    ],
)
def test_complete_plan_input_rejects_invalid_emitter_measurement_values(field, value):
    payload = _payload()
    samples = [
        {"collected_volume_ml": 100, "collection_duration_minutes": 5, "position": "head"},
        {"collected_volume_ml": 95, "collection_duration_minutes": 5, "position": "middle"},
        {"collected_volume_ml": 90, "collection_duration_minutes": 5, "position": "tail"},
        {"collected_volume_ml": 92, "collection_duration_minutes": 5, "position": "tail"},
    ]
    samples[0][field] = value
    payload["emitter_flow_measurements_by_sector"] = {"trees": samples}

    with pytest.raises(ValueError, match=f"{field} must be finite and positive"):
        CompletePlanInput.from_mapping(payload)


def test_complete_plan_input_rejects_emitter_measurement_that_overflows_calculated_flow():
    payload = _payload()
    payload["emitter_flow_measurements_by_sector"] = {
        "trees": [
            {"collected_volume_ml": 1e308, "collection_duration_minutes": 1e-308, "position": "head"},
            {"collected_volume_ml": 100, "collection_duration_minutes": 5, "position": "middle"},
            {"collected_volume_ml": 90, "collection_duration_minutes": 5, "position": "tail"},
            {"collected_volume_ml": 92, "collection_duration_minutes": 5, "position": "tail"},
        ]
    }

    with pytest.raises(ValueError, match="produces a non-finite or non-positive flow"):
        CompletePlanInput.from_mapping(payload)
