"""Validated input model for the integrated complete-irrigation workflow.

This module validates cross-section structure and sector relationships. The
calculation modules remain responsible for domain-specific numeric validation.
"""

from dataclasses import dataclass
import math


_REQUIRED = {
    "sectors",
    "upstream_system_parameters",
    "pump_data",
    "pressure_range",
    "soil_water_by_sector",
    "available_runtime_hours_per_day",
    "planning_horizon_days",
}
_OPTIONAL = {
    "pump_efficiency_percent",
    "motor_efficiency_percent",
    "flow_match_tolerance_percent",
    "suction_parameters",
    "network_pump_parameters",
    "first_irrigation_day_by_sector",
    "sensor_based_sector_decisions",
    "soil_moisture_assessments_by_sector",
    "soil_moisture_sensor_plans_by_sector",
    "salinity_parameters",
    "water_quality_parameters",
    "drip_wetted_root_zone_parameters",
    "depth_resolved_wetted_root_zone_parameters",
    "emitter_flow_measurements_by_sector",
    "measured_pump_parameters",
    "filter_pressure_trend_parameters",
    "filter_cleaning_parameters",
    "filter_backwash_parameters",
    "fertigation_parameters",
    "metered_irrigation_parameters",
    "field_irrigation_application_parameters",
    "water_meter_accuracy_parameters",
    "salt_load_parameters",
    "salt_balance_parameters",
    "leaching_parameters",
}


def _require_mapping(payload, key):
    value = payload.get(key)
    if not isinstance(value, dict):
        raise ValueError(f"complete-plan field '{key}' must be a JSON object.")
    return value


def _require_positive_number(value, field):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0
    ):
        raise ValueError(f"complete-plan field '{field}' must be a finite positive number.")


@dataclass(frozen=True)
class CompletePlanInput:
    """Validated, shallow-copied input envelope for a complete irrigation plan."""

    data: dict

    @classmethod
    def from_mapping(cls, payload):
        if not isinstance(payload, dict):
            raise ValueError("Complete-plan input JSON must contain an object.")

        missing = sorted(_REQUIRED - set(payload))
        if missing:
            raise ValueError(
                "Missing required complete-plan fields: " + ", ".join(missing)
            )
        unknown = sorted(set(payload) - _REQUIRED - _OPTIONAL)
        if unknown:
            raise ValueError(
                "Unknown complete-plan fields: " + ", ".join(unknown)
            )

        sectors = payload["sectors"]
        if not isinstance(sectors, list):
            raise ValueError("complete-plan field 'sectors' must be a JSON list.")

        sector_names = []
        for index, sector in enumerate(sectors):
            if not isinstance(sector, dict):
                raise ValueError(f"complete-plan sectors[{index}] must be a JSON object.")
            name = sector.get("name")
            if not isinstance(name, str) or not name.strip():
                raise ValueError(
                    f"complete-plan sectors[{index}].name must be a non-empty string."
                )
            if not isinstance(sector.get("sector_parameters"), dict):
                raise ValueError(
                    f"complete-plan sectors[{index}].sector_parameters must be a JSON object."
                )
            sector_names.append(name)
        if len(sector_names) != len(set(sector_names)):
            raise ValueError("complete-plan sector names must be unique.")

        network_pump_parameters = payload.get("network_pump_parameters")
        if network_pump_parameters is not None:
            if not isinstance(network_pump_parameters, dict):
                raise ValueError(
                    "complete-plan field 'network_pump_parameters' must be a JSON object."
                )
            sector_name = network_pump_parameters.get("sector_name")
            if sector_name is not None and (
                not isinstance(sector_name, str) or not sector_name.strip()
            ):
                raise ValueError(
                    "complete-plan field 'network_pump_parameters.sector_name' "
                    "must be a non-empty string when supplied."
                )

        for key in (
            "upstream_system_parameters",
            "pump_data",
            "pressure_range",
            "soil_water_by_sector",
        ):
            _require_mapping(payload, key)

        invalid_soil_sectors = sorted(
            name for name, values in payload["soil_water_by_sector"].items()
            if not isinstance(values, dict)
        )
        if invalid_soil_sectors:
            raise ValueError(
                "complete-plan soil_water_by_sector values must be JSON objects for: "
                + ", ".join(invalid_soil_sectors)
            )
        soil_names = set(payload["soil_water_by_sector"])
        designed_names = set(sector_names)
        missing_soil = sorted(designed_names - soil_names)
        extra_soil = sorted(soil_names - designed_names)
        if missing_soil or extra_soil:
            details = []
            if missing_soil:
                details.append("missing soil-water sectors: " + ", ".join(missing_soil))
            if extra_soil:
                details.append("unknown soil-water sectors: " + ", ".join(extra_soil))
            raise ValueError("complete-plan sector mapping mismatch, " + "; ".join(details))

        _require_positive_number(
            payload["available_runtime_hours_per_day"],
            "available_runtime_hours_per_day",
        )
        horizon = payload["planning_horizon_days"]
        if isinstance(horizon, bool) or not isinstance(horizon, int) or horizon <= 0:
            raise ValueError("complete-plan field 'planning_horizon_days' must be a positive integer.")

        tolerance = payload.get("flow_match_tolerance_percent", 5.0)
        if (
            isinstance(tolerance, bool)
            or not isinstance(tolerance, (int, float))
            or not math.isfinite(tolerance)
            or not 0 <= tolerance < 100
        ):
            raise ValueError(
                "complete-plan field 'flow_match_tolerance_percent' must be finite, "
                "non-negative, and less than 100."
            )

        for key in (
            "suction_parameters",
            "network_pump_parameters",
            "first_irrigation_day_by_sector",
            "sensor_based_sector_decisions",
            "soil_moisture_assessments_by_sector",
            "soil_moisture_sensor_plans_by_sector",
            "salinity_parameters",
            "water_quality_parameters",
            "drip_wetted_root_zone_parameters",
            "depth_resolved_wetted_root_zone_parameters",
            "emitter_flow_measurements_by_sector",
            "salt_load_parameters",
            "salt_balance_parameters",
            "leaching_parameters",
            "measured_pump_parameters",
            "filter_pressure_trend_parameters",
            "filter_cleaning_parameters",
            "filter_backwash_parameters",
            "fertigation_parameters",
            "metered_irrigation_parameters",
            "field_irrigation_application_parameters",
            "water_meter_accuracy_parameters",
        ):
            if key in payload and not isinstance(payload[key], dict):
                raise ValueError(f"complete-plan field '{key}' must be a JSON object.")

        emitter_measurements = payload.get("emitter_flow_measurements_by_sector")
        if emitter_measurements is not None:
            unknown_measurement_sectors = sorted(set(emitter_measurements) - designed_names)
            if unknown_measurement_sectors:
                raise ValueError(
                    "complete-plan field 'emitter_flow_measurements_by_sector' "
                    "contains unknown sectors: " + ", ".join(unknown_measurement_sectors)
                )
            for sector_name, samples in emitter_measurements.items():
                if not isinstance(samples, list) or not samples:
                    raise ValueError(
                        "emitter_flow_measurements_by_sector values must be non-empty JSON lists."
                    )
                for index, sample in enumerate(samples, start=1):
                    if not isinstance(sample, dict):
                        raise ValueError(
                            f"emitter_flow_measurements_by_sector['{sector_name}'][{index - 1}] "
                            "must be a JSON object."
                        )
                    required_sample_fields = {
                        "collected_volume_ml", "collection_duration_minutes", "position"
                    }
                    missing_sample_fields = sorted(required_sample_fields - set(sample))
                    if missing_sample_fields:
                        raise ValueError(
                            f"emitter_flow_measurements_by_sector['{sector_name}'][{index - 1}] "
                            "is missing required fields: " + ", ".join(missing_sample_fields)
                        )
                    unknown_sample_fields = set(sample) - required_sample_fields - {"lateral_id"}
                    if unknown_sample_fields:
                        raise ValueError(
                            f"emitter_flow_measurements_by_sector['{sector_name}'][{index - 1}] "
                            "has unknown fields: " + ", ".join(sorted(unknown_sample_fields))
                        )
                    if not isinstance(sample["position"], str) or not sample["position"].strip():
                        raise ValueError(
                            f"emitter_flow_measurements_by_sector['{sector_name}'][{index - 1}].position "
                            "must be a non-empty string."
                        )
                    if "lateral_id" in sample and (
                        not isinstance(sample["lateral_id"], str) or not sample["lateral_id"].strip()
                    ):
                        raise ValueError(
                            f"emitter_flow_measurements_by_sector['{sector_name}'][{index - 1}].lateral_id "
                            "must be a non-empty string when supplied."
                        )

        salt_balance = payload.get("salt_balance_parameters")
        if salt_balance is not None:
            context_keys = {"irrigation_measurement_context", "drainage_measurement_context"}
            supplied_contexts = context_keys.intersection(salt_balance)
            if supplied_contexts and supplied_contexts != context_keys:
                raise ValueError(
                    "salt_balance_parameters must provide both irrigation_measurement_context "
                    "and drainage_measurement_context when either is supplied."
                )
            for context_key in sorted(supplied_contexts):
                context = salt_balance[context_key]
                required_context_fields = {
                    "accounting_period_start", "accounting_period_end", "field_boundary_id"
                }
                if not isinstance(context, dict) or set(context) != required_context_fields:
                    raise ValueError(
                        f"salt_balance_parameters.{context_key} must contain exactly "
                        "accounting_period_start, accounting_period_end, and field_boundary_id."
                    )
                for field in ("accounting_period_start", "accounting_period_end", "field_boundary_id"):
                    value = context[field]
                    if not isinstance(value, str) or not value.strip():
                        raise ValueError(
                            f"salt_balance_parameters.{context_key}.{field} must be a non-empty string."
                        )
                try:
                    from datetime import date
                    period_start = date.fromisoformat(context["accounting_period_start"])
                    period_end = date.fromisoformat(context["accounting_period_end"])
                except ValueError:
                    raise ValueError(
                        f"salt_balance_parameters.{context_key} dates must use ISO YYYY-MM-DD format."
                    ) from None
                if period_end < period_start:
                    raise ValueError(
                        f"salt_balance_parameters.{context_key} accounting period end "
                        "must not precede its start."
                    )
            if supplied_contexts == context_keys:
                irrigation_context = salt_balance["irrigation_measurement_context"]
                drainage_context = salt_balance["drainage_measurement_context"]
                if irrigation_context != drainage_context:
                    raise ValueError(
                        "Irrigation and drainage salt measurements must share the same "
                        "accounting period and field_boundary_id."
                    )

        sensor_input_modes = [
            key for key in (
                "sensor_based_sector_decisions",
                "soil_moisture_assessments_by_sector",
                "soil_moisture_sensor_plans_by_sector",
            )
            if payload.get(key) is not None
        ]
        if len(sensor_input_modes) > 1:
            raise ValueError(
                "Provide only one of sensor_based_sector_decisions, "
                "soil_moisture_assessments_by_sector, or "
                "soil_moisture_sensor_plans_by_sector."
            )

        for key in (
            "first_irrigation_day_by_sector",
            "sensor_based_sector_decisions",
            "soil_moisture_assessments_by_sector",
            "soil_moisture_sensor_plans_by_sector",
        ):
            if key in payload:
                unknown_sectors = sorted(set(payload[key]) - designed_names)
                if unknown_sectors:
                    raise ValueError(
                        f"complete-plan field '{key}' contains unknown sectors: "
                        + ", ".join(unknown_sectors)
                    )

        sensor_plans = payload.get("soil_moisture_sensor_plans_by_sector")
        if sensor_plans is not None:
            if not sensor_plans:
                raise ValueError(
                    "soil_moisture_sensor_plans_by_sector must contain at least one sector."
                )
            required_sensor_plan_fields = {
                "sensor_readings",
                "field_capacity_vwc",
                "wilting_point_vwc",
                "root_depth_m",
                "depletion_fraction",
                "irrigated_area_m2",
                "application_efficiency_percent",
                "sector_flow_lph",
            }
            optional_sensor_plan_fields = {
                "leaching_fraction",
                "spatial_sensor_readings",
                "effective_root_zone_volume_m3",
                "sensor_calibration",
                "sensor_calibrations_by_id",
            }
            for sector_name, parameters in sensor_plans.items():
                if not isinstance(parameters, dict):
                    raise ValueError(
                        "soil_moisture_sensor_plans_by_sector values must be JSON objects."
                    )
                missing_sensor_fields = sorted(
                    required_sensor_plan_fields - set(parameters)
                )
                if missing_sensor_fields:
                    raise ValueError(
                        f"soil_moisture_sensor_plans_by_sector['{sector_name}'] "
                        "is missing required fields: "
                        + ", ".join(missing_sensor_fields)
                    )
                unknown_sensor_fields = sorted(
                    set(parameters)
                    - required_sensor_plan_fields
                    - optional_sensor_plan_fields
                )
                if unknown_sensor_fields:
                    raise ValueError(
                        f"soil_moisture_sensor_plans_by_sector['{sector_name}'] "
                        "has unknown fields: "
                        + ", ".join(unknown_sensor_fields)
                    )
                if not isinstance(parameters["sensor_readings"], list):
                    raise ValueError(
                        f"soil_moisture_sensor_plans_by_sector['{sector_name}'].sensor_readings "
                        "must be a JSON list."
                    )
                calibration = parameters.get("sensor_calibration")
                if calibration is not None:
                    if not isinstance(calibration, dict) or set(calibration) != {"paired_measurements"}:
                        raise ValueError(
                            f"soil_moisture_sensor_plans_by_sector['{sector_name}'].sensor_calibration "
                            "must contain only paired_measurements."
                        )
                    if not isinstance(calibration["paired_measurements"], list):
                        raise ValueError("sensor_calibration.paired_measurements must be a JSON list.")
                    if not parameters["sensor_readings"] or any(
                        not isinstance(item, dict) or "raw_sensor_reading" not in item
                        or "measured_vwc" in item
                        for item in parameters["sensor_readings"]
                    ):
                        raise ValueError(
                            "Calibrated depth readings must use raw_sensor_reading and must not include measured_vwc."
                        )
                    if "spatial_sensor_readings" in parameters and (
                        not parameters["spatial_sensor_readings"] or any(
                            not isinstance(item, dict) or "raw_sensor_reading" not in item
                            or "measured_vwc" in item
                            for item in parameters["spatial_sensor_readings"]
                        )
                    ):
                        raise ValueError(
                            "Calibrated spatial readings must use raw_sensor_reading and must not include measured_vwc."
                        )
                calibrations_by_id = parameters.get("sensor_calibrations_by_id")
                if calibrations_by_id is not None:
                    if not isinstance(calibrations_by_id, dict) or not calibrations_by_id:
                        raise ValueError("sensor_calibrations_by_id must be a non-empty JSON object.")
                    if parameters.get("sensor_calibration") is not None:
                        raise ValueError("Provide sensor_calibration or sensor_calibrations_by_id, not both.")
                    for sensor_id, calibration_spec in calibrations_by_id.items():
                        if not isinstance(sensor_id, str) or not sensor_id.strip():
                            raise ValueError("Sensor calibration IDs must be non-empty strings.")
                        if not isinstance(calibration_spec, dict) or set(calibration_spec) != {"paired_measurements"}:
                            raise ValueError(f"Calibration for sensor '{sensor_id}' must contain only paired_measurements.")
                        if not isinstance(calibration_spec["paired_measurements"], list):
                            raise ValueError(f"Calibration pairs for sensor '{sensor_id}' must be a JSON list.")
                    all_readings = list(parameters["sensor_readings"])
                    if "spatial_sensor_readings" in parameters:
                        all_readings.extend(parameters["spatial_sensor_readings"])
                    used_ids = set()
                    if not all_readings or any(
                        not isinstance(item, dict)
                        or not isinstance(item.get("sensor_id"), str)
                        or not item.get("sensor_id", "").strip()
                        or "raw_sensor_reading" not in item
                        or "measured_vwc" in item
                        for item in all_readings
                    ):
                        raise ValueError(
                            "Per-sensor calibrated readings require sensor_id and raw_sensor_reading, without measured_vwc."
                        )
                    used_ids = {item["sensor_id"] for item in all_readings}
                    missing_ids = sorted(used_ids - set(calibrations_by_id))
                    unused_ids = sorted(set(calibrations_by_id) - used_ids)
                    if missing_ids or unused_ids:
                        raise ValueError(
                            "sensor_calibrations_by_id must match the sensor IDs in readings. "
                            f"Missing: {missing_ids}. Unused: {unused_ids}."
                        )
                has_spatial_readings = "spatial_sensor_readings" in parameters
                has_spatial_volume = "effective_root_zone_volume_m3" in parameters
                if has_spatial_readings != has_spatial_volume:
                    raise ValueError(
                        f"soil_moisture_sensor_plans_by_sector['{sector_name}'] "
                        "must supply spatial_sensor_readings and "
                        "effective_root_zone_volume_m3 together."
                    )
                if has_spatial_readings and not isinstance(
                    parameters["spatial_sensor_readings"], list
                ):
                    raise ValueError(
                        f"soil_moisture_sensor_plans_by_sector['{sector_name}'].spatial_sensor_readings "
                        "must be a JSON list."
                    )

        metered_irrigation_parameters = payload.get("metered_irrigation_parameters")
        if metered_irrigation_parameters is not None:
            if not isinstance(metered_irrigation_parameters, dict):
                raise ValueError("complete-plan field 'metered_irrigation_parameters' must be a JSON object.")
            allowed_metered_sections = {"event", "depth"}
            unknown_sections = sorted(set(metered_irrigation_parameters) - allowed_metered_sections)
            if unknown_sections:
                raise ValueError(
                    "complete-plan field 'metered_irrigation_parameters' contains unknown sections: "
                    + ", ".join(unknown_sections)
                )
            if "event" not in metered_irrigation_parameters:
                raise ValueError("complete-plan field 'metered_irrigation_parameters' requires an event section.")
            event_schema = {
                "required": {
                    "target_volume_m3", "meter_start_m3", "meter_end_m3",
                    "duration_minutes",
                },
                "optional": {
                    "planned_sector_flow_m3_h", "acceptable_deviation_percent",
                },
            }
            depth_schema = {
                "required": {
                    "irrigated_area_m2", "target_net_depth_mm",
                    "application_efficiency_percent",
                },
                "optional": {"acceptable_deviation_percent"},
            }
            for section, schema in (("event", event_schema), ("depth", depth_schema)):
                if section not in metered_irrigation_parameters:
                    continue
                parameters = metered_irrigation_parameters[section]
                if not isinstance(parameters, dict):
                    raise ValueError(f"complete-plan metered-irrigation section '{section}' must be a JSON object.")
                missing_fields = sorted(schema["required"] - set(parameters))
                unknown_fields = sorted(set(parameters) - schema["required"] - schema["optional"])
                if missing_fields or unknown_fields:
                    details = []
                    if missing_fields:
                        details.append("missing: " + ", ".join(missing_fields))
                    if unknown_fields:
                        details.append("unknown: " + ", ".join(unknown_fields))
                    raise ValueError(
                        f"complete-plan metered-irrigation section '{section}' has invalid fields ("
                        + "; ".join(details) + ")."
                    )

        meter_accuracy = payload.get("water_meter_accuracy_parameters")
        if meter_accuracy is not None:
            if not isinstance(meter_accuracy, dict):
                raise ValueError("complete-plan field 'water_meter_accuracy_parameters' must be a JSON object.")
            required_meter_fields = {
                "meter_start_reading_m3", "meter_end_reading_m3", "reference_volume_m3",
            }
            optional_meter_fields = {"acceptable_error_percent"}
            missing_meter_fields = sorted(required_meter_fields - set(meter_accuracy))
            unknown_meter_fields = sorted(set(meter_accuracy) - required_meter_fields - optional_meter_fields)
            if missing_meter_fields or unknown_meter_fields:
                details = []
                if missing_meter_fields:
                    details.append("missing: " + ", ".join(missing_meter_fields))
                if unknown_meter_fields:
                    details.append("unknown: " + ", ".join(unknown_meter_fields))
                raise ValueError(
                    "complete-plan field 'water_meter_accuracy_parameters' has invalid fields ("
                    + "; ".join(details) + ")."
                )

        field_application = payload.get("field_irrigation_application_parameters")
        if field_application is not None:
            if not isinstance(field_application, dict):
                raise ValueError("complete-plan field 'field_irrigation_application_parameters' must be a JSON object.")
            required_fields = {"irrigated_area_m2", "soil_layers"}
            optional_fields = {"applied_volume_m3"}
            missing_fields = sorted(required_fields - set(field_application))
            unknown_fields = sorted(set(field_application) - required_fields - optional_fields)
            if missing_fields or unknown_fields:
                details = []
                if missing_fields:
                    details.append("missing: " + ", ".join(missing_fields))
                if unknown_fields:
                    details.append("unknown: " + ", ".join(unknown_fields))
                raise ValueError(
                    "complete-plan field 'field_irrigation_application_parameters' has invalid fields ("
                    + "; ".join(details) + ")."
                )
            layers = field_application["soil_layers"]
            if not isinstance(layers, list) or not layers:
                raise ValueError("complete-plan field 'field_irrigation_application_parameters.soil_layers' must be a non-empty list.")
            layer_fields = {
                "depth_m", "moisture_before_m3_m3", "moisture_after_m3_m3",
            }
            for index, layer in enumerate(layers, start=1):
                if not isinstance(layer, dict):
                    raise ValueError(f"complete-plan soil_layers[{index - 1}] must be a JSON object.")
                missing_layer = sorted(layer_fields - set(layer))
                unknown_layer = sorted(set(layer) - layer_fields)
                if missing_layer or unknown_layer:
                    details = []
                    if missing_layer:
                        details.append("missing: " + ", ".join(missing_layer))
                    if unknown_layer:
                        details.append("unknown: " + ", ".join(unknown_layer))
                    raise ValueError(
                        f"complete-plan soil_layers[{index - 1}] has invalid fields ("
                        + "; ".join(details) + ")."
                    )
            has_metered_event = (
                isinstance(payload.get("metered_irrigation_parameters"), dict)
                and isinstance(payload["metered_irrigation_parameters"].get("event"), dict)
            )
            has_applied_volume = "applied_volume_m3" in field_application
            if has_metered_event and has_applied_volume:
                raise ValueError(
                    "complete-plan field application volume must come from the metered event or applied_volume_m3, not both."
                )
            if not has_metered_event and not has_applied_volume:
                raise ValueError(
                    "complete-plan field application requires applied_volume_m3 when no metered irrigation event is supplied."
                )

        measured_pump_parameters = payload.get("measured_pump_parameters")
        if measured_pump_parameters is not None:
            if not isinstance(measured_pump_parameters, dict):
                raise ValueError(
                    "complete-plan field 'measured_pump_parameters' must be a JSON object."
                )
            required_measured_pump_fields = {
                "measured_flow_m3_h",
                "measured_total_dynamic_head_m",
                "measured_electrical_input_power_kw",
            }
            missing_measured_pump_fields = sorted(
                required_measured_pump_fields - set(measured_pump_parameters)
            )
            unknown_measured_pump_fields = sorted(
                set(measured_pump_parameters) - required_measured_pump_fields
            )
            if missing_measured_pump_fields or unknown_measured_pump_fields:
                details = []
                if missing_measured_pump_fields:
                    details.append("missing: " + ", ".join(missing_measured_pump_fields))
                if unknown_measured_pump_fields:
                    details.append("unknown: " + ", ".join(unknown_measured_pump_fields))
                raise ValueError(
                    "complete-plan field 'measured_pump_parameters' has invalid fields ("
                    + "; ".join(details) + ")."
                )

        filter_schemas = {
            "filter_backwash_parameters": {
                "required": {
                    "backwash_flow_per_filter_lph",
                    "backwash_duration_minutes",
                    "number_of_filters",
                },
                "optional": {
                    "backwash_mode", "cycles_per_day", "available_makeup_flow_lph",
                },
            },
            "filter_pressure_trend_parameters": {
                "required": {"measurements", "cleaning_threshold_bar"},
                "optional": {"maximum_flow_variation_percent"},
            },
            "filter_cleaning_parameters": {
                "required": {
                    "pre_cleaning_pressure_drop_bar",
                    "post_cleaning_pressure_drop_bar",
                    "acceptable_post_cleaning_pressure_drop_bar",
                },
                "optional": set(),
            },
        }
        fertigation_parameters = payload.get("fertigation_parameters")
        if fertigation_parameters is not None:
            if not isinstance(fertigation_parameters, dict):
                raise ValueError("complete-plan field 'fertigation_parameters' must be a JSON object.")
            fertigation_schemas = {
                "design": {
                    "required": {
                        "target_nutrient_mg_l", "irrigation_flow_m3_h",
                        "fertilizer_nutrient_fraction",
                        "stock_solution_concentration_kg_l",
                        "irrigation_duration_hours",
                    },
                    "optional": set(),
                },
                "injector_calibration": {
                    "required": {
                        "measured_stock_volume_l", "measurement_duration_minutes",
                        "nominal_injector_flow_lph",
                    },
                    "optional": {"acceptable_deviation_percent"},
                },
                "actual_delivery": {
                    "required": {
                        "stock_nutrient_concentration_mg_l",
                        "measured_injector_flow_lph", "irrigation_flow_m3_h",
                    },
                    "optional": {"source_nutrient_concentration_mg_l"},
                },
            }
            unknown_sections = sorted(set(fertigation_parameters) - set(fertigation_schemas))
            if unknown_sections:
                raise ValueError(
                    "complete-plan field 'fertigation_parameters' contains unknown sections: "
                    + ", ".join(unknown_sections)
                )
            if not fertigation_parameters:
                raise ValueError("complete-plan field 'fertigation_parameters' must contain at least one assessment.")
            for section, schema in fertigation_schemas.items():
                if section not in fertigation_parameters:
                    continue
                parameters = fertigation_parameters[section]
                if not isinstance(parameters, dict):
                    raise ValueError(f"complete-plan fertigation section '{section}' must be a JSON object.")
                missing_fields = sorted(schema["required"] - set(parameters))
                unknown_fields = sorted(set(parameters) - schema["required"] - schema["optional"])
                if missing_fields or unknown_fields:
                    details = []
                    if missing_fields:
                        details.append("missing: " + ", ".join(missing_fields))
                    if unknown_fields:
                        details.append("unknown: " + ", ".join(unknown_fields))
                    raise ValueError(
                        f"complete-plan fertigation section '{section}' has invalid fields ("
                        + "; ".join(details) + ")."
                    )

        for field, schema in filter_schemas.items():
            parameters = payload.get(field)
            if parameters is None:
                continue
            if not isinstance(parameters, dict):
                raise ValueError(f"complete-plan field '{field}' must be a JSON object.")
            missing_fields = sorted(schema["required"] - set(parameters))
            unknown_fields = sorted(set(parameters) - schema["required"] - schema["optional"])
            if missing_fields or unknown_fields:
                details = []
                if missing_fields:
                    details.append("missing: " + ", ".join(missing_fields))
                if unknown_fields:
                    details.append("unknown: " + ", ".join(unknown_fields))
                raise ValueError(
                    f"complete-plan field '{field}' has invalid fields (" + "; ".join(details) + ")."
                )

        emitter_measurements = payload.get("emitter_flow_measurements_by_sector")
        if emitter_measurements is not None:
            if not isinstance(emitter_measurements, dict):
                raise ValueError(
                    "complete-plan field 'emitter_flow_measurements_by_sector' must be a JSON object."
                )
            unknown_measurement_sectors = sorted(set(emitter_measurements) - designed_names)
            if unknown_measurement_sectors:
                raise ValueError(
                    "complete-plan field 'emitter_flow_measurements_by_sector' contains unknown sectors: "
                    + ", ".join(unknown_measurement_sectors)
                )
            for sector_name, samples in emitter_measurements.items():
                if not isinstance(samples, list):
                    raise ValueError(
                        f"emitter_flow_measurements_by_sector['{sector_name}'] must be a JSON list."
                    )
                if len(samples) < 4:
                    raise ValueError(
                        f"Emitter measurements for sector '{sector_name}' require at least four samples."
                    )
                for index, sample in enumerate(samples, start=1):
                    if not isinstance(sample, dict):
                        raise ValueError(
                            f"Emitter measurement {index} for sector '{sector_name}' must be a JSON object."
                        )
                    required_sample_fields = {
                        "collected_volume_ml", "collection_duration_minutes", "position"
                    }
                    optional_sample_fields = {"lateral_id"}
                    missing_sample_fields = sorted(required_sample_fields - set(sample))
                    unknown_sample_fields = sorted(
                        set(sample) - required_sample_fields - optional_sample_fields
                    )
                    if missing_sample_fields or unknown_sample_fields:
                        details = []
                        if missing_sample_fields:
                            details.append("missing: " + ", ".join(missing_sample_fields))
                        if unknown_sample_fields:
                            details.append("unknown: " + ", ".join(unknown_sample_fields))
                        raise ValueError(
                            f"Emitter measurement {index} for sector '{sector_name}' has invalid fields ("
                            + "; ".join(details) + ")."
                        )
                    if not isinstance(sample["position"], str) or sample["position"] not in {"head", "middle", "tail"}:
                        raise ValueError(
                            f"Emitter measurement {index} for sector '{sector_name}' position must be head, middle, or tail."
                        )
                    lateral_id = sample.get("lateral_id")
                    if lateral_id is not None and (
                        not isinstance(lateral_id, str) or not lateral_id.strip()
                    ):
                        raise ValueError(
                            f"Emitter measurement {index} for sector '{sector_name}' lateral_id must be a non-empty string."
                        )
                positions = {sample["position"] for sample in samples}
                missing_positions = sorted({"head", "middle", "tail"} - positions)
                if missing_positions:
                    raise ValueError(
                        f"Emitter measurements for sector '{sector_name}' must cover head, middle, and tail positions."
                    )

        salinity = payload.get("salinity_parameters")
        if salinity is not None and "crops_by_sector" in salinity:
            crops_by_sector = salinity["crops_by_sector"]
            if not isinstance(crops_by_sector, dict):
                raise ValueError("salinity_parameters.crops_by_sector must be a JSON object.")
            unknown_sectors = sorted(set(crops_by_sector) - designed_names)
            if unknown_sectors:
                raise ValueError(
                    "salinity_parameters.crops_by_sector contains unknown sectors: "
                    + ", ".join(unknown_sectors)
                )

        return cls(data=dict(payload))

    def to_dict(self):
        """Return a shallow copy so callers cannot replace the model envelope."""
        return dict(self.data)
