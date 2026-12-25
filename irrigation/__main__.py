"""Command-line entry point for AgriTech Open irrigation workflows."""

import argparse
import math

from . import calculations as calculation_api
from .calculations.complete_plan_input import CompletePlanInput
import json
import sys
from pathlib import Path

from .calculations import (
    EmitterPressureRange,
    calculate_crop_water_requirements,
    calculate_irrigation_trigger,
    assess_soil_moisture_trigger,
    plan_irrigation_from_measured_soil_moisture,
    calculate_drip_leaching_requirement,
    calculate_filter_capacity_requirement,
    assess_filter_pressure_drop,
    calculate_fao56_et0,
    calculate_dripline_flushing_requirement,
    calculate_filtration_train_head_loss,
    design_drip_irrigation_system,
    plan_daily_irrigation_from_crops,
    plan_daily_irrigation_from_weather,
    plan_daily_irrigation_from_salinity,
    design_irrigation_sectors,
    schedule_irrigation_sectors,
    plan_irrigation_from_soil_water,
    plan_irrigation_from_sensor_layers,
    build_irrigation_calendar,
    build_irrigation_decision_summary,
    compare_soil_water_and_salinity_plans,
    analyze_pipe_diameter_decision,
    build_pipe_diameter_report,
    build_complete_plan_report,
    analyze_branched_pipe_network,
    analyze_branched_network_pump_operation,
    calculate_irrigation_water_quality,
    calculate_crop_specific_drip_leaching_plan,
    map_soil_moisture_assessments_to_sector_decisions,
    assess_drip_wetted_root_zone,
    assess_depth_resolved_wetted_root_zone,
)


_CLI_CALCULATIONS = {
    "predict_emitter_flow_at_pressure": calculation_api.predict_emitter_flow_at_pressure,
    "calculate_fertigation_stock_solution": calculation_api.calculate_fertigation_stock_solution,
    "assess_fertigation_injector_flow": calculation_api.assess_fertigation_injector_flow,
    "calculate_actual_fertigation_concentration": calculation_api.calculate_actual_fertigation_concentration,
    "simulate_reservoir_daily_operation": calculation_api.simulate_reservoir_daily_operation,
    "estimate_reservoir_evaporation": calculation_api.estimate_reservoir_evaporation,
    "calculate_rainwater_harvesting_inflow": calculation_api.calculate_rainwater_harvesting_inflow,
    "calculate_reservoir_volume_from_geometry": calculation_api.calculate_reservoir_volume_from_geometry,
    "estimate_reservoir_seepage_loss": calculation_api.estimate_reservoir_seepage_loss,
    "calculate_rectangular_spillway_flow": calculation_api.calculate_rectangular_spillway_flow,
    "calculate_required_rectangular_spillway_width": calculation_api.calculate_required_rectangular_spillway_width,
    "assess_spillway_capacity": calculation_api.assess_spillway_capacity,
    "estimate_reservoir_sediment_capacity_loss": calculation_api.estimate_reservoir_sediment_capacity_loss,
    "calculate_reservoir_usable_storage": calculation_api.calculate_reservoir_usable_storage,
    "simulate_rainwater_reservoir_supply": calculation_api.simulate_rainwater_reservoir_supply,
    "analyze_reservoir_sediment_accumulation": calculation_api.analyze_reservoir_sediment_accumulation,
    "estimate_reservoir_dredging_cost": calculation_api.estimate_reservoir_dredging_cost,
    "estimate_reservoir_sediment_deposition": calculation_api.estimate_reservoir_sediment_deposition,
    "assess_measured_pump_efficiency": calculation_api.assess_measured_pump_efficiency,
    "analyze_filter_pressure_drop_trend": calculation_api.analyze_filter_pressure_drop_trend,
    "assess_filter_cleaning_effectiveness": calculation_api.assess_filter_cleaning_effectiveness,
    "calculate_filter_backwash_water_demand": calculation_api.calculate_filter_backwash_water_demand,
    "calculate_fertigation_injection_rate": calculation_api.calculate_fertigation_injection_rate,
    "assess_metered_irrigation_event": calculation_api.assess_metered_irrigation_event,
    "assess_metered_irrigation_depth": calculation_api.assess_metered_irrigation_depth,
    "assess_field_irrigation_application": calculation_api.assess_field_irrigation_application,
    "assess_water_meter_accuracy": calculation_api.assess_water_meter_accuracy,
}


def _load_payload(source):
    if source == "-":
        raw = sys.stdin.read()
    else:
        raw = Path(source).read_text(encoding="utf-8")
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc
    if not isinstance(payload, dict):
        raise ValueError("Input JSON must contain an object.")
    return payload


def _run_design(payload):
    required = {
        "sector_parameters",
        "pressure_range",
        "upstream_system_parameters",
        "pump_data",
    }
    missing = sorted(required - set(payload))
    if missing:
        raise ValueError(
            "Missing required input sections: " + ", ".join(missing)
        )

    pressure_data = payload["pressure_range"]
    if not isinstance(pressure_data, dict):
        raise ValueError("pressure_range must be a JSON object.")
    unknown_pressure_fields = set(pressure_data) - {
        "minimum_bar",
        "maximum_bar",
    }
    if unknown_pressure_fields:
        raise ValueError(
            "Unknown pressure_range fields: "
            + ", ".join(sorted(unknown_pressure_fields))
        )

    pressure_range = EmitterPressureRange(**pressure_data)
    return design_drip_irrigation_system(
        sector_parameters=payload["sector_parameters"],
        pressure_range=pressure_range,
        upstream_system_parameters=payload["upstream_system_parameters"],
        pump_data=payload["pump_data"],
        pump_efficiency_percent=payload.get("pump_efficiency_percent"),
        motor_efficiency_percent=payload.get("motor_efficiency_percent"),
        flow_match_tolerance_percent=payload.get(
            "flow_match_tolerance_percent", 5.0
        ),
        suction_parameters=payload.get("suction_parameters"),
    )


def _run_et0(payload):
    if not isinstance(payload, dict):
        raise ValueError("ET0 input JSON must contain an object.")
    return calculate_fao56_et0(**payload)


def _run_sector_design(payload):
    if not isinstance(payload, dict):
        raise ValueError("Sector-design input JSON must contain an object.")
    required = {"sectors", "upstream_system_parameters", "pump_data", "pressure_range"}
    missing = sorted(required - set(payload))
    if missing:
        raise ValueError("Missing required input fields: " + ", ".join(missing))
    allowed = required | {
        "pump_efficiency_percent", "motor_efficiency_percent",
        "flow_match_tolerance_percent", "suction_parameters",
    }
    unknown = set(payload) - allowed
    if unknown:
        raise ValueError("Unknown sector-design fields: " + ", ".join(sorted(unknown)))
    pressure_data = payload["pressure_range"]
    if not isinstance(pressure_data, dict):
        raise ValueError("pressure_range must be a JSON object.")
    pressure = EmitterPressureRange(**pressure_data)
    return design_irrigation_sectors(
        sectors=payload["sectors"],
        upstream_system_parameters=payload["upstream_system_parameters"],
        pump_data=payload["pump_data"],
        pressure_range=pressure,
        pump_efficiency_percent=payload.get("pump_efficiency_percent"),
        motor_efficiency_percent=payload.get("motor_efficiency_percent"),
        flow_match_tolerance_percent=payload.get("flow_match_tolerance_percent", 5.0),
        suction_parameters=payload.get("suction_parameters"),
    )


def _run_schedule(payload):
    if not isinstance(payload, dict):
        raise ValueError("Schedule input JSON must contain an object.")
    required = {"sector_design", "daily_water_requirements_l", "available_runtime_hours_per_day"}
    missing = sorted(required - set(payload))
    if missing:
        raise ValueError("Missing required input fields: " + ", ".join(missing))
    unknown = set(payload) - required
    if unknown:
        raise ValueError("Unknown schedule fields: " + ", ".join(sorted(unknown)))
    return schedule_irrigation_sectors(**payload)


def _run_crop_water(payload):
    if not isinstance(payload, dict):
        raise ValueError("Crop-water input JSON must contain an object.")
    return calculate_crop_water_requirements(**payload)


def _run_soil_water(payload):
    if not isinstance(payload, dict):
        raise ValueError("Soil-water input JSON must contain an object.")
    return calculate_irrigation_trigger(**payload)


def _run_soil_moisture_assessment(payload):
    if not isinstance(payload, dict):
        raise ValueError("Soil-moisture input JSON must contain an object.")
    return assess_soil_moisture_trigger(**payload)


def _run_soil_moisture_plan(payload):
    if not isinstance(payload, dict):
        raise ValueError("Soil-moisture-plan input JSON must contain an object.")
    required = {
        "measured_vwc", "field_capacity_vwc", "wilting_point_vwc",
        "root_depth_m", "depletion_fraction", "irrigated_area_m2",
        "application_efficiency_percent", "sector_flow_lph",
    }
    missing = sorted(required - set(payload))
    if missing:
        raise ValueError("Missing required soil-moisture-plan fields: " + ", ".join(missing))
    allowed = required | {"leaching_fraction"}
    unknown = set(payload) - allowed
    if unknown:
        raise ValueError("Unknown soil-moisture-plan fields: " + ", ".join(sorted(unknown)))
    return plan_irrigation_from_measured_soil_moisture(**payload)


def _run_leaching(payload):
    if not isinstance(payload, dict):
        raise ValueError("Leaching input JSON must contain an object.")
    return calculate_drip_leaching_requirement(**payload)


def _run_filter_capacity(payload):
    if not isinstance(payload, dict):
        raise ValueError("Filter-capacity input JSON must contain an object.")
    return calculate_filter_capacity_requirement(**payload)


def _run_filter_pressure(payload):
    if not isinstance(payload, dict):
        raise ValueError("Filter-pressure input JSON must contain an object.")
    return assess_filter_pressure_drop(**payload)


def _run_filter_loss(payload):
    if not isinstance(payload, dict):
        raise ValueError("Filter-loss input JSON must contain an object.")
    return calculate_filtration_train_head_loss(**payload)


def _run_crop_plan(payload):
    if not isinstance(payload, dict):
        raise ValueError("Crop-plan input JSON must contain an object.")
    required = {
        "sector_design",
        "crops_by_sector",
        "et0_mm_day",
        "available_runtime_hours_per_day",
    }
    missing = sorted(required - set(payload))
    if missing:
        raise ValueError("Missing required input fields: " + ", ".join(missing))
    allowed = required | {"application_efficiency_percent", "effective_rainfall_mm_day"}
    unknown = set(payload) - allowed
    if unknown:
        raise ValueError("Unknown crop-plan fields: " + ", ".join(sorted(unknown)))
    return plan_daily_irrigation_from_crops(**payload)




def _run_salinity_plan(payload):
    if not isinstance(payload, dict):
        raise ValueError("Salinity-plan input JSON must contain an object.")
    required = {
        "sector_design",
        "crops_by_sector",
        "et0_mm_day",
        "irrigation_water_ec_ds_m",
        "available_runtime_hours_per_day",
    }
    missing = sorted(required - set(payload))
    if missing:
        raise ValueError("Missing required salinity-plan fields: " + ", ".join(missing))
    allowed = required | {
        "crop_max_soil_ec_ds_m_by_sector",
        "application_efficiency_percent",
        "effective_rainfall_mm_day",
        "crop_specific_thresholds",
        "target_yield_percent",
    }
    unknown = set(payload) - allowed
    if unknown:
        raise ValueError("Unknown salinity-plan fields: " + ", ".join(sorted(unknown)))
    crop_specific = payload.get("crop_specific_thresholds", False)
    if not isinstance(crop_specific, bool):
        raise ValueError("crop_specific_thresholds must be a boolean.")
    if not crop_specific and "crop_max_soil_ec_ds_m_by_sector" not in payload:
        raise ValueError("Missing required salinity-plan field: crop_max_soil_ec_ds_m_by_sector")
    inputs = dict(payload)
    inputs.setdefault("crop_max_soil_ec_ds_m_by_sector", None)
    return plan_daily_irrigation_from_salinity(**inputs)


def _run_crop_salinity_plan(payload):
    if not isinstance(payload, dict):
        raise ValueError("Crop-salinity input JSON must contain an object.")
    required = {"ecw_ds_m", "crops"}
    missing = sorted(required - set(payload))
    if missing:
        raise ValueError("Missing required crop-salinity fields: " + ", ".join(missing))
    allowed = required | {"target_yield_percent"}
    unknown = set(payload) - allowed
    if unknown:
        raise ValueError("Unknown crop-salinity fields: " + ", ".join(sorted(unknown)))
    return calculate_crop_specific_drip_leaching_plan(**payload)


def _run_water_quality(payload):
    if not isinstance(payload, dict):
        raise ValueError("Water-quality input JSON must contain an object.")
    required = {"ecw_ds_m"}
    missing = sorted(required - set(payload))
    if missing:
        raise ValueError("Missing required water-quality fields: " + ", ".join(missing))
    allowed = required | {"sodium_meq_l", "calcium_meq_l", "magnesium_meq_l", "chloride_meq_l", "boron_mg_l", "irrigation_method"}
    unknown = set(payload) - allowed
    if unknown:
        raise ValueError("Unknown water-quality fields: " + ", ".join(sorted(unknown)))
    return calculate_irrigation_water_quality(**payload)


def _run_weather_plan(payload):
    if not isinstance(payload, dict):
        raise ValueError("Weather-plan input JSON must contain an object.")
    required = {
        "sector_design",
        "crops_by_sector",
        "weather_parameters",
        "available_runtime_hours_per_day",
    }
    missing = sorted(required - set(payload))
    if missing:
        raise ValueError("Missing required input fields: " + ", ".join(missing))
    allowed = required | {"application_efficiency_percent", "effective_rainfall_mm_day"}
    unknown = set(payload) - allowed
    if unknown:
        raise ValueError("Unknown weather-plan fields: " + ", ".join(sorted(unknown)))
    return plan_daily_irrigation_from_weather(**payload)




def _sensor_decisions_from_payload(payload, sensor_plans_by_sector=None):
    explicit = payload.get("sensor_based_sector_decisions")
    assessments = payload.get("soil_moisture_assessments_by_sector")
    if sensor_plans_by_sector is not None:
        if explicit is not None or assessments is not None:
            raise ValueError(
                "Root-zone sensor plans must be the only sensor decision input mode."
            )
        decisions = {}
        for sector_name, plan in sensor_plans_by_sector.items():
            condition = plan["soil_condition"]["status"]
            status = plan["decision"]["status"]
            decisions[sector_name] = (
                "verify_sensor" if status == "verify_sensor"
                else "hold" if condition == "above_field_capacity"
                else "irrigate" if plan["irrigation_plan"]["status"] == "scheduled"
                else "monitor"
            )
        return decisions
    if explicit is not None and assessments is not None:
        raise ValueError(
            "Provide sensor_based_sector_decisions or soil_moisture_assessments_by_sector, not both."
        )
    if assessments is not None:
        return map_soil_moisture_assessments_to_sector_decisions(assessments)
    return explicit


def _run_soil_water_plan(payload):
    if not isinstance(payload, dict):
        raise ValueError("Soil-water-plan input JSON must contain an object.")
    required = {
        "sector_design",
        "soil_water_by_sector",
        "available_runtime_hours_per_day",
        "planning_horizon_days",
    }
    missing = sorted(required - set(payload))
    if missing:
        raise ValueError("Missing required soil-water-plan fields: " + ", ".join(missing))
    optional = {"first_irrigation_day_by_sector", "sensor_based_sector_decisions", "soil_moisture_assessments_by_sector"}
    unknown = set(payload) - required - optional
    if unknown:
        raise ValueError("Unknown soil-water-plan fields: " + ", ".join(sorted(unknown)))
    plan = plan_irrigation_from_soil_water(
        sector_design=payload["sector_design"],
        soil_water_by_sector=payload["soil_water_by_sector"],
        available_runtime_hours_per_day=payload["available_runtime_hours_per_day"],
    )
    calendar = build_irrigation_calendar(
        soil_water_plan=plan,
        planning_horizon_days=payload["planning_horizon_days"],
        available_runtime_hours_per_day=payload["available_runtime_hours_per_day"],
        first_irrigation_day_by_sector=payload.get("first_irrigation_day_by_sector"),
        sensor_based_sector_decisions=_sensor_decisions_from_payload(payload),
    )
    return {
        "soil_water_plan": plan,
        "irrigation_calendar": calendar,
    }


def _run_complete_plan(payload):
    payload = CompletePlanInput.from_mapping(payload).to_dict()

    design_keys = {
        "sectors",
        "upstream_system_parameters",
        "pump_data",
        "pressure_range",
        "pump_efficiency_percent",
        "motor_efficiency_percent",
        "flow_match_tolerance_percent",
        "suction_parameters",
    }
    design_payload = {
        key: value for key, value in payload.items() if key in design_keys
    }
    sector_design = _run_sector_design(design_payload)
    field_emitter_uniformity_by_sector = {}
    for sector_name, samples in payload.get("emitter_flow_measurements_by_sector", {}).items():
        measured_flows_lph = []
        measured_samples = []
        for index, sample in enumerate(samples, start=1):
            measurement = calculation_api.calculate_emitter_flow_from_collected_volume(
                collected_volume_ml=sample["collected_volume_ml"],
                collection_duration_minutes=sample["collection_duration_minutes"],
            )
            flow_lph = measurement["measurement"]["calculated_emitter_flow_lph"]
            measured_flows_lph.append(flow_lph)
            measured_samples.append({
                "sample_number": index,
                "collected_volume_ml": measurement["inputs"]["collected_volume_ml"],
                "collection_duration_minutes": measurement["inputs"]["collection_duration_minutes"],
                "position": sample["position"],
                "lateral_id": sample.get("lateral_id"),
                "measured_flow_lph": flow_lph,
            })
        assessment = calculation_api.assess_emitter_flow_uniformity(
            measured_flows_lph
        )
        assessment["measurements"] = measured_samples
        field_emitter_uniformity_by_sector[sector_name] = assessment

    measured_pump_performance = None
    if "measured_pump_parameters" in payload:
        parameters = payload["measured_pump_parameters"]
        if not isinstance(parameters, dict):
            raise ValueError("measured_pump_parameters must be a JSON object.")
        measured_pump_performance = calculation_api.assess_measured_pump_efficiency(
            **parameters
        )

    filter_pressure_trend = None
    if "filter_pressure_trend_parameters" in payload:
        filter_pressure_trend = calculation_api.analyze_filter_pressure_drop_trend(
            **payload["filter_pressure_trend_parameters"]
        )
    filter_cleaning_assessment = None
    if "filter_cleaning_parameters" in payload:
        filter_cleaning_assessment = calculation_api.assess_filter_cleaning_effectiveness(
            **payload["filter_cleaning_parameters"]
        )
    filter_backwash_demand = None
    if "filter_backwash_parameters" in payload:
        filter_backwash_demand = calculation_api.calculate_filter_backwash_water_demand(
            **payload["filter_backwash_parameters"]
        )
    fertigation_parameters = payload.get("fertigation_parameters", {})
    fertigation_design = None
    if "design" in fertigation_parameters:
        fertigation_design = calculation_api.calculate_fertigation_injection_rate(
            **fertigation_parameters["design"]
        )
    fertigation_injector_assessment = None
    if "injector_calibration" in fertigation_parameters:
        fertigation_injector_assessment = calculation_api.assess_fertigation_injector_flow(
            **fertigation_parameters["injector_calibration"]
        )
    actual_fertigation_assessment = None
    if "actual_delivery" in fertigation_parameters:
        actual_fertigation_assessment = calculation_api.calculate_actual_fertigation_concentration(
            **fertigation_parameters["actual_delivery"]
        )
    metered_irrigation_event = None
    metered_irrigation_depth = None
    metered_parameters = payload.get("metered_irrigation_parameters")
    if metered_parameters is not None:
        metered_irrigation_event = calculation_api.assess_metered_irrigation_event(
            **metered_parameters["event"]
        )
        if "depth" in metered_parameters:
            metered_irrigation_depth = calculation_api.assess_metered_irrigation_depth(
                measured_volume_m3=metered_irrigation_event["meter"]["measured_event_volume_m3"],
                **metered_parameters["depth"]
            )

    soil_moisture_sensor_plans_by_sector = {}
    for sector_name, parameters in payload.get(
        "soil_moisture_sensor_plans_by_sector", {}
    ).items():
        parameters = dict(parameters)
        calibration_spec = parameters.pop("sensor_calibration", None)
        calibrations_by_id = parameters.pop("sensor_calibrations_by_id", None)
        if calibration_spec is not None and calibrations_by_id is not None:
            raise ValueError("Provide sensor_calibration or sensor_calibrations_by_id, not both.")
        if calibration_spec is not None or calibrations_by_id is not None:
            if calibrations_by_id is None:
                calibrations_by_id = {"__sector__": calibration_spec}
                legacy_mode = True
            else:
                legacy_mode = False
            calibration_results = {
                sensor_id: calculation_api.calibrate_soil_moisture_sensor(
                    spec["paired_measurements"]
                )
                for sensor_id, spec in calibrations_by_id.items()
            }
            def _calibrate_readings(readings, label):
                converted = []
                for index, reading in enumerate(readings, start=1):
                    item = dict(reading)
                    sensor_id = item.pop("sensor_id", "__sector__" if legacy_mode else None)
                    if sensor_id not in calibration_results:
                        raise ValueError(
                            f"Sector '{sector_name}' {label} sensor reading {index} "
                            f"has no calibration for sensor_id '{sensor_id}'."
                        )
                    try:
                        item["measured_vwc"] = calculation_api.apply_soil_moisture_sensor_calibration(
                            item.pop("raw_sensor_reading"), calibration_results[sensor_id]
                        )
                    except (KeyError, TypeError, ValueError) as exc:
                        raise ValueError(
                            f"Sector '{sector_name}' {label} sensor '{sensor_id}' reading {index}: {exc}"
                        ) from exc
                    converted.append(item)
                return converted
            parameters["sensor_readings"] = _calibrate_readings(
                parameters["sensor_readings"], "depth"
            )
            if "spatial_sensor_readings" in parameters:
                parameters["spatial_sensor_readings"] = _calibrate_readings(
                    parameters["spatial_sensor_readings"], "spatial"
                )
        soil_moisture_sensor_plans_by_sector[sector_name] = (
            plan_irrigation_from_sensor_layers(**parameters)
        )
        if calibration_spec is not None or calibrations_by_id is not None:
            review_reasons = []
            for sensor_id, calibration_result in calibration_results.items():
                fit = calibration_result["fit"]
                if fit.get("r_squared") is None:
                    review_reasons.append(
                        f"Sensor '{sensor_id}' calibration has no defined R-squared statistic."
                    )
                elif fit["r_squared"] <= 0:
                    review_reasons.append(
                        f"Sensor '{sensor_id}' calibration has zero or negative R-squared, "
                        "so raw sensor readings do not explain variation in reference VWC."
                    )
                if fit.get("predictions_outside_physical_vwc_range_count", 0) > 0:
                    review_reasons.append(
                        f"Sensor '{sensor_id}' calibration predicts VWC outside 0..1 at reference samples."
                    )
            calibration_review_required = bool(review_reasons)
            plan = soil_moisture_sensor_plans_by_sector[sector_name]
            plan["sensor_calibration_assessment"] = {
                "status": "review_required" if calibration_review_required else "applied",
                "scope": "sector" if legacy_mode else "individual_sensors",
                "sensors": {
                    sensor_id: {
                        "fit": result["fit"],
                        "equation": result["equation"],
                        "limitations": result["limitations"],
                    }
                    for sensor_id, result in calibration_results.items()
                },
                "review_reasons": review_reasons,
                "note": (
                    "One calibration was applied to all readings in this sector."
                    if legacy_mode else
                    "Each sensor reading was calibrated with the curve assigned to its sensor_id."
                ),
            }
            if calibration_review_required:
                reason = (
                    "Calibration quality requires review before using sensor readings "
                    "for a sector irrigation decision. " + " ".join(review_reasons)
                )
                plan["decision"]["status"] = "verify_sensor"
                plan["decision"]["recommendation"] = "review_sensor_calibration_before_irrigation"
                plan["decision"]["reason"] = reason
                irrigation_plan = plan["irrigation_plan"]
                candidate_fields = (
                    "net_refill_depth_mm", "intentional_leaching_depth_mm",
                    "root_zone_infiltration_depth_mm", "gross_application_depth_mm",
                    "net_refill_volume_l", "root_zone_infiltration_volume_l",
                    "gross_application_volume_l", "estimated_runtime_hours",
                    "estimated_runtime_minutes",
                )
                if irrigation_plan.get("status") == "scheduled":
                    irrigation_plan["deferred_candidate"] = {
                        key: irrigation_plan[key]
                        for key in candidate_fields if key in irrigation_plan
                    }
                for key in candidate_fields:
                    if key in irrigation_plan:
                        irrigation_plan[key] = 0.0
                irrigation_plan["status"] = "requires_sensor_verification"
                irrigation_plan["recommendation"] = "review_sensor_calibration_before_irrigation"
                irrigation_plan["review_reason"] = reason

    soil_water_plan = plan_irrigation_from_soil_water(
        sector_design=sector_design,
        soil_water_by_sector=payload["soil_water_by_sector"],
        available_runtime_hours_per_day=payload["available_runtime_hours_per_day"],
    )
    irrigation_calendar = build_irrigation_calendar(
        soil_water_plan=soil_water_plan,
        planning_horizon_days=payload["planning_horizon_days"],
        available_runtime_hours_per_day=payload["available_runtime_hours_per_day"],
        first_irrigation_day_by_sector=payload.get("first_irrigation_day_by_sector"),
        sensor_based_sector_decisions=_sensor_decisions_from_payload(
            payload,
            sensor_plans_by_sector=(
                soil_moisture_sensor_plans_by_sector
                if "soil_moisture_sensor_plans_by_sector" in payload
                else None
            ),
        ),
    )
    decision_summary = build_irrigation_decision_summary(
        sector_design=sector_design,
        soil_water_plan=soil_water_plan,
        irrigation_calendar=irrigation_calendar,
    )

    drip_wetted_root_zone_assessment = None
    if "drip_wetted_root_zone_parameters" in payload:
        wetted_parameters = payload["drip_wetted_root_zone_parameters"]
        if not isinstance(wetted_parameters, dict):
            raise ValueError("drip_wetted_root_zone_parameters must be a JSON object.")
        wetted_required = {
            "total_represented_field_area_m2",
            "wetted_fraction",
            "effective_wetted_root_zone_volume_m3",
            "sensor_readings",
            "field_capacity_vwc",
            "wilting_point_vwc",
        }
        missing_wetted = sorted(wetted_required - set(wetted_parameters))
        if missing_wetted:
            raise ValueError(
                "Missing required drip_wetted_root_zone_parameters fields: "
                + ", ".join(missing_wetted)
            )
        unknown_wetted = set(wetted_parameters) - wetted_required
        if unknown_wetted:
            raise ValueError(
                "Unknown drip_wetted_root_zone_parameters fields: "
                + ", ".join(sorted(unknown_wetted))
            )
        drip_wetted_root_zone_assessment = assess_drip_wetted_root_zone(
            **wetted_parameters
        )
        geometry = drip_wetted_root_zone_assessment["geometry"]
        spatial = drip_wetted_root_zone_assessment["spatial_sensor_assessment"]
        decision_summary["drip_wetted_root_zone_assessment"] = {
            "status": "diagnostic_only",
            "irrigation_decision": "not_assessed",
            "estimated_wetted_ground_area_m2": geometry[
                "estimated_wetted_ground_area_m2"
            ],
            "effective_wetted_root_zone_volume_m3": geometry[
                "effective_wetted_root_zone_volume_m3"
            ],
            "implied_mean_wetted_root_zone_depth_m": geometry[
                "implied_mean_wetted_root_zone_depth_m"
            ],
            "average_condition": spatial["average_condition"],
            "has_local_wet_zone": spatial["has_local_wet_zone"],
            "has_local_dry_zone": spatial["has_local_dry_zone"],
            "spatial_review_required": spatial["spatial_review_required"],
        }

    depth_resolved_wetted_root_zone_assessment = None
    if "depth_resolved_wetted_root_zone_parameters" in payload:
        depth_parameters = payload["depth_resolved_wetted_root_zone_parameters"]
        if not isinstance(depth_parameters, dict):
            raise ValueError(
                "depth_resolved_wetted_root_zone_parameters must be a JSON object."
            )
        depth_required = {
            "sensor_readings",
            "effective_wetted_root_zone_volume_m3",
            "field_capacity_vwc",
            "wilting_point_vwc",
        }
        missing_depth = sorted(depth_required - set(depth_parameters))
        if missing_depth:
            raise ValueError(
                "Missing required depth_resolved_wetted_root_zone_parameters fields: "
                + ", ".join(missing_depth)
            )
        unknown_depth = set(depth_parameters) - depth_required
        if unknown_depth:
            raise ValueError(
                "Unknown depth_resolved_wetted_root_zone_parameters fields: "
                + ", ".join(sorted(unknown_depth))
            )
        depth_resolved_wetted_root_zone_assessment = (
            assess_depth_resolved_wetted_root_zone(**depth_parameters)
        )
        depth_assessment = depth_resolved_wetted_root_zone_assessment["assessment"]
        decision_summary["depth_resolved_wetted_root_zone_assessment"] = {
            "status": depth_assessment["status"],
            "irrigation_decision": depth_assessment["irrigation_decision"],
            "wetting_front_depth_estimated": depth_assessment[
                "wetting_front_depth_estimated"
            ],
            "spatial_or_depth_review_required": depth_assessment[
                "spatial_or_depth_review_required"
            ],
            "depth_band_count": len(
                depth_resolved_wetted_root_zone_assessment["depth_bands"]
            ),
        }

    salinity_plan = None
    if "salinity_parameters" in payload:
        salinity_parameters = payload["salinity_parameters"]
        if not isinstance(salinity_parameters, dict):
            raise ValueError("salinity_parameters must be a JSON object.")
        salinity_required = {
            "crops_by_sector",
            "et0_mm_day",
            "irrigation_water_ec_ds_m",
        }
        missing_salinity = sorted(salinity_required - set(salinity_parameters))
        if missing_salinity:
            raise ValueError(
                "Missing required salinity_parameters fields: "
                + ", ".join(missing_salinity)
            )
        salinity_allowed = salinity_required | {
            "crop_max_soil_ec_ds_m_by_sector",
            "application_efficiency_percent",
            "effective_rainfall_mm_day",
            "crop_specific_thresholds",
            "target_yield_percent",
        }
        unknown_salinity = set(salinity_parameters) - salinity_allowed
        if unknown_salinity:
            raise ValueError(
                "Unknown salinity_parameters fields: "
                + ", ".join(sorted(unknown_salinity))
            )
        crop_specific = salinity_parameters.get("crop_specific_thresholds", False)
        if not isinstance(crop_specific, bool):
            raise ValueError(
                "salinity_parameters.crop_specific_thresholds must be a boolean."
            )
        if (
            not crop_specific
            and "crop_max_soil_ec_ds_m_by_sector" not in salinity_parameters
        ):
            raise ValueError(
                "Missing required salinity_parameters field: "
                "crop_max_soil_ec_ds_m_by_sector"
            )
        salinity_inputs = dict(salinity_parameters)
        salinity_inputs.setdefault("crop_max_soil_ec_ds_m_by_sector", None)
        salinity_plan = plan_daily_irrigation_from_salinity(
            sector_design=sector_design,
            available_runtime_hours_per_day=payload[
                "available_runtime_hours_per_day"
            ],
            **salinity_inputs,
        )

        # Salinity demand is a separate screening calculation, not an
        # independent authorization to irrigate. Propagate the same sensor
        # gate used by the operational calendar to every salinity sector.
        salinity_sensor_decisions = _sensor_decisions_from_payload(
            payload,
            sensor_plans_by_sector=(
                soil_moisture_sensor_plans_by_sector
                if "soil_moisture_sensor_plans_by_sector" in payload
                else None
            ),
        ) or {}
        salinity_gate_counts = {
            "withheld_sensor_verification": 0,
            "withheld_drainage_review": 0,
            "monitoring_required": 0,
            "no_sensor_block": 0,
            "sensor_data_not_supplied": 0,
        }
        salinity_sector_rows = salinity_plan.get("schedule", {}).get("sectors", [])
        for salinity_sector in salinity_sector_rows:
            sector_name = salinity_sector.get("name")
            sensor_decision = salinity_sensor_decisions.get(sector_name)
            if sensor_decision is None:
                gate_status = "sensor_data_not_supplied"
            elif sensor_decision == "verify_sensor":
                gate_status = "withheld_sensor_verification"
            elif sensor_decision == "hold":
                gate_status = "withheld_drainage_review"
            elif sensor_decision == "monitor":
                gate_status = "monitoring_required"
            else:
                gate_status = "no_sensor_block"
            salinity_gate_counts[gate_status] += 1
            salinity_sector["sensor_decision"] = (
                sensor_decision if sensor_decision is not None else "not_supplied"
            )
            salinity_sector["sensor_gate_status"] = gate_status
            salinity_sector["execution_scope"] = (
                "screening_estimate_only_not_irrigation_calendar"
            )

        salinity_gate_requires_review = any(
            salinity_gate_counts[key] > 0
            for key in (
                "withheld_sensor_verification",
                "withheld_drainage_review",
                "monitoring_required",
            )
        )
        salinity_plan["sensor_gate_assessment"] = {
            "status": (
                "sensor_review_required"
                if salinity_gate_requires_review
                else "sensor_data_not_supplied"
                if salinity_gate_counts["sensor_data_not_supplied"] > 0
                else "no_sensor_block_detected"
            ),
            "execution_scope": "screening_estimate_only_not_irrigation_calendar",
            "sector_counts": salinity_gate_counts,
            "note": (
                "Salinity-adjusted volumes remain theoretical screening estimates. "
                "Sensor verification, drainage holds, and monitoring decisions do "
                "not authorize irrigation or salt leaching."
            ),
        }

        salinity_schedule = salinity_plan["schedule"]["summary"]
        salinity_fits = salinity_schedule["fits_available_runtime"]
        decision_summary["salinity_irrigation_assessment"] = {
            "status": "fits_available_runtime" if salinity_fits else "exceeds_available_runtime",
            "fits_available_runtime": salinity_fits,
            "total_daily_water_requirement_l": salinity_schedule[
                "total_daily_water_requirement_l"
            ],
            "total_runtime_hours": salinity_schedule["total_runtime_hours"],
            "available_runtime_hours_per_day": salinity_schedule[
                "available_runtime_hours_per_day"
            ],
            "crop_specific_thresholds": salinity_plan[
                "crop_specific_thresholds"
            ],
            "sensor_gate_assessment": salinity_plan["sensor_gate_assessment"],
        }
        if salinity_gate_requires_review:
            decision_summary.setdefault("warnings", []).append(
                "Salinity-adjusted volumes are screening estimates only. "
                "Sensor verification, drainage holds, or monitoring decisions "
                "must be resolved before field irrigation or salt leaching."
            )
        if not salinity_fits:
            decision_summary.setdefault("warnings", []).append(
                "Salinity-adjusted daily irrigation demand exceeds available runtime."
            )
        soil_sectors_have_detail = all(
            isinstance(item, dict)
            and isinstance(item.get("soil_water_trigger"), dict)
            and isinstance(item["soil_water_trigger"].get("irrigation"), dict)
            for item in soil_water_plan.get("sectors", [])
        )
        salinity_sectors_have_detail = bool(
            salinity_plan.get("schedule", {}).get("sectors")
        )
        if soil_sectors_have_detail and salinity_sectors_have_detail:
            reconciliation = compare_soil_water_and_salinity_plans(
                soil_water_plan=soil_water_plan,
                salinity_plan=salinity_plan,
            )
            decision_summary["soil_water_salinity_reconciliation"] = {
                "status": "assessed",
                "summary": reconciliation["summary"],
                "relative_tolerance_percent": reconciliation[
                    "relative_tolerance_percent"
                ],
            }
        else:
            reconciliation = {
                "method": "independent_soil_water_and_salinity_plan_reconciliation",
                "status": "not_assessed_missing_sector_detail",
                "sectors": [],
                "summary": {
                    "sector_count": 0,
                    "salinity_daily_demand_higher_count": 0,
                    "salinity_daily_demand_lower_count": 0,
                    "within_relative_tolerance_count": 0,
                    "not_comparable_count": 0,
                },
                "interpretation": [
                    "Sector-level soil-water trigger or salinity schedule details were unavailable, so no comparison was calculated."
                ],
            }
            decision_summary["soil_water_salinity_reconciliation"] = {
                "status": reconciliation["status"],
                "summary": reconciliation["summary"],
            }

    water_quality_assessment = None
    if "water_quality_parameters" in payload:
        water_quality_parameters = payload["water_quality_parameters"]
        if not isinstance(water_quality_parameters, dict):
            raise ValueError("water_quality_parameters must be a JSON object.")
        water_quality_required = {"ecw_ds_m"}
        missing_water_quality = sorted(water_quality_required - set(water_quality_parameters))
        if missing_water_quality:
            raise ValueError(
                "Missing required water_quality_parameters fields: "
                + ", ".join(missing_water_quality)
            )
        water_quality_allowed = water_quality_required | {
            "sodium_meq_l",
            "calcium_meq_l",
            "magnesium_meq_l",
            "chloride_meq_l",
            "boron_mg_l",
            "irrigation_method",
        }
        unknown_water_quality = set(water_quality_parameters) - water_quality_allowed
        if unknown_water_quality:
            raise ValueError(
                "Unknown water_quality_parameters fields: "
                + ", ".join(sorted(unknown_water_quality))
            )
        water_quality_inputs = dict(water_quality_parameters)
        # complete-plan describes a drip system, so do not apply surface or
        # sprinkler infiltration/toxicity thresholds by default.
        water_quality_inputs.setdefault("irrigation_method", "drip")
        water_quality_assessment = calculate_irrigation_water_quality(
            **water_quality_inputs
        )
        if "salinity_parameters" in payload:
            salinity_ecw = payload["salinity_parameters"]["irrigation_water_ec_ds_m"]
            quality_ecw = water_quality_assessment["ecw_ds_m_at_25_c"]
            if not math.isclose(float(salinity_ecw), quality_ecw, rel_tol=1e-9, abs_tol=1e-12):
                raise ValueError(
                    "water_quality_parameters.ecw_ds_m must match "
                    "salinity_parameters.irrigation_water_ec_ds_m."
                )
        decision_summary["water_quality_assessment"] = {
            "salinity_restriction": water_quality_assessment["salinity_restriction"],
            "sar": water_quality_assessment["sar"],
            "infiltration_restriction": water_quality_assessment["infiltration_restriction"],
            "infiltration_assessment_basis": water_quality_assessment[
                "infiltration_assessment_basis"
            ],
            "specific_ion_toxicity": water_quality_assessment["specific_ion_toxicity"],
        }
        if water_quality_assessment["salinity_restriction"] != "none":
            decision_summary.setdefault("warnings", []).append(
                "Irrigation-water ECw has a salinity restriction under the general FAO screening."
            )
        if water_quality_assessment["sar"] is None:
            decision_summary.setdefault("warnings", []).append(
                "Water infiltration hazard was not assessed because complete sodium, calcium, and magnesium data were not supplied."
            )

    salt_load_assessment = None
    if "salt_load_parameters" in payload:
        parameters = payload["salt_load_parameters"]
        if not isinstance(parameters, dict):
            raise ValueError("salt_load_parameters must be a JSON object.")
        allowed = {"total_dissolved_solids_mg_l", "irrigation_volume_m3", "irrigated_area_m2"}
        unknown = set(parameters) - allowed
        if unknown:
            raise ValueError("Unknown salt_load_parameters fields: " + ", ".join(sorted(unknown)))
        required = {"total_dissolved_solids_mg_l", "irrigation_volume_m3"}
        missing = sorted(required - set(parameters))
        if missing:
            salt_load_assessment = {
                "status": "not_assessed_missing_required_measurements",
                "missing_measurements": missing,
                "measurement_basis": "measured_TDS_and_irrigation_volume_required",
            }
        else:
            salt_load_assessment = {
                "status": "assessed",
                "measurement_basis": "measured_TDS_and_irrigation_volume",
                **calculation_api.calculate_irrigation_salt_load(**parameters),
            }

    salt_balance_assessment = None
    if "salt_balance_parameters" in payload:
        parameters = payload["salt_balance_parameters"]
        if not isinstance(parameters, dict):
            raise ValueError("salt_balance_parameters must be a JSON object.")
        allowed = {
            "irrigation_tds_mg_l", "irrigation_volume_m3",
            "drainage_tds_mg_l", "drainage_volume_m3",
            "irrigated_area_m2", "balance_tolerance_kg",
            "irrigation_measurement_context", "drainage_measurement_context",
        }
        unknown = set(parameters) - allowed
        if unknown:
            raise ValueError("Unknown salt_balance_parameters fields: " + ", ".join(sorted(unknown)))
        required = {
            "irrigation_tds_mg_l", "irrigation_volume_m3",
            "drainage_tds_mg_l", "drainage_volume_m3",
        }
        missing = sorted(required - set(parameters))
        if missing:
            salt_balance_assessment = {
                "status": "not_assessed_missing_required_measurements",
                "missing_measurements": missing,
                "measurement_basis": "paired_measured_irrigation_and_drainage_TDS_and_volumes_required",
            }
        else:
            context_supplied = "irrigation_measurement_context" in parameters
            salt_balance_assessment = {
                "status": "assessed",
                "measurement_basis": "paired_measured_irrigation_and_drainage_TDS_and_volumes",
                "measurement_context_status": (
                    "verified_matching_period_and_field_boundary"
                    if context_supplied
                    else "not_provided_user_attestation_required"
                ),
                **calculation_api.calculate_irrigation_salt_balance(**{
                    key: value for key, value in parameters.items()
                    if key not in {
                        "irrigation_measurement_context",
                        "drainage_measurement_context",
                    }
                }),
            }
            if context_supplied:
                salt_balance_assessment["measurement_context"] = {
                    "irrigation": parameters["irrigation_measurement_context"],
                    "drainage": parameters["drainage_measurement_context"],
                }

    leaching_requirement_assessment = None
    if "leaching_parameters" in payload:
        parameters = payload["leaching_parameters"]
        if not isinstance(parameters, dict):
            raise ValueError("leaching_parameters must be a JSON object.")
        allowed = {
            "irrigation_water_ec_ds_m",
            "crop_max_soil_ec_ds_m",
            "net_irrigation_depth_mm",
            "irrigated_area_m2",
            "application_efficiency_percent",
            "sector_flow_lph",
        }
        unknown = set(parameters) - allowed
        if unknown:
            raise ValueError(
                "Unknown leaching_parameters fields: "
                + ", ".join(sorted(unknown))
            )
        missing = sorted(allowed - set(parameters))
        if missing:
            leaching_requirement_assessment = {
                "status": "not_assessed_missing_required_inputs",
                "missing_inputs": missing,
                "execution_scope": "screening_only_not_irrigation_calendar",
            }
        else:
            leaching_ecw = parameters["irrigation_water_ec_ds_m"]
            if "salinity_parameters" in payload:
                salinity_ecw = payload["salinity_parameters"]["irrigation_water_ec_ds_m"]
                if not math.isclose(float(leaching_ecw), float(salinity_ecw), rel_tol=1e-9, abs_tol=1e-12):
                    raise ValueError(
                        "leaching_parameters.irrigation_water_ec_ds_m must match "
                        "salinity_parameters.irrigation_water_ec_ds_m."
                    )
            if "water_quality_parameters" in payload:
                quality_ecw = water_quality_assessment["ecw_ds_m_at_25_c"]
                if not math.isclose(float(leaching_ecw), quality_ecw, rel_tol=1e-9, abs_tol=1e-12):
                    raise ValueError(
                        "leaching_parameters.irrigation_water_ec_ds_m must match "
                        "water_quality_parameters.ecw_ds_m."
                    )
            leaching_requirement_assessment = {
                "status": "assessed",
                "execution_scope": "screening_only_not_irrigation_calendar",
                "measured_drainage_required_for_field_balance": True,
                **calculate_drip_leaching_requirement(**parameters),
            }

    network_pump_analysis = None
    if "network_pump_parameters" in payload:
        network_pump_parameters = payload["network_pump_parameters"]
        if not isinstance(network_pump_parameters, dict):
            raise ValueError("network_pump_parameters must be a JSON object.")
        network_pump_parameters = dict(network_pump_parameters)
        sector_name = network_pump_parameters.pop("sector_name", None)
        designed_sectors = {
            item["name"]: item
            for item in sector_design.get("sectors", [])
            if isinstance(item, dict) and isinstance(item.get("name"), str)
        }
        if sector_name is not None and sector_name not in designed_sectors:
            raise ValueError(
                f"network_pump_parameters.sector_name '{sector_name}' does not match a designed sector."
            )
        supplied_requirements = (
            network_pump_parameters.get("network_parameters", {}).get(
                "sector_pressure_requirements", []
            )
            if isinstance(network_pump_parameters.get("network_parameters"), dict)
            else []
        )
        supplied_requirement_names = {
            item.get("name") for item in supplied_requirements
            if isinstance(item, dict)
        }
        if (
            sector_name is None
            and len(designed_sectors) > 1
            and not set(designed_sectors).issubset(supplied_requirement_names)
        ):
            raise ValueError(
                "network_pump_parameters.sector_name is required when multiple designed sectors "
                "are not all mapped by sector_pressure_requirements."
            )

        shared_pump_fields = (
            "pump_data",
            "pump_efficiency_percent",
            "motor_efficiency_percent",
            "suction_parameters",
        )
        for field in shared_pump_fields:
            if field in network_pump_parameters and network_pump_parameters[field] != payload.get(field):
                raise ValueError(
                    f"network_pump_parameters.{field} must match the top-level complete-plan value."
                )
            if field in payload:
                network_pump_parameters[field] = payload[field]
            elif field in network_pump_parameters:
                network_pump_parameters.pop(field)

        network_pump_analysis = analyze_branched_network_pump_operation(
            **network_pump_parameters
        )
        operating_hydraulics = network_pump_analysis["operating_point_hydraulics"]
        operating_network = operating_hydraulics.get("network_analysis", {})
        if not isinstance(operating_network, dict):
            operating_network = {}
        operating_nodes = {
            item["node_id"]: item
            for item in operating_network.get("nodes", [])
            if isinstance(item, dict) and isinstance(item.get("node_id"), str)
        }
        supplied_sectors = {
            item["name"]: item
            for item in operating_network.get("sector_supply_assessment", {}).get("sectors", [])
            if isinstance(item, dict) and isinstance(item.get("name"), str)
        }
        flow_tolerance_percent = payload.get("flow_match_tolerance_percent", 5.0)
        sector_inputs_by_name = {
            item["name"]: item["sector_parameters"]
            for item in payload["sectors"]
        }
        sector_pressure_range = EmitterPressureRange(**payload["pressure_range"])
        sector_duty_assessments = []
        for designed_name, designed_item in designed_sectors.items():
            duty = designed_item["analysis"]["design_duty"]
            if sector_name is not None and designed_name != sector_name:
                sector_duty_assessments.append({
                    "sector_name": designed_name,
                    "status": "not_assessed",
                    "reason": "A different sector was selected for this pump assessment.",
                    "design_flow_lph": duty["sector_design_flow_lph"],
                    "operating_flow_lph": None,
                    "flow_difference_percent": None,
                    "pressure_compliant": None,
                })
                continue
            supply = supplied_sectors.get(designed_name)
            node = operating_nodes.get(supply.get("node_id")) if supply else None
            if supply is None or node is None:
                sector_duty_assessments.append({
                    "sector_name": designed_name,
                    "status": "not_assessed",
                    "reason": "No matching network sector pressure requirement and node flow were supplied.",
                    "design_flow_lph": duty["sector_design_flow_lph"],
                    "operating_flow_lph": None,
                    "flow_difference_percent": None,
                    "pressure_compliant": None,
                })
                continue

            design_flow_lph = duty["sector_design_flow_lph"]
            operating_sector_flow_lph = node["downstream_demand_lph"]
            available_pressure_bar = supply["available_pressure_bar"]
            sector_parameters = dict(sector_inputs_by_name[designed_name])
            design_inlet_pressure_bar = sector_parameters["inlet_pressure_bar"]
            sector_parameters["inlet_pressure_bar"] = available_pressure_bar
            try:
                operating_sector_analysis = calculation_api.analyze_irrigation_sector(
                    **sector_parameters,
                    pressure_range=sector_pressure_range,
                )
            except (TypeError, ValueError) as exc:
                sector_duty_assessments.append({
                    "sector_name": designed_name,
                    "status": "failed",
                    "reason": (
                        "Sector hydraulics could not be evaluated at the available "
                        f"inlet pressure: {exc}"
                    ),
                    "design_flow_lph": design_flow_lph,
                    "operating_flow_lph": operating_sector_flow_lph,
                    "available_pressure_bar": available_pressure_bar,
                    "design_inlet_pressure_bar": design_inlet_pressure_bar,
                    "pressure_compliant": False,
                })
                continue

            actual_sector_flow_lph = operating_sector_analysis["total_flow_lph"]
            flow_difference_percent = (
                abs(operating_sector_flow_lph - actual_sector_flow_lph)
                / actual_sector_flow_lph
                * 100.0
            )
            design_flow_difference_percent = (
                abs(operating_sector_flow_lph - design_flow_lph)
                / design_flow_lph
                * 100.0
            )
            flow_match = flow_difference_percent <= flow_tolerance_percent
            pressure_minimum_bar = sector_pressure_range.minimum_bar
            pressure_maximum_bar = sector_pressure_range.maximum_bar
            minimum_emitter_pressure_bar = operating_sector_analysis[
                "minimum_emitter_pressure_bar"
            ]
            maximum_emitter_pressure_bar = operating_sector_analysis[
                "maximum_emitter_pressure_bar"
            ]
            pressure_margin_bar = min(
                minimum_emitter_pressure_bar - pressure_minimum_bar,
                pressure_maximum_bar - maximum_emitter_pressure_bar,
            )
            pressure_compliant = operating_sector_analysis[
                "all_emitters_within_range"
            ]
            status = (
                "failed" if not flow_match or not pressure_compliant
                else "passed"
            )
            sector_duty_assessments.append({
                "sector_name": designed_name,
                "status": status,
                "design_flow_lph": design_flow_lph,
                "actual_sector_flow_lph": actual_sector_flow_lph,
                "operating_flow_lph": operating_sector_flow_lph,
                "flow_difference_percent": flow_difference_percent,
                "design_flow_difference_percent": design_flow_difference_percent,
                "flow_tolerance_percent": flow_tolerance_percent,
                "flow_matches_design": (
                    design_flow_difference_percent <= flow_tolerance_percent
                ),
                "flow_matches_actual_sector_demand": flow_match,
                "node_id": supply["node_id"],
                "available_pressure_bar": available_pressure_bar,
                "design_inlet_pressure_bar": design_inlet_pressure_bar,
                "minimum_required_pressure_bar": pressure_minimum_bar,
                "maximum_allowed_pressure_bar": pressure_maximum_bar,
                "minimum_emitter_pressure_bar": minimum_emitter_pressure_bar,
                "maximum_emitter_pressure_bar": maximum_emitter_pressure_bar,
                "network_declared_minimum_pressure_bar": supply["minimum_required_pressure_bar"],
                "pressure_margin_bar": pressure_margin_bar,
                "pressure_compliant": pressure_compliant,
            })

        assessed_sector_statuses = [
            item["status"] for item in sector_duty_assessments
        ]
        sector_duty_status = (
            "failed" if "failed" in assessed_sector_statuses
            else "not_assessed" if not assessed_sector_statuses or "not_assessed" in assessed_sector_statuses
            else "passed"
        )
        network_assessment = network_pump_analysis["operating_point_assessment"]
        legacy_sector_name = (
            sector_name
            if len(designed_sectors) == 1
            else None
        ) or (
            next(iter(designed_sectors))
            if len(designed_sectors) == 1
            and next(iter(designed_sectors)) in supplied_sectors
            else None
        )
        if legacy_sector_name is not None:
            legacy_duty = designed_sectors[legacy_sector_name]["analysis"]["design_duty"]
            operating_flow_m3_s = operating_hydraulics["flow_m3_s"]
            legacy_design_flow_m3_s = legacy_duty["sector_design_flow_m3_s"]
            legacy_flow_difference_percent = (
                abs(operating_flow_m3_s - legacy_design_flow_m3_s)
                / legacy_design_flow_m3_s * 100.0
            )
            legacy_flow_match = legacy_flow_difference_percent <= flow_tolerance_percent
            legacy_flow_check = {
                "status": "passed" if legacy_flow_match else "failed",
                "sector_name": sector_name or legacy_sector_name,
                "sector_design_flow_m3_s": legacy_design_flow_m3_s,
                "network_pump_operating_flow_m3_s": operating_flow_m3_s,
                "flow_difference_percent": legacy_flow_difference_percent,
                "tolerance_percent": flow_tolerance_percent,
            }
            network_assessment["checks"]["selected_sector_flow_match"] = legacy_flow_check
            network_pump_analysis["sector_design_flow_assessment"] = legacy_flow_check
        network_assessment["checks"]["sector_design_duties"] = {
            "status": sector_duty_status,
            "assessed_sector_count": sum(
                item["status"] != "not_assessed" for item in sector_duty_assessments
            ),
            "total_sector_count": len(designed_sectors),
            "failed_sector_names": [
                item["sector_name"] for item in sector_duty_assessments
                if item["status"] == "failed"
            ],
            "not_assessed_sector_names": [
                item["sector_name"] for item in sector_duty_assessments
                if item["status"] == "not_assessed"
            ],
            "sectors": sector_duty_assessments,
        }
        network_assessment["failed_checks"] = [
            name for name, item in network_assessment["checks"].items()
            if item["status"] == "failed"
        ]
        network_assessment["not_assessed_checks"] = [
            name for name, item in network_assessment["checks"].items()
            if item["status"] == "not_assessed"
        ]
        network_assessment["insufficient_data_checks"] = [
            name for name, item in network_assessment["checks"].items()
            if item["status"] == "insufficient_data"
        ]
        network_assessment["status"] = (
            "failed" if network_assessment["failed_checks"]
            else "partially_assessed" if (
                network_assessment["not_assessed_checks"]
                or network_assessment["insufficient_data_checks"]
            )
            else "passed"
        )
        network_pump_analysis["sector_design_flow_assessments"] = sector_duty_assessments
        if len(sector_duty_assessments) == 1:
            network_pump_analysis["sector_design_flow_assessment"] = sector_duty_assessments[0]
        decision_summary["network_pump_assessment"] = {
            "status": network_assessment["status"],
            "checks": network_assessment["checks"],
            "failed_checks": network_assessment["failed_checks"],
            "not_assessed_checks": network_assessment["not_assessed_checks"],
            "sector_design_flow_assessments": sector_duty_assessments,
            "sector_name": legacy_sector_name,
            "sector_design_flow_assessment": network_pump_analysis.get(
                "sector_design_flow_assessment"
            ),
            "flow_difference_percent": (
                network_pump_analysis.get("sector_design_flow_assessment", {}).get(
                    "flow_difference_percent"
                )
                if isinstance(network_pump_analysis.get("sector_design_flow_assessment"), dict)
                else None
            ),
            "sector_design_flow_m3_s": (
                network_pump_analysis.get("sector_design_flow_assessment", {}).get(
                    "sector_design_flow_m3_s"
                )
                if isinstance(network_pump_analysis.get("sector_design_flow_assessment"), dict)
                else None
            ),
            "network_analysis": operating_network,
            "operating_flow_m3_s": operating_hydraulics["flow_m3_s"],
            "operating_head_m": operating_hydraulics["pump_head_m"],
            "npsh_analysis": network_pump_analysis["npsh_analysis"],
        }
        network_status = network_assessment["status"]
        current_status = decision_summary.get("overall_hydraulic_status")
        if network_status == "failed" or current_status == "failed":
            decision_summary["overall_hydraulic_status"] = "failed"
        elif network_status == "partially_assessed" or current_status == "partially_assessed":
            decision_summary["overall_hydraulic_status"] = "partially_assessed"
        elif network_status == "passed" and current_status == "passed":
            decision_summary["overall_hydraulic_status"] = "passed"
        if network_status == "failed":
            decision_summary.setdefault("warnings", []).append(
                "Branched network or pump operating-point assessment failed."
            )
        elif network_status == "partially_assessed":
            decision_summary.setdefault("warnings", []).append(
                "Branched network or sector pump compatibility is partially assessed; review unassessed sectors and checks."
            )
    water_meter_accuracy_assessment = None
    if "water_meter_accuracy_parameters" in payload:
        water_meter_accuracy_assessment = calculation_api.assess_water_meter_accuracy(
            **payload["water_meter_accuracy_parameters"]
        )

    field_irrigation_application = None
    field_application_parameters = payload.get("field_irrigation_application_parameters")
    if field_application_parameters is not None:
        applied_volume = field_application_parameters.get("applied_volume_m3")
        if applied_volume is None:
            applied_volume = metered_irrigation_event["meter"]["measured_event_volume_m3"]
        field_irrigation_application = calculation_api.assess_field_irrigation_application(
            applied_volume_m3=applied_volume,
            irrigated_area_m2=field_application_parameters["irrigated_area_m2"],
            soil_layers=field_application_parameters["soil_layers"],
        )

    return {
        "sector_design": sector_design,
        "soil_water_plan": soil_water_plan,
        "irrigation_calendar": irrigation_calendar,
        "decision_summary": decision_summary,
        "soil_moisture_sensor_plans_by_sector": soil_moisture_sensor_plans_by_sector,
        "network_pump_analysis": network_pump_analysis,
        "field_emitter_uniformity_by_sector": field_emitter_uniformity_by_sector,
        "measured_pump_performance": measured_pump_performance,
        "filter_pressure_trend": filter_pressure_trend,
        "filter_cleaning_assessment": filter_cleaning_assessment,
        "filter_backwash_demand": filter_backwash_demand,
        "fertigation_design": fertigation_design,
        "fertigation_injector_assessment": fertigation_injector_assessment,
        "actual_fertigation_assessment": actual_fertigation_assessment,
        "metered_irrigation_event": metered_irrigation_event,
        "metered_irrigation_depth": metered_irrigation_depth,
        "field_irrigation_application": field_irrigation_application,
        "water_meter_accuracy_assessment": water_meter_accuracy_assessment,
        "salinity_plan": salinity_plan,
        "soil_water_salinity_reconciliation": reconciliation if salinity_plan is not None else None,
        "water_quality_assessment": water_quality_assessment,
        "salt_load_assessment": salt_load_assessment,
        "salt_balance_assessment": salt_balance_assessment,
        "leaching_requirement_assessment": leaching_requirement_assessment,
        "drip_wetted_root_zone_assessment": drip_wetted_root_zone_assessment,
        "depth_resolved_wetted_root_zone_assessment": (
            depth_resolved_wetted_root_zone_assessment
        ),
    }

def _run_network(payload):
    if not isinstance(payload, dict):
        raise ValueError("Network input JSON must contain an object.")
    required = {"nodes", "pipes", "root_node_id", "root_pressure_bar"}
    missing = sorted(required - set(payload))
    if missing:
        raise ValueError("Missing required network fields: " + ", ".join(missing))
    allowed = required | {
        "hazen_williams_c",
        "minimum_node_pressure_bar",
        "maximum_pipe_velocity_m_s",
        "sector_pressure_requirements",
    }
    unknown = set(payload) - allowed
    if unknown:
        raise ValueError("Unknown network fields: " + ", ".join(sorted(unknown)))
    return analyze_branched_pipe_network(**payload)

def _run_network_pump(payload):
    if not isinstance(payload, dict):
        raise ValueError("Network-pump input JSON must contain an object.")
    required = {
        "network_parameters", "flow_rates_m3_s", "pump_data",
        "static_elevation_difference_m", "upstream_pipe_length_m",
        "upstream_pipe_diameter_m",
    }
    missing = sorted(required - set(payload))
    if missing:
        raise ValueError("Missing required network-pump fields: " + ", ".join(missing))
    allowed = required | {
        "upstream_hazen_williams_c", "upstream_local_loss_coefficient",
        "filtration_components", "upstream_series_components",
        "pump_efficiency_percent",
        "motor_efficiency_percent", "reference_root_pressure_bar",
        "suction_parameters",
    }
    unknown = set(payload) - allowed
    if unknown:
        raise ValueError("Unknown network-pump fields: " + ", ".join(sorted(unknown)))
    return analyze_branched_network_pump_operation(**payload)


def _run_pipe_decision(payload):
    if not isinstance(payload, dict):
        raise ValueError("Pipe-decision input JSON must contain an object.")
    required = {
        "pump_data",
        "system_curve_parameters",
        "pipe_diameters_m",
        "pipe_costs_tnd_per_m",
        "electricity_cost_tnd_per_kwh",
        "operating_hours_per_day",
        "operating_days_per_year",
        "analysis_period_years",
        "motor_efficiency_percent",
        "discount_rate_percent",
    }
    missing = sorted(required - set(payload))
    if missing:
        raise ValueError("Missing required input fields: " + ", ".join(missing))
    allowed = required | {
        "installation_cost_tnd_per_m",
        "annual_maintenance_cost_tnd_per_m",
        "electricity_price_escalation_percent",
        "replacement_interval_years",
        "replacement_cost_fraction",
        "residual_value_fraction",
        "pump_efficiency_percent",
        "sensitivity_cases",
        "minimum_velocity_m_s",
        "maximum_velocity_m_s",
        "pipe_specifications",
        "allow_unverified_pipe_specifications",
    }
    unknown = set(payload) - allowed
    if unknown:
        raise ValueError("Unknown pipe-decision fields: " + ", ".join(sorted(unknown)))
    return analyze_pipe_diameter_decision(**payload)


def _run_pipe_report(payload, language="ar"):
    if not isinstance(payload, dict):
        raise ValueError("Pipe-report input JSON must contain an object.")
    return build_pipe_diameter_report(payload, language=language)


def _run_complete_plan_report(payload, language="ar"):
    if not isinstance(payload, dict):
        raise ValueError("Complete-plan-report input JSON must contain an object.")
    return build_complete_plan_report(payload, language=language)


def _run_flush(payload):
    if not isinstance(payload, dict):
        raise ValueError("Flushing input JSON must contain an object.")
    return calculate_dripline_flushing_requirement(**payload)


def _run_calculation(payload):
    if not isinstance(payload, dict):
        raise ValueError("Calculation input JSON must contain an object.")
    if "function" not in payload:
        raise ValueError("Missing required calculation field: function")
    unknown = set(payload) - {"function", "parameters"}
    if unknown:
        raise ValueError("Unknown calculation fields: " + ", ".join(sorted(unknown)))
    function_name = payload["function"]
    if not isinstance(function_name, str) or function_name not in _CLI_CALCULATIONS:
        raise ValueError(
            "Unsupported calculation function. Use one of: "
            + ", ".join(sorted(_CLI_CALCULATIONS))
        )
    parameters = payload.get("parameters", {})
    if not isinstance(parameters, dict):
        raise ValueError("Calculation parameters must be a JSON object.")
    return _CLI_CALCULATIONS[function_name](**parameters)


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="python -m irrigation",
        description="Run an integrated drip-irrigation sector and pump analysis.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    design_parser = subparsers.add_parser(
        "design",
        help="Analyze a sector, system curve, pump operating point, and power.",
    )
    crop_water_parser = subparsers.add_parser(
        "crop-water",
        help="Calculate daily net and gross irrigation demand for crops.",
    )
    crop_water_parser.add_argument(
        "input",
        help="Path to a JSON input file, or '-' to read JSON from standard input.",
    )
    crop_water_parser.add_argument(
        "--output",
        help="Write the JSON report to this path. Standard output is used by default.",
    )
    et0_parser = subparsers.add_parser(
        "et0",
        help="Calculate daily FAO-56 Penman-Monteith reference evapotranspiration.",
    )
    et0_parser.add_argument("input", help="Path to weather JSON, or '-' for standard input.")
    et0_parser.add_argument("--output", help="Write the JSON report to this path.")

    sector_design_parser = subparsers.add_parser(
        "sector-design",
        help="Design multiple independent sectors against shared pump and upstream data.",
    )
    sector_design_parser.add_argument("input", help="Path to sector design JSON, or '-' for standard input.")
    sector_design_parser.add_argument("--output", help="Write the JSON report to this path.")

    schedule_parser = subparsers.add_parser(
        "schedule",
        help="Build a sequential daily runtime schedule from designed sectors and water volumes.",
    )
    schedule_parser.add_argument("input", help="Path to schedule JSON, or '-' for standard input.")
    schedule_parser.add_argument("--output", help="Write the JSON report to this path.")

    soil_water_parser = subparsers.add_parser(
        "soil-water",
        help="Estimate FAO-56 soil-water storage, irrigation interval, and runtime.",
    )
    soil_water_parser.add_argument("input", help="Path to a JSON input file, or '-' for standard input.")
    soil_water_parser.add_argument("--output", help="Write the JSON report to this path.")

    soil_moisture_parser = subparsers.add_parser(
        "soil-moisture",
        help="Compare measured root-zone water content with the FAO-56 irrigation trigger.",
    )
    soil_moisture_parser.add_argument("input", help="Path to a JSON input file, or '-' for standard input.")
    soil_moisture_parser.add_argument("--output", help="Write the JSON report to this path.")

    soil_moisture_plan_parser = subparsers.add_parser(
        "soil-moisture-plan",
        help="Turn measured root-zone soil moisture into a refill, leaching, and runtime plan.",
    )
    soil_moisture_plan_parser.add_argument("input", help="Path to a JSON input file, or '-' for standard input.")
    soil_moisture_plan_parser.add_argument("--output", help="Write the JSON report to this path.")

    leaching_parser = subparsers.add_parser(
        "leaching",
        help="Estimate high-frequency drip leaching water and runtime from EC values.",
    )
    leaching_parser.add_argument("input", help="Path to a JSON input file, or '-' for standard input.")
    leaching_parser.add_argument("--output", help="Write the JSON report to this path.")

    filter_capacity_parser = subparsers.add_parser(
        "filter-capacity",
        help="Estimate the number of parallel filters from design and rated flow.",
    )
    filter_capacity_parser.add_argument("input", help="Path to a JSON input file, or '-' for standard input.")
    filter_capacity_parser.add_argument("--output", help="Write the JSON report to this path.")

    filter_pressure_parser = subparsers.add_parser(
        "filter-pressure",
        help="Assess measured pressure difference across a filter against maintenance thresholds.",
    )
    filter_pressure_parser.add_argument("input", help="Path to a JSON input file, or '-' for standard input.")
    filter_pressure_parser.add_argument("--output", help="Write the JSON report to this path.")

    filter_loss_parser = subparsers.add_parser(
        "filter-loss",
        help="Estimate pressure losses across a series filtration train.",
    )
    filter_loss_parser.add_argument(
        "input",
        help="Path to a JSON input file, or '-' to read JSON from standard input.",
    )
    filter_loss_parser.add_argument(
        "--output",
        help="Write the JSON report to this path. Standard output is used by default.",
    )
    crop_plan_parser = subparsers.add_parser(
        "crop-plan",
        help="Calculate crop demand by sector and build a daily runtime schedule.",
    )
    crop_plan_parser.add_argument(
        "input",
        help="Path to a JSON input file, or '-' to read JSON from standard input.",
    )
    crop_plan_parser.add_argument(
        "--output",
        help="Write the JSON report to this path. Standard output is used by default.",
    )
    weather_plan_parser = subparsers.add_parser(
        "weather-plan",
        help="Calculate ET0 from weather, crop water demand, and daily sector runtimes.",
    )
    weather_plan_parser.add_argument(
        "input",
        help="Path to a JSON input file, or '-' to read JSON from standard input.",
    )
    weather_plan_parser.add_argument(
        "--output",
        help="Write the JSON report to this path. Standard output is used by default.",
    )

    salinity_plan_parser = subparsers.add_parser(
        "salinity-plan",
        help="Plan daily crop irrigation with FAO high-frequency drip leaching by sector.",
    )
    salinity_plan_parser.add_argument("input", help="Path to salinity-plan JSON, or '-' for standard input.")
    salinity_plan_parser.add_argument("--output", help="Write the JSON report to this path.")

    crop_salinity_parser = subparsers.add_parser(
        "crop-salinity-plan",
        help="Estimate crop-specific FAO high-frequency drip leaching fractions.",
    )
    crop_salinity_parser.add_argument("input", help="Path to crop-salinity JSON, or '-' for standard input.")
    crop_salinity_parser.add_argument("--output", help="Write the JSON report to this path.")

    water_quality_parser = subparsers.add_parser(
        "water-quality",
        help="Assess irrigation-water salinity, SAR, and method-specific ion hazards.",
    )
    water_quality_parser.add_argument("input", help="Path to water-quality JSON, or '-' for standard input.")
    water_quality_parser.add_argument("--output", help="Write the JSON report to this path.")

    soil_water_plan_parser = subparsers.add_parser(
        "soil-water-plan",
        help="Link designed sector flows to soil-water triggers and a day-by-day irrigation calendar.",
    )
    soil_water_plan_parser.add_argument("input", help="Path to soil-water plan JSON, or '-' for standard input.")
    soil_water_plan_parser.add_argument("--output", help="Write the JSON report to this path.")

    complete_plan_parser = subparsers.add_parser(
        "complete-plan",
        help="Run sector hydraulic design, soil-water planning, and irrigation calendar in one workflow.",
    )
    complete_plan_parser.add_argument("input", help="Path to complete plan JSON, or '-' for standard input.")
    complete_plan_parser.add_argument("--output", help="Write the JSON report to this path.")

    network_parser = subparsers.add_parser(
        "network",
        help="Analyze a branched tree pipe network and pressure at each node.",
    )
    network_parser.add_argument("input", help="Path to network JSON, or '-' for standard input.")
    network_parser.add_argument("--output", help="Write the JSON report to this path.")

    network_pump_parser = subparsers.add_parser(
        "network-pump",
        help="Link a branched network system curve to the pump operating point.",
    )
    network_pump_parser.add_argument("input", help="Path to network-pump JSON, or '-' for standard input.")
    network_pump_parser.add_argument("--output", help="Write the JSON report to this path.")

    pipe_decision_parser = subparsers.add_parser(
        "pipe-decision",
        help="Compare pipe diameters using hydraulic and life-cycle cost criteria.",
    )
    pipe_decision_parser.add_argument(
        "input",
        help="Path to a JSON input file, or '-' to read JSON from standard input.",
    )
    pipe_decision_parser.add_argument(
        "--output",
        help="Write the JSON report to this path. Standard output is used by default.",
    )
    pipe_report_parser = subparsers.add_parser(
        "pipe-report",
        help="Create a technical Markdown and JSON report from a pipe-decision result.",
    )
    pipe_report_parser.add_argument(
        "input",
        help="Path to a pipe-decision JSON result, or '-' to read JSON from standard input.",
    )
    pipe_report_parser.add_argument(
        "--output",
        help="Write the report JSON to this path. Standard output is used by default.",
    )
    pipe_report_parser.add_argument(
        "--language",
        choices=("ar", "fr", "en"),
        default="ar",
        help="Report language: Arabic (ar), French (fr), or English (en).",
    )
    pipe_report_parser.add_argument(
        "--html-output",
        help="Write a standalone, print-friendly HTML report to this path.",
    )
    complete_plan_report_parser = subparsers.add_parser(
        "complete-plan-report",
        help="Create an Arabic Markdown and JSON technical report from a complete-plan result.",
    )
    complete_plan_report_parser.add_argument(
        "input",
        help="Path to a complete-plan JSON result, or '-' to read JSON from standard input.",
    )
    complete_plan_report_parser.add_argument(
        "--output",
        help="Write the report JSON to this path. Standard output is used by default.",
    )
    complete_plan_report_parser.add_argument(
        "--html-output",
        help="Write a standalone, print-friendly Arabic HTML report to this path.",
    )
    complete_plan_report_parser.add_argument(
        "--language",
        choices=("ar", "fr", "en"),
        default="ar",
        help="Report language: Arabic (ar), French (fr), or English (en).",
    )
    flush_parser = subparsers.add_parser(
        "flush",
        help="Estimate dripline flushing flow, water volume, and runtime.",
    )
    flush_parser.add_argument(
        "input",
        help="Path to a JSON input file, or '-' to read JSON from standard input.",
    )
    flush_parser.add_argument(
        "--output",
        help="Write the JSON report to this path. Standard output is used by default.",
    )

    calculation_parser = subparsers.add_parser(
        "calculate",
        help="Run an exposed calculation function using a JSON function name and parameters.",
    )
    calculation_parser.add_argument("input", help="Path to calculation JSON, or '-' for standard input.")
    calculation_parser.add_argument("--output", help="Write the JSON report to this path.")

    design_parser.add_argument(
        "input",
        help="Path to a JSON input file, or '-' to read JSON from standard input.",
    )
    design_parser.add_argument(
        "--output",
        help="Write the JSON report to this path. Standard output is used by default.",
    )

    args = parser.parse_args(argv)

    try:
        payload = _load_payload(args.input)
        if args.command == "design":
            result = _run_design(payload)
        elif args.command == "crop-water":
            result = _run_crop_water(payload)
        elif args.command == "et0":
            result = _run_et0(payload)
        elif args.command == "sector-design":
            result = _run_sector_design(payload)
        elif args.command == "schedule":
            result = _run_schedule(payload)
        elif args.command == "soil-water":
            result = _run_soil_water(payload)
        elif args.command == "soil-moisture":
            result = _run_soil_moisture_assessment(payload)
        elif args.command == "soil-moisture-plan":
            result = _run_soil_moisture_plan(payload)
        elif args.command == "leaching":
            result = _run_leaching(payload)
        elif args.command == "filter-capacity":
            result = _run_filter_capacity(payload)
        elif args.command == "filter-pressure":
            result = _run_filter_pressure(payload)
        elif args.command == "filter-loss":
            result = _run_filter_loss(payload)
        elif args.command == "crop-plan":
            result = _run_crop_plan(payload)
        elif args.command == "weather-plan":
            result = _run_weather_plan(payload)
        elif args.command == "salinity-plan":
            result = _run_salinity_plan(payload)
        elif args.command == "crop-salinity-plan":
            result = _run_crop_salinity_plan(payload)
        elif args.command == "water-quality":
            result = _run_water_quality(payload)
        elif args.command == "soil-water-plan":
            result = _run_soil_water_plan(payload)
        elif args.command == "complete-plan":
            result = _run_complete_plan(payload)
        elif args.command == "network":
            result = _run_network(payload)
        elif args.command == "network-pump":
            result = _run_network_pump(payload)
        elif args.command == "pipe-decision":
            result = _run_pipe_decision(payload)
        elif args.command == "pipe-report":
            result = _run_pipe_report(payload, language=args.language)
        elif args.command == "complete-plan-report":
            result = _run_complete_plan_report(payload, language=args.language)
        elif args.command == "calculate":
            result = _run_calculation(payload)
        else:
            result = _run_flush(payload)
        json_result = result
        if args.command in {"complete-plan-report", "pipe-report"}:
            json_result = {
                key: value for key, value in result.items()
                if key != "html"
            }
        rendered = json.dumps(
            json_result,
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
        )
        if args.command in {"complete-plan-report", "pipe-report"} and args.html_output:
            Path(args.html_output).write_text(result["html"], encoding="utf-8")
        if args.output:
            Path(args.output).write_text(rendered + "\n", encoding="utf-8")
        else:
            sys.stdout.write(rendered + "\n")
        return 0
    except (OSError, TypeError, ValueError) as exc:
        sys.stderr.write(f"irrigation: {exc}\n")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
