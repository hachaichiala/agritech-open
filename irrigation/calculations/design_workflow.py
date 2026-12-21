"""
End-to-end design workflow for a drip-irrigation sector and its pump.

This module orchestrates existing calculation modules. It does not introduce
new hydraulic equations or replace manufacturer pump/emitter data.
"""

import math

from .emitter_pressure import EmitterPressureRange
from .irrigation_sector import analyze_irrigation_sector
from .operating_analysis import analyze_pump_system
from .crop_water import calculate_crop_water_requirements
from .npsh import calculate_npsh_available


def _interpolate_npsh_curve(curve, flow_m3_s):
    """Linearly interpolate manufacturer NPSHr without extrapolation."""
    if not isinstance(flow_m3_s, (int, float)) or isinstance(flow_m3_s, bool):
        raise ValueError("Operating flow for NPSH interpolation must be finite.")
    flow = float(flow_m3_s)
    if not math.isfinite(flow):
        raise ValueError("Operating flow for NPSH interpolation must be finite.")
    if not isinstance(curve, (list, tuple)) or len(curve) < 2:
        raise ValueError("NPSH curve must contain at least two points.")

    points = []
    for point in curve:
        if not isinstance(point, (list, tuple)) or len(point) != 2:
            raise ValueError("Each NPSH curve point must contain flow and NPSHr.")
        point_flow, required = point
        if (
            not isinstance(point_flow, (int, float))
            or isinstance(point_flow, bool)
            or not math.isfinite(point_flow)
            or point_flow < 0
            or not isinstance(required, (int, float))
            or isinstance(required, bool)
            or not math.isfinite(required)
            or required <= 0
        ):
            raise ValueError("NPSH curve points must contain valid finite values.")
        points.append((float(point_flow), float(required)))

    if any(
        current[0] <= previous[0]
        for previous, current in zip(points, points[1:])
    ):
        raise ValueError("NPSH curve flow values must be strictly increasing.")
    if flow < points[0][0] or flow > points[-1][0]:
        raise ValueError(
            "Operating flow is outside the manufacturer NPSH curve range."
        )

    for (flow_a, npsh_a), (flow_b, npsh_b) in zip(points, points[1:]):
        if flow_a <= flow <= flow_b:
            fraction = (flow - flow_a) / (flow_b - flow_a)
            return npsh_a + fraction * (npsh_b - npsh_a)

    raise ValueError("Operating flow could not be interpolated on the NPSH curve.")


def design_drip_irrigation_system(
    sector_parameters,
    upstream_system_parameters,
    pump_data,
    pressure_range,
    pump_efficiency_percent=None,
    motor_efficiency_percent=None,
    flow_match_tolerance_percent=5.0,
    suction_parameters=None,
):
    """
    Run a complete sector, system-curve, pump operating-point workflow.

    sector_parameters:
        Keyword arguments for analyze_irrigation_sector, excluding
        pressure_range, which is supplied separately.

    upstream_system_parameters:
        Keyword arguments for build_system_curve, excluding
        required_sector_inlet_pressure_bar and flow_rates_m3_s.
        flow_rates_m3_s is required and defines the curve sampling range.

    The sector inlet pressure from the sector analysis is passed to the
    system-curve calculation. The sector design flow is inserted into the
    requested system-curve flow points so the curve includes the exact
    hydraulic design duty.

    The function reports whether all emitters meet the configured pressure
    range and whether the pump operating flow is close to the sector design
    flow. A successful intersection alone does not establish field suitability.
    Optional suction_parameters adds an NPSHa assessment. Supply local absolute
    pressures, static suction head, suction losses, and manufacturer NPSHr at
    the calculated operating flow.
    """
    if not isinstance(sector_parameters, dict):
        raise ValueError("Sector parameters must be a dictionary.")
    if not isinstance(upstream_system_parameters, dict):
        raise ValueError("Upstream system parameters must be a dictionary.")
    if not isinstance(pressure_range, EmitterPressureRange):
        raise ValueError("A valid emitter pressure range is required.")
    if not isinstance(pump_data, dict):
        raise ValueError("Pump data must be a dictionary.")

    if "pressure_range" in sector_parameters:
        raise ValueError(
            "Pass pressure_range separately, not inside sector_parameters."
        )

    raw_flow_points = upstream_system_parameters.get("flow_rates_m3_s")
    if not isinstance(raw_flow_points, (list, tuple)) or len(raw_flow_points) < 2:
        raise ValueError(
            "Upstream parameters must include at least two flow-rate points."
        )

    design_tolerance = (
        flow_match_tolerance_percent
        if isinstance(flow_match_tolerance_percent, (int, float))
        and not isinstance(flow_match_tolerance_percent, bool)
        else None
    )
    if design_tolerance is None:
        raise ValueError("Flow-match tolerance must be a finite number.")
    try:
        design_tolerance = float(design_tolerance)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("Flow-match tolerance must be a finite number.") from None
    if not math.isfinite(design_tolerance) or not 0 <= design_tolerance < 100:
        raise ValueError(
            "Flow-match tolerance must be from 0 inclusive to 100 exclusive."
        )

    sector = analyze_irrigation_sector(
        **sector_parameters,
        pressure_range=pressure_range,
    )
    design_flow_m3_s = sector["total_flow_lph"] / 3_600_000.0
    if not math.isfinite(design_flow_m3_s) or design_flow_m3_s <= 0:
        raise ValueError("Calculated sector design flow must be positive and finite.")

    normalized_flow_points = []
    for value in raw_flow_points:
        if (
            not isinstance(value, (int, float))
            or isinstance(value, bool)
        ):
            raise ValueError("System-curve flow points must be finite numbers.")
        try:
            value = float(value)
        except (TypeError, ValueError, OverflowError):
            raise ValueError("System-curve flow points must be finite numbers.") from None
        if not math.isfinite(value) or value < 0:
            raise ValueError(
                "System-curve flow points must be non-negative and finite."
            )
        normalized_flow_points.append(value)

    curve_flow_points = sorted(set(normalized_flow_points + [design_flow_m3_s]))
    if len(curve_flow_points) < 2:
        raise ValueError(
            "At least two distinct system-curve flow points are required."
        )

    system_parameters = {
        key: value
        for key, value in upstream_system_parameters.items()
        if key != "flow_rates_m3_s"
    }
    system_parameters.update({
        "flow_rates_m3_s": curve_flow_points,
        "required_sector_inlet_pressure_bar": sector["inlet_pressure_bar"],
    })

    pump_result = analyze_pump_system(
        pump_data=pump_data,
        system_curve_parameters=system_parameters,
        pump_efficiency_percent=pump_efficiency_percent,
        motor_efficiency_percent=motor_efficiency_percent,
    )

    operating_flow_m3_s = pump_result["pump_analysis"]["operating_point"]["flow_m3_s"]

    npsh_result = None
    if suction_parameters is not None:
        if not isinstance(suction_parameters, dict):
            raise ValueError("Suction parameters must be a dictionary.")
        allowed_suction_fields = {
            "atmospheric_pressure_bar",
            "vapor_pressure_bar",
            "static_suction_head_m",
            "suction_losses_m",
            "required_npsh_m",
        }
        unknown_suction_fields = set(suction_parameters) - allowed_suction_fields
        if unknown_suction_fields:
            raise ValueError(
                "Unknown suction parameter fields: "
                + ", ".join(sorted(unknown_suction_fields))
            )

        suction_inputs = dict(suction_parameters)
        npsh_curve = pump_data.get("npsh_curve")
        if npsh_curve is not None:
            if "required_npsh_m" in suction_inputs:
                raise ValueError(
                    "Do not supply required_npsh_m when pump_data includes npsh_curve."
                )
            suction_inputs["required_npsh_m"] = _interpolate_npsh_curve(
                npsh_curve, operating_flow_m3_s
            )
        npsh_result = calculate_npsh_available(**suction_inputs)
    flow_difference_percent = (
        abs(operating_flow_m3_s - design_flow_m3_s)
        / design_flow_m3_s
        * 100.0
    )

    return {
        "sector_analysis": sector,
        "pump_system_analysis": pump_result,
        "npsh_analysis": npsh_result,
        "design_duty": {
            "sector_design_flow_lph": sector["total_flow_lph"],
            "sector_design_flow_m3_s": design_flow_m3_s,
            "operating_flow_m3_s": operating_flow_m3_s,
            "flow_difference_percent": flow_difference_percent,
            "flow_match_tolerance_percent": design_tolerance,
            "operating_flow_matches_sector_design": (
                flow_difference_percent <= design_tolerance
            ),
            "all_emitters_within_pressure_range": (
                sector["all_emitters_within_range"]
            ),
            "manufacturer_pressure_specification": sector[
                "manufacturer_pressure_specification"
            ],
        },
        "method": "integrated_sector_system_curve_and_pump_operating_analysis",
        "limitations": [
            "The sector model assumes equal laterals and equally spaced manifold takeoffs. Optional elevation profiles account for static level changes along the manifold and laterals.",
            "The upstream system model represents one pipe and one combined local-loss coefficient.",
            "Pump and emitter curves must come from the selected manufacturers.",
            "The flow-match result is a screening comparison, not a field-performance guarantee.",
            "Filter, valve, suction, and transient-pressure losses must be included when material. Static elevations within the sector belong in the sector elevation profiles, while source-to-sector elevation belongs in the upstream system parameters.",
        ],
    }

def design_irrigation_sectors(
    sectors,
    upstream_system_parameters,
    pump_data,
    pressure_range,
    pump_efficiency_percent=None,
    motor_efficiency_percent=None,
    flow_match_tolerance_percent=5.0,
    suction_parameters=None,
):
    """
    Analyze multiple irrigation sectors as independent sequential operations.

    Each item in sectors is a dictionary with a unique non-empty "name"
    and a "sector_parameters" dictionary accepted by
    analyze_irrigation_sector. Shared upstream and pump data are evaluated
    separately for every sector. Optional suction_parameters applies the same
    suction-side NPSH assessment to each sector's pump analysis. This function
    does not model simultaneous sector operation or shared-header flow between
    active sectors.
    """
    if not isinstance(sectors, (list, tuple)) or not sectors:
        raise ValueError("Sectors must be a non-empty list or tuple.")

    names = set()
    results = []
    for index, item in enumerate(sectors, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Sector {index} must be a dictionary.")
        name = item.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"Sector {index} must have a non-empty name.")
        if name in names:
            raise ValueError(f"Duplicate sector name: {name}.")
        names.add(name)
        parameters = item.get("sector_parameters")
        if not isinstance(parameters, dict):
            raise ValueError(
                f"Sector '{name}' must include a sector_parameters dictionary."
            )

        analysis = design_drip_irrigation_system(
            sector_parameters=parameters,
            upstream_system_parameters=upstream_system_parameters,
            pump_data=pump_data,
            pressure_range=pressure_range,
            pump_efficiency_percent=pump_efficiency_percent,
            motor_efficiency_percent=motor_efficiency_percent,
            flow_match_tolerance_percent=flow_match_tolerance_percent,
            suction_parameters=suction_parameters,
        )
        results.append({
            "name": name,
            "analysis": analysis,
        })

    return {
        "operation_mode": "sequential_independent_sector_analysis",
        "sector_count": len(results),
        "sectors": results,
        "summary": {
            "sectors_meeting_flow_match": sum(
                item["analysis"]["design_duty"][
                    "operating_flow_matches_sector_design"
                ]
                for item in results
            ),
            "sectors_with_all_emitters_in_pressure_range": sum(
                item["analysis"]["design_duty"][
                    "all_emitters_within_pressure_range"
                ]
                for item in results
            ),
            "maximum_sector_design_flow_lph": max(
                item["analysis"]["design_duty"]["sector_design_flow_lph"]
                for item in results
            ),
        },
    }

def schedule_irrigation_sectors(
    sector_design,
    daily_water_requirements_l,
    available_runtime_hours_per_day,
):
    """
    Convert daily sector water volumes into sequential operating times.

    The sector_design argument must be the result of
    design_irrigation_sectors. Daily water requirements are supplied
    explicitly in litres per sector. This function does not estimate crop
    water demand or account for irrigation efficiency.
    """
    if not isinstance(sector_design, dict):
        raise ValueError("Sector design must be a dictionary.")
    sectors = sector_design.get("sectors")
    if not isinstance(sectors, list) or not sectors:
        raise ValueError("Sector design must contain a non-empty sectors list.")
    if not isinstance(daily_water_requirements_l, dict):
        raise ValueError("Daily water requirements must be a dictionary.")

    if (
        not isinstance(available_runtime_hours_per_day, (int, float))
        or isinstance(available_runtime_hours_per_day, bool)
        or not math.isfinite(available_runtime_hours_per_day)
        or available_runtime_hours_per_day <= 0
    ):
        raise ValueError("Available daily runtime must be positive and finite.")

    sector_names = [item.get("name") for item in sectors if isinstance(item, dict)]
    if len(sector_names) != len(sectors) or any(
        not isinstance(name, str) or not name.strip() for name in sector_names
    ):
        raise ValueError("Every designed sector must have a non-empty name.")
    if len(set(sector_names)) != len(sector_names):
        raise ValueError("Designed sector names must be unique.")
    if set(daily_water_requirements_l) != set(sector_names):
        raise ValueError(
            "Daily water requirements must match the designed sector names exactly."
        )

    schedule = []
    total_volume_l = 0.0
    total_runtime_hours = 0.0
    for item in sectors:
        name = item["name"]
        requirement = daily_water_requirements_l[name]
        if (
            not isinstance(requirement, (int, float))
            or isinstance(requirement, bool)
            or not math.isfinite(requirement)
            or requirement < 0
        ):
            raise ValueError(
                f"Daily water requirement for sector '{name}' must be finite and non-negative."
            )

        try:
            flow_lph = float(
                item["analysis"]["design_duty"]["sector_design_flow_lph"]
            )
        except (KeyError, TypeError, ValueError, OverflowError):
            raise ValueError(
                f"Sector '{name}' is missing a valid design flow."
            ) from None
        if not math.isfinite(flow_lph) or flow_lph <= 0:
            raise ValueError(
                f"Sector '{name}' design flow must be positive and finite."
            )

        volume_l = float(requirement)
        runtime_hours = volume_l / flow_lph
        total_volume_l += volume_l
        total_runtime_hours += runtime_hours
        analysis = item.get("analysis", {})
        duty = analysis.get("design_duty", {}) if isinstance(analysis, dict) else {}
        npsh = analysis.get("npsh_analysis") if isinstance(analysis, dict) else None
        checks = {
            "pump_flow_matches_sector_design": duty.get("operating_flow_matches_sector_design"),
            "all_emitters_within_pressure_range": duty.get("all_emitters_within_pressure_range"),
            "npsh_requirement_met": npsh.get("meets_npsh_requirement") if isinstance(npsh, dict) else None,
        }
        assessed = [value for value in checks.values() if value is not None]
        hydraulic_status = (
            "failed" if any(value is False for value in assessed)
            else "passed" if assessed
            else "not_assessed"
        )
        pump_analysis = analysis.get("pump_system_analysis", {}).get("pump_analysis", {}) if isinstance(analysis, dict) else {}
        power_data = pump_analysis.get("power", {}) if isinstance(pump_analysis, dict) else {}
        electrical_power_w = power_data.get("electrical_input_power_w")
        if electrical_power_w is not None:
            if (
                not isinstance(electrical_power_w, (int, float))
                or isinstance(electrical_power_w, bool)
                or not math.isfinite(electrical_power_w)
                or electrical_power_w < 0
            ):
                raise ValueError(
                    f"Sector '{name}' electrical input power must be finite and non-negative."
                )
            electrical_energy_kwh = (
                float(electrical_power_w) / 1000.0 * runtime_hours
            )
        else:
            electrical_energy_kwh = None
        schedule.append({
            "name": name,
            "daily_water_requirement_l": volume_l,
            "design_flow_lph": flow_lph,
            "runtime_hours": runtime_hours,
            "runtime_minutes": runtime_hours * 60.0,
            "hydraulic_checks": checks,
            "hydraulic_status": hydraulic_status,
            "electrical_input_power_w": electrical_power_w,
            "daily_electrical_energy_kwh": electrical_energy_kwh,
        })

    available_hours = float(available_runtime_hours_per_day)
    energy_values = [
        item["daily_electrical_energy_kwh"]
        for item in schedule
        if item["daily_electrical_energy_kwh"] is not None
    ]
    energy_complete = len(energy_values) == len(schedule)
    total_energy_kwh = sum(energy_values) if energy_complete else None
    return {
        "operation_mode": "sequential_daily_irrigation_schedule",
        "sectors": schedule,
        "summary": {
            "total_daily_water_requirement_l": total_volume_l,
            "total_runtime_hours": total_runtime_hours,
            "total_runtime_minutes": total_runtime_hours * 60.0,
            "available_runtime_hours_per_day": available_hours,
            "remaining_runtime_hours": available_hours - total_runtime_hours,
            "fits_available_runtime": total_runtime_hours <= available_hours,
            "hydraulically_passed_sectors": sum(item["hydraulic_status"] == "passed" for item in schedule),
            "hydraulically_failed_sectors": sum(item["hydraulic_status"] == "failed" for item in schedule),
            "sectors_without_hydraulic_assessment": sum(item["hydraulic_status"] == "not_assessed" for item in schedule),
            "daily_electrical_energy_kwh": total_energy_kwh,
            "sectors_with_electrical_energy_data": len(energy_values),
            "electrical_energy_assessment_complete": energy_complete,
        },
        "limitations": [
            "Daily water requirements are user-supplied and are not estimated from crop or climate data.",
            "Runtime is calculated from sector design flow and assumes the sector operates at that flow.",
            "Sectors are scheduled sequentially. Simultaneous operation is not modeled.",
            "Application efficiency, refill constraints, and soil-water storage are not included.",
        ],
    }



def plan_daily_irrigation_from_crops(
    sector_design,
    crops_by_sector,
    et0_mm_day,
    available_runtime_hours_per_day,
    application_efficiency_percent=90.0,
    effective_rainfall_mm_day=0.0,
):
    """
    Calculate crop water demand for each designed sector and schedule runtime.

    crops_by_sector maps each designed sector name to a non-empty crop list.
    Each crop entry follows calculate_crop_water_requirements. Gross daily
    crop demand, including the supplied application-efficiency adjustment,
    is passed to the sequential sector scheduler.
    """
    if not isinstance(sector_design, dict):
        raise ValueError("Sector design must be a dictionary.")
    sectors = sector_design.get("sectors")
    if not isinstance(sectors, list) or not sectors:
        raise ValueError("Sector design must contain a non-empty sectors list.")
    if not isinstance(crops_by_sector, dict):
        raise ValueError("Crops by sector must be a dictionary.")

    sector_names = []
    for index, item in enumerate(sectors, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Sector {index} must be a dictionary.")
        name = item.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"Sector {index} must have a non-empty name.")
        sector_names.append(name)

    if len(set(sector_names)) != len(sector_names):
        raise ValueError("Designed sector names must be unique.")
    if set(crops_by_sector) != set(sector_names):
        raise ValueError(
            "Crop groups must match the designed sector names exactly."
        )

    crop_water_results = {}
    daily_requirements_l = {}
    for name in sector_names:
        result = calculate_crop_water_requirements(
            crops=crops_by_sector[name],
            et0_mm_day=et0_mm_day,
            application_efficiency_percent=application_efficiency_percent,
            effective_rainfall_mm_day=effective_rainfall_mm_day,
        )
        crop_water_results[name] = result
        daily_requirements_l[name] = (
            result["summary"]["gross_irrigation_requirement_l_day"]
        )

    schedule = schedule_irrigation_sectors(
        sector_design=sector_design,
        daily_water_requirements_l=daily_requirements_l,
        available_runtime_hours_per_day=available_runtime_hours_per_day,
    )

    return {
        "method": "crop_water_requirements_linked_to_sequential_sector_schedule",
        "et0_mm_day": float(et0_mm_day),
        "application_efficiency_percent": float(application_efficiency_percent),
        "effective_rainfall_mm_day": float(effective_rainfall_mm_day),
        "crop_water_by_sector": crop_water_results,
        "daily_irrigation_requirements_l": daily_requirements_l,
        "schedule": schedule,
        "limitations": [
            "Crop coefficients and planted areas must represent the site and current growth stage.",
            "ET0 must represent the selected site's daily reference evapotranspiration.",
            "Effective rainfall is user-supplied as water entering the crop root zone. Raw rainfall is not estimated or converted.",
            "Leaching, salinity, and soil-water storage adjustments are not included.",
            "Sector operation is sequential and assumes each sector operates at its design flow.",
        ],
    }



def plan_daily_irrigation_from_weather(
    sector_design,
    crops_by_sector,
    weather_parameters,
    available_runtime_hours_per_day,
    application_efficiency_percent=90.0,
    effective_rainfall_mm_day=0.0,
):
    """
    Calculate ET0 from weather observations, then calculate crop demand
    and sequential sector runtimes in one workflow.

    weather_parameters contains the keyword arguments accepted by
    calculate_fao56_et0. No weather observations are fetched or inferred.
    """
    if not isinstance(weather_parameters, dict):
        raise ValueError("Weather parameters must be a dictionary.")

    from .eto import calculate_fao56_et0

    et0_analysis = calculate_fao56_et0(**weather_parameters)
    crop_plan = plan_daily_irrigation_from_crops(
        sector_design=sector_design,
        crops_by_sector=crops_by_sector,
        et0_mm_day=et0_analysis["et0_mm_day"],
        available_runtime_hours_per_day=available_runtime_hours_per_day,
        application_efficiency_percent=application_efficiency_percent,
        effective_rainfall_mm_day=effective_rainfall_mm_day,
    )
    return {
        "method": "FAO56_ET0_effective_rainfall_to_crop_water_to_sequential_sector_schedule",
        "et0_analysis": et0_analysis,
        "crop_plan": crop_plan,
        "daily_schedule_fits_available_runtime": (
            crop_plan["schedule"]["summary"]["fits_available_runtime"]
        ),
        "limitations": [
            "Weather observations must represent the irrigation site's daily conditions.",
            "Crop coefficients and planted areas must match the crops and current growth stages.",
            "Effective rainfall is user-supplied as water entering the crop root zone. Raw rainfall is not estimated or converted.",
            "Leaching, salinity, and soil-water storage adjustments are not included.",
            "Sector operation is sequential and assumes each sector operates at its design flow.",
        ],
    }



def plan_irrigation_from_soil_water(
    sector_design,
    soil_water_by_sector,
    available_runtime_hours_per_day,
):
    """
    Link FAO-56 soil-water irrigation triggers to designed sector flows.

    soil_water_by_sector maps each designed sector name to the soil, crop,
    area, and application-efficiency inputs accepted by
    calculate_irrigation_trigger, excluding sector_flow_lph.
    The function estimates each sector's irrigation interval and refill
    runtime, then checks the combined sequential runtime against daily capacity.
    """
    from .soil_water import calculate_irrigation_trigger

    if not isinstance(sector_design, dict):
        raise ValueError("Sector design must be a dictionary.")
    sectors = sector_design.get("sectors")
    if not isinstance(sectors, list) or not sectors:
        raise ValueError("Sector design must contain a non-empty sectors list.")
    if not isinstance(soil_water_by_sector, dict):
        raise ValueError("Soil-water inputs must be a dictionary.")
    if (
        not isinstance(available_runtime_hours_per_day, (int, float))
        or isinstance(available_runtime_hours_per_day, bool)
        or not math.isfinite(available_runtime_hours_per_day)
        or available_runtime_hours_per_day <= 0
    ):
        raise ValueError("Available daily runtime must be positive and finite.")

    names = []
    for index, item in enumerate(sectors, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Sector {index} must be a dictionary.")
        name = item.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"Sector {index} must have a non-empty name.")
        names.append(name)
    if len(set(names)) != len(names):
        raise ValueError("Designed sector names must be unique.")
    if set(soil_water_by_sector) != set(names):
        raise ValueError(
            "Soil-water inputs must match the designed sector names exactly."
        )

    planned_sectors = []
    total_runtime_hours = 0.0
    total_gross_refill_volume_l = 0.0
    for item in sectors:
        name = item["name"]
        parameters = soil_water_by_sector[name]
        if not isinstance(parameters, dict):
            raise ValueError(f"Soil-water inputs for sector '{name}' must be a dictionary.")
        if "sector_flow_lph" in parameters:
            raise ValueError(
                f"Do not supply sector_flow_lph for '{name}'. It comes from the sector design."
            )
        try:
            flow_lph = float(item["analysis"]["design_duty"]["sector_design_flow_lph"])
        except (KeyError, TypeError, ValueError, OverflowError):
            raise ValueError(f"Sector '{name}' is missing a valid design flow.") from None
        if not math.isfinite(flow_lph) or flow_lph <= 0:
            raise ValueError(f"Sector '{name}' design flow must be positive and finite.")

        trigger = calculate_irrigation_trigger(
            **parameters,
            sector_flow_lph=flow_lph,
        )
        irrigation = trigger["irrigation"]
        runtime = irrigation["estimated_runtime_hours"]
        volume = irrigation["gross_application_volume_l"]
        total_runtime_hours += runtime
        total_gross_refill_volume_l += volume
        planned_sectors.append({
            "name": name,
            "design_flow_lph": flow_lph,
            "soil_water_trigger": trigger,
            "estimated_runtime_hours": runtime,
            "estimated_runtime_minutes": runtime * 60.0,
        })

    available_hours = float(available_runtime_hours_per_day)
    intervals = [
        item["soil_water_trigger"]["irrigation"]["estimated_interval_days"]
        for item in planned_sectors
    ]
    return {
        "method": "soil_water_trigger_linked_to_designed_sector_runtime",
        "operation_mode": "sequential_independent_sector_refill_estimates",
        "sectors": planned_sectors,
        "summary": {
            "sector_count": len(planned_sectors),
            "total_gross_refill_volume_l": total_gross_refill_volume_l,
            "total_sequential_runtime_hours": total_runtime_hours,
            "total_sequential_runtime_minutes": total_runtime_hours * 60.0,
            "available_runtime_hours_per_day": available_hours,
            "fits_available_runtime": total_runtime_hours <= available_hours,
            "shortest_estimated_irrigation_interval_days": min(intervals),
            "longest_estimated_irrigation_interval_days": max(intervals),
        },
        "limitations": [
            "The shortest interval is a planning indicator, not a common irrigation interval for all sectors.",
            "Each sector's soil and crop parameters must reflect its effective root zone and growth stage.",
            "The soil-water model assumes uniform root-zone storage and does not correct for the wetted fraction under drip irrigation.",
            "The runtime check assumes sequential operation at each sector's design flow and does not model source recovery or storage limits.",
            "Verify soil moisture in the field and adjust trigger intervals using measurements.",
        ],
    }



def build_irrigation_calendar(
    soil_water_plan,
    planning_horizon_days,
    available_runtime_hours_per_day,
    first_irrigation_day_by_sector=None,
    sensor_based_sector_decisions=None,
):
    """
    Expand soil-water trigger intervals into a day-by-day irrigation calendar.

    Each sector is scheduled independently on the first whole day on or
    after each multiple of its estimated interval. Optional first-day choices
    advance a sector's schedule phase without delaying its default due day.
    Sensor decisions accept "irrigate", "monitor", "verify_sensor", or "hold".
    "monitor" skips only the first pending event. "verify_sensor" and "hold"
    withhold all events for the planning horizon until a new assessment.
    Irrigation events are not split or shifted to hide daily runtime overloads.
    """
    if not isinstance(soil_water_plan, dict):
        raise ValueError("Soil-water plan must be a dictionary.")
    sectors = soil_water_plan.get("sectors")
    if not isinstance(sectors, list) or not sectors:
        raise ValueError("Soil-water plan must contain a non-empty sectors list.")
    if (
        not isinstance(planning_horizon_days, int)
        or isinstance(planning_horizon_days, bool)
        or planning_horizon_days <= 0
    ):
        raise ValueError("Planning horizon must be a positive integer number of days.")
    if (
        not isinstance(available_runtime_hours_per_day, (int, float))
        or isinstance(available_runtime_hours_per_day, bool)
        or not math.isfinite(available_runtime_hours_per_day)
        or available_runtime_hours_per_day <= 0
    ):
        raise ValueError("Available daily runtime must be positive and finite.")

    if first_irrigation_day_by_sector is None:
        first_irrigation_day_by_sector = {}
    if not isinstance(first_irrigation_day_by_sector, dict):
        raise ValueError("First irrigation days must be supplied as a sector mapping.")
    if any(
        not isinstance(name, str) or not name.strip()
        for name in first_irrigation_day_by_sector
    ):
        raise ValueError("First irrigation day mapping keys must be non-empty sector names.")
    if sensor_based_sector_decisions is None:
        sensor_based_sector_decisions = {}
    if not isinstance(sensor_based_sector_decisions, dict):
        raise ValueError("Sensor-based sector decisions must be supplied as a sector mapping.")
    if any(
        not isinstance(name, str) or not name.strip()
        for name in sensor_based_sector_decisions
    ):
        raise ValueError("Sensor-based decision mapping keys must be non-empty sector names.")
    invalid_decisions = {
        name: decision
        for name, decision in sensor_based_sector_decisions.items()
        if decision not in ("irrigate", "monitor", "verify_sensor", "hold")
    }
    if invalid_decisions:
        raise ValueError(
            "Sensor-based sector decisions must be 'irrigate', 'monitor', 'verify_sensor', or 'hold'."
        )

    daily = {
        day: {"day": day, "sectors": [], "total_runtime_hours": 0.0}
        for day in range(1, planning_horizon_days + 1)
    }
    names = set()
    total_events = 0
    initial_events_skipped = 0
    normalized_first_days = {}
    for index, sector in enumerate(sectors, start=1):
        if not isinstance(sector, dict):
            raise ValueError(f"Planned sector {index} must be a dictionary.")
        name = sector.get("name")
        if not isinstance(name, str) or not name.strip() or name in names:
            raise ValueError("Planned sector names must be non-empty and unique.")
        names.add(name)
        try:
            interval = float(
                sector["soil_water_trigger"]["irrigation"]["estimated_interval_days"]
            )
            runtime = float(sector["estimated_runtime_hours"])
        except (KeyError, TypeError, ValueError, OverflowError):
            raise ValueError(
                f"Sector '{name}' is missing a valid interval or runtime."
            ) from None
        if not math.isfinite(interval) or interval <= 0:
            raise ValueError(f"Sector '{name}' interval must be positive and finite.")
        if not math.isfinite(runtime) or runtime < 0:
            raise ValueError(f"Sector '{name}' runtime must be finite and non-negative.")

        default_first_day = math.ceil(interval - 1e-12)
        first_day = first_irrigation_day_by_sector.get(name, default_first_day)
        if (
            not isinstance(first_day, int)
            or isinstance(first_day, bool)
            or first_day < 1
            or first_day > default_first_day
        ):
            raise ValueError(
                f"First irrigation day for sector '{name}' must be an integer "
                f"from 1 to {default_first_day}; later scheduling is not allowed."
            )
        phase_shift_days = first_day - default_first_day
        normalized_first_days[name] = first_day

        sensor_decision = sensor_based_sector_decisions.get(name, "irrigate")
        if sensor_decision in ("verify_sensor", "hold"):
            continue
        occurrence = 1
        while math.ceil(occurrence * interval - 1e-12) + phase_shift_days <= planning_horizon_days:
            if occurrence == 1 and sensor_decision == "monitor":
                initial_events_skipped += 1
                occurrence += 1
                continue
            day = max(
                1,
                math.ceil(occurrence * interval - 1e-12) + phase_shift_days,
            )
            event = {
                "name": name,
                "interval_days": interval,
                "runtime_hours": runtime,
                "occurrence": occurrence,
                "first_irrigation_day": first_day,
                "schedule_advance_days": -phase_shift_days,
            }
            daily[day]["sectors"].append(event)
            daily[day]["total_runtime_hours"] += runtime
            total_events += 1
            occurrence += 1

    unknown_schedule_names = set(first_irrigation_day_by_sector) - names
    if unknown_schedule_names:
        raise ValueError(
            "First irrigation day mapping contains unknown sectors: "
            + ", ".join(sorted(unknown_schedule_names))
        )
    unknown_decision_names = set(sensor_based_sector_decisions) - names
    if unknown_decision_names:
        raise ValueError(
            "Sensor-based decision mapping contains unknown sectors: "
            + ", ".join(sorted(unknown_decision_names))
        )

    available = float(available_runtime_hours_per_day)
    calendar = []
    overloaded_days = []
    for day in daily.values():
        day["fits_available_runtime"] = (
            day["total_runtime_hours"] <= available + 1e-12
        )
        if not day["fits_available_runtime"]:
            overloaded_days.append(day["day"])
        calendar.append(day)

    return {
        "method": "soil_water_interval_day_by_day_irrigation_calendar",
        "planning_horizon_days": planning_horizon_days,
        "available_runtime_hours_per_day": available,
        "first_irrigation_day_by_sector": normalized_first_days,
        "sensor_based_sector_decisions": {
            name: sensor_based_sector_decisions.get(name, "irrigate")
            for name in sorted(names)
        },
        "calendar": calendar,
        "summary": {
            "total_irrigation_events": total_events,
            "initial_events_skipped_by_sensor_decision": initial_events_skipped,
            "sectors_withheld_by_sensor_decision": sum(
                decision in ("verify_sensor", "hold")
                for decision in sensor_based_sector_decisions.values()
            ),
            "days_with_irrigation": sum(bool(day["sectors"]) for day in calendar),
            "overloaded_days": overloaded_days,
            "all_days_fit_available_runtime": not overloaded_days,
            "maximum_daily_runtime_hours": max(
                (day["total_runtime_hours"] for day in calendar), default=0.0
            ),
        },
        "limitations": [
            "Fractional intervals are rounded up to the next whole planning day.",
            "Events remain on their calculated due day. Overloaded days are flagged, not automatically rescheduled.",
            "Each sector event uses the full refill runtime from the soil-water plan.",
            "The calendar does not model rainfall forecasts, measured soil moisture, source recovery, or split irrigation events.",
            "Sensor decisions remain fixed for the planning horizon and are not refreshed automatically.",
        ],
    }



def build_irrigation_decision_summary(sector_design, soil_water_plan, irrigation_calendar):
    """Build a concise decision summary from completed hydraulic and water plans.

    This function only reorganizes existing calculation results. It does not
    add hydraulic or agronomic calculations.
    """
    if not all(isinstance(value, dict) for value in (
        sector_design, soil_water_plan, irrigation_calendar
    )):
        raise ValueError("Design, soil-water plan, and calendar must be dictionaries.")

    designed = sector_design.get("sectors")
    planned = soil_water_plan.get("sectors")
    calendar_days = irrigation_calendar.get("calendar")
    sensor_decisions = irrigation_calendar.get("sensor_based_sector_decisions", {})
    if not isinstance(designed, list) or not designed:
        raise ValueError("Sector design must contain a non-empty sectors list.")
    if not isinstance(planned, list) or not planned:
        raise ValueError("Soil-water plan must contain a non-empty sectors list.")
    if not isinstance(calendar_days, list):
        raise ValueError("Irrigation calendar must contain a calendar list.")
    if not isinstance(sensor_decisions, dict):
        raise ValueError("Irrigation calendar sensor decisions must be a sector mapping.")
    if any(
        not isinstance(name, str) or not name.strip()
        for name in sensor_decisions
    ):
        raise ValueError("Irrigation calendar sensor decision keys must be non-empty sector names.")
    invalid_sensor_decisions = {
        name: decision
        for name, decision in sensor_decisions.items()
        if decision not in ("irrigate", "monitor", "verify_sensor", "hold")
    }
    if invalid_sensor_decisions:
        raise ValueError(
            "Irrigation calendar sensor decisions must be 'irrigate', 'monitor', 'verify_sensor', or 'hold'."
        )

    planned_by_name = {}
    for item in planned:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            raise ValueError("Every planned sector must have a valid name.")
        if item["name"] in planned_by_name:
            raise ValueError("Soil-water plan sector names must be unique.")
        planned_by_name[item["name"]] = item

    unknown_sensor_sectors = set(sensor_decisions) - set(planned_by_name)
    if unknown_sensor_sectors:
        raise ValueError(
            "Irrigation calendar sensor decisions contain unknown sectors: "
            + ", ".join(sorted(unknown_sensor_sectors))
        )

    events_by_sector = {}
    for day in calendar_days:
        if not isinstance(day, dict):
            raise ValueError("Every calendar day must be an object.")
        day_number = day.get("day")
        for event in day.get("sectors", []):
            if not isinstance(event, dict) or not isinstance(event.get("name"), str):
                raise ValueError("Every calendar event must identify a sector.")
            events_by_sector.setdefault(event["name"], []).append(day_number)

    rows = []
    seen = set()
    warnings = []
    for item in designed:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            raise ValueError("Every designed sector must have a valid name.")
        name = item["name"]
        if name in seen:
            raise ValueError("Designed sector names must be unique.")
        seen.add(name)
        if name not in planned_by_name:
            raise ValueError(f"Missing soil-water plan for sector '{name}'.")
        analysis = item.get("analysis")
        if not isinstance(analysis, dict):
            raise ValueError(f"Sector '{name}' is missing its hydraulic analysis.")
        duty = analysis.get("design_duty", {})
        npsh = analysis.get("npsh_analysis")
        planned_item = planned_by_name[name]
        trigger = planned_item.get("soil_water_trigger", {}).get("irrigation", {})
        checks = {
            "pump_flow_matches_design": duty.get("operating_flow_matches_sector_design"),
            "emitters_within_pressure_range": duty.get("all_emitters_within_pressure_range"),
            "npsh_requirement_met": (
                npsh.get("meets_npsh_requirement") if isinstance(npsh, dict) else None
            ),
        }
        known_checks = [value for value in checks.values() if value is not None]
        hydraulic_status = (
            "failed" if any(value is False for value in known_checks)
            else "passed" if known_checks and len(known_checks) == len(checks)
            else "partially_assessed" if known_checks
            else "not_assessed"
        )
        if checks["pump_flow_matches_design"] is False:
            warnings.append(f"{name}: pump operating flow differs from sector design flow.")
        if checks["emitters_within_pressure_range"] is False:
            warnings.append(f"{name}: one or more emitters fall outside the specified pressure range.")
        if checks["npsh_requirement_met"] is False:
            warnings.append(f"{name}: available NPSH does not meet the pump requirement.")
        elif checks["npsh_requirement_met"] is None:
            warnings.append(f"{name}: NPSH suitability was not assessed.")

        rows.append({
            "name": name,
            "design_flow_lph": duty.get("sector_design_flow_lph"),
            "operating_flow_m3_s": duty.get("operating_flow_m3_s"),
            "flow_difference_percent": duty.get("flow_difference_percent"),
            "hydraulic_checks": checks,
            "hydraulic_status": hydraulic_status,
            "estimated_refill_volume_l": trigger.get("gross_application_volume_l"),
            "estimated_runtime_hours": planned_item.get("estimated_runtime_hours"),
            "estimated_interval_days": trigger.get("estimated_interval_days"),
            "sensor_decision": sensor_decisions.get(name, "irrigate"),
            "irrigation_withheld_by_sensor": sensor_decisions.get(name, "irrigate") in (
                "verify_sensor", "hold"
            ),
            "scheduled_irrigation_days": events_by_sector.get(name, []),
        })

    missing_plans = set(planned_by_name) - seen
    if missing_plans:
        raise ValueError("Soil-water plan contains unknown sectors: " + ", ".join(sorted(missing_plans)))

    soil_summary = soil_water_plan.get("summary", {})
    calendar_summary = irrigation_calendar.get("summary", {})
    design_summary = sector_design.get("summary", {})
    failed = sum(row["hydraulic_status"] == "failed" for row in rows)
    passed = sum(row["hydraulic_status"] == "passed" for row in rows)
    partial = sum(row["hydraulic_status"] == "partially_assessed" for row in rows)
    not_assessed = sum(row["hydraulic_status"] == "not_assessed" for row in rows)
    if failed:
        overall_status = "failed"
    elif partial or not_assessed:
        overall_status = "partially_assessed"
    else:
        overall_status = "passed"

    if soil_summary.get("fits_available_runtime") is False:
        warnings.append("Combined sequential refill runtime exceeds the daily runtime capacity.")
    overloaded_days = calendar_summary.get("overloaded_days", [])
    if overloaded_days:
        warnings.append("Calendar overload on day(s): " + ", ".join(map(str, overloaded_days)) + ".")
    if not calendar_summary.get("all_days_fit_available_runtime", True):
        warnings.append("One or more calendar days exceed the available runtime.")
    if any(decision == "verify_sensor" for decision in sensor_decisions.values()):
        warnings.append("Sensor verification is required before irrigation in one or more sectors.")
    if any(decision == "hold" for decision in sensor_decisions.values()):
        warnings.append("Irrigation is on hold in one or more sectors pending drainage review.")
    if any(decision == "monitor" for decision in sensor_decisions.values()):
        warnings.append("One or more sectors are assigned a soil-moisture monitoring decision. A first due event inside the planning horizon is skipped.")

    return {
        "overall_hydraulic_status": overall_status,
        "sector_count": len(rows),
        "hydraulic_status_counts": {
            "passed": passed,
            "failed": failed,
            "partially_assessed": partial,
            "not_assessed": not_assessed,
        },
        "all_sectors_meet_flow_match": (
            design_summary.get("sectors_meeting_flow_match") == len(rows)
        ),
        "all_sectors_meet_emitter_pressure_range": (
            design_summary.get("sectors_with_all_emitters_in_pressure_range") == len(rows)
        ),
        "soil_water_plan_fits_daily_runtime": soil_summary.get("fits_available_runtime"),
        "calendar_fits_daily_runtime": calendar_summary.get("all_days_fit_available_runtime"),
        "total_sequential_runtime_hours": soil_summary.get("total_sequential_runtime_hours"),
        "shortest_irrigation_interval_days": soil_summary.get("shortest_estimated_irrigation_interval_days"),
        "longest_irrigation_interval_days": soil_summary.get("longest_estimated_irrigation_interval_days"),
        "total_calendar_events": calendar_summary.get("total_irrigation_events"),
        "initial_events_skipped_by_sensor_decision": calendar_summary.get(
            "initial_events_skipped_by_sensor_decision", 0
        ),
        "sectors_withheld_by_sensor_decision": sum(
            decision in ("verify_sensor", "hold")
            for decision in sensor_decisions.values()
        ),
        "sectors_monitoring_by_sensor_decision": sum(
            decision == "monitor" for decision in sensor_decisions.values()
        ),
        "overloaded_days": overloaded_days,
        "sectors": rows,
        "warnings": warnings,
        "interpretation": [
            "Partially assessed means one or more required checks, such as NPSH, were not supplied.",
            "A passed status covers the checks represented in the input data and does not replace field commissioning.",
            "Calendar overloads are reported on their due days and are not automatically rescheduled.",
        ],
    }



def plan_daily_irrigation_from_salinity(
    sector_design,
    crops_by_sector,
    et0_mm_day,
    irrigation_water_ec_ds_m,
    crop_max_soil_ec_ds_m_by_sector,
    available_runtime_hours_per_day,
    application_efficiency_percent=90.0,
    effective_rainfall_mm_day=0.0,
    crop_specific_thresholds=False,
    target_yield_percent=90,
):
    """
    Build a daily crop-water and sequential sector plan with drip leaching.

    The default path preserves the legacy single-threshold-per-sector method.
    Set crop_specific_thresholds=True to calculate leaching separately for
    each crop using its FAO ECe profile or an explicit target_ece_ds_m.
    """
    from .leaching import calculate_drip_leaching_requirement

    if not isinstance(sector_design, dict):
        raise ValueError("Sector design must be a dictionary.")
    sectors = sector_design.get("sectors")
    if not isinstance(sectors, list) or not sectors:
        raise ValueError("Sector design must contain a non-empty sectors list.")
    if not isinstance(crops_by_sector, dict):
        raise ValueError("Crops by sector must be a dictionary.")
    if not isinstance(crop_specific_thresholds, bool):
        raise ValueError("Crop-specific threshold mode must be a boolean.")
    if not crop_specific_thresholds and not isinstance(
        crop_max_soil_ec_ds_m_by_sector, dict
    ):
        raise ValueError("Crop salinity thresholds must be a dictionary.")

    names = []
    for index, item in enumerate(sectors, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Sector {index} must be a dictionary.")
        name = item.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"Sector {index} must have a non-empty name.")
        names.append(name)
    if len(set(names)) != len(names):
        raise ValueError("Designed sector names must be unique.")
    if set(crops_by_sector) != set(names):
        raise ValueError("Crop groups must match the designed sector names exactly.")
    if not crop_specific_thresholds and set(crop_max_soil_ec_ds_m_by_sector) != set(names):
        raise ValueError("Crop salinity thresholds must match designed sector names exactly.")

    crop_results = {}
    leaching_results = {}
    daily_requirements_l = {}
    for item in sectors:
        name = item["name"]
        crop_inputs = crops_by_sector[name]
        crop_result = calculate_crop_water_requirements(
            crops=crop_inputs,
            et0_mm_day=et0_mm_day,
            application_efficiency_percent=100.0,
            effective_rainfall_mm_day=effective_rainfall_mm_day,
        )
        area = crop_result["summary"]["total_area_m2"]
        net_volume_l = crop_result["summary"]["net_crop_water_requirement_l_day"]
        net_depth_mm = net_volume_l / area
        try:
            flow_lph = float(item["analysis"]["design_duty"]["sector_design_flow_lph"])
        except (KeyError, TypeError, ValueError, OverflowError):
            raise ValueError(f"Sector '{name}' is missing a valid design flow.") from None
        if not math.isfinite(flow_lph) or flow_lph <= 0:
            raise ValueError(f"Sector '{name}' design flow must be positive and finite.")

        if crop_specific_thresholds:
            from .crop_salinity import calculate_crop_specific_drip_leaching_plan

            crop_salinity = calculate_crop_specific_drip_leaching_plan(
                ecw_ds_m=irrigation_water_ec_ds_m,
                crops=[
                    {
                        "name": crop["name"],
                        **(
                            {"target_ece_ds_m": crop["target_ece_ds_m"]}
                            if "target_ece_ds_m" in crop else {}
                        ),
                    }
                    for crop in crop_inputs
                ],
                target_yield_percent=target_yield_percent,
            )
            crop_salinity_by_name = {
                crop["name"]: crop for crop in crop_salinity["crops"]
            }
            crop_leaching = []
            total_net_with_leaching_l = 0.0
            total_gross_l = 0.0
            for crop_water in crop_result["crops"]:
                salinity = crop_salinity_by_name[crop_water["name"]]
                fraction = salinity["required_leaching_fraction"]
                if fraction is None or fraction >= 1.0:
                    raise ValueError(
                        f"Crop '{crop_water['name']}' has an unworkable leaching fraction."
                    )
                crop_plan = calculate_drip_leaching_requirement(
                    irrigation_water_ec_ds_m=irrigation_water_ec_ds_m,
                    crop_max_soil_ec_ds_m=salinity["target_root_zone_ece_ds_m"],
                    net_irrigation_depth_mm=crop_water["net_irrigation_depth_mm_day"],
                    irrigated_area_m2=crop_water["area_m2"],
                    application_efficiency_percent=application_efficiency_percent,
                    sector_flow_lph=flow_lph,
                )
                crop_leaching.append({
                    "name": crop_water["name"],
                    "salinity_profile": salinity,
                    "leaching_plan": crop_plan,
                })
                total_net_with_leaching_l += crop_plan["application"]["net_application_volume_l"]
                total_gross_l += crop_plan["application"]["gross_application_volume_l"]

            leaching = {
                "method": "crop_specific_fao_high_frequency_drip_leaching",
                "crop_plans": crop_leaching,
                "application": {
                    "irrigated_area_m2": area,
                    "application_efficiency_percent": float(application_efficiency_percent),
                    "net_application_volume_l": total_net_with_leaching_l,
                    "gross_application_volume_l": total_gross_l,
                    "sector_flow_lph": flow_lph,
                    "estimated_runtime_hours": total_gross_l / flow_lph,
                    "estimated_runtime_minutes": total_gross_l / flow_lph * 60.0,
                },
                "summary": {
                    "crop_count": len(crop_leaching),
                    "net_volume_including_leaching_l": total_net_with_leaching_l,
                    "gross_application_volume_l": total_gross_l,
                },
            }
            daily_requirements_l[name] = total_gross_l
        else:
            leaching = calculate_drip_leaching_requirement(
                irrigation_water_ec_ds_m=irrigation_water_ec_ds_m,
                crop_max_soil_ec_ds_m=crop_max_soil_ec_ds_m_by_sector[name],
                net_irrigation_depth_mm=net_depth_mm,
                irrigated_area_m2=area,
                application_efficiency_percent=application_efficiency_percent,
                sector_flow_lph=flow_lph,
            )
            daily_requirements_l[name] = leaching["application"]["gross_application_volume_l"]

        crop_results[name] = crop_result
        leaching_results[name] = leaching

    schedule = schedule_irrigation_sectors(
        sector_design=sector_design,
        daily_water_requirements_l=daily_requirements_l,
        available_runtime_hours_per_day=available_runtime_hours_per_day,
    )
    return {
        "method": (
            "crop_specific_crop_water_with_fao_drip_leaching_and_sector_schedule"
            if crop_specific_thresholds
            else "crop_water_demand_with_fao_high_frequency_drip_leaching_and_sector_schedule"
        ),
        "crop_specific_thresholds": crop_specific_thresholds,
        "target_yield_percent": target_yield_percent if crop_specific_thresholds else None,
        "et0_mm_day": float(et0_mm_day),
        "irrigation_water_ec_ds_m": float(irrigation_water_ec_ds_m),
        "application_efficiency_percent": float(application_efficiency_percent),
        "crop_water_by_sector": crop_results,
        "leaching_by_sector": leaching_results,
        "daily_irrigation_requirements_l": daily_requirements_l,
        "schedule": schedule,
        "limitations": [
            "Crop-specific mode uses FAO ECe profiles where available. Crops without a built-in profile require a documented target_ece_ds_m on the crop entry.",
            "The FAO high-frequency drip equation is a screening estimate and assumes adequate drainage and long-term salt balance.",
            "ET0, crop coefficients, crop areas, irrigation-water EC, and crop ECe thresholds must represent the site and current conditions.",
            "Effective rainfall is user-supplied as water entering the root zone.",
            "The plan does not model soil texture, wetted fraction, groundwater contribution, or spatial salt distribution.",
            "Sector operation is sequential at the design flow. Verify water and soil salinity and drainage before field use.",
        ],
    }

def analyze_salinity_sensitivity(
    sector_design,
    crops_by_sector,
    et0_mm_day,
    irrigation_water_ec_scenarios_ds_m,
    crop_max_soil_ec_ds_m_by_sector,
    available_runtime_hours_per_day,
    application_efficiency_percent=90.0,
    effective_rainfall_mm_day=0.0,
    crop_specific_thresholds=False,
    target_yield_percent=90,
):
    """
    Compare daily irrigation plans across user-defined irrigation-water EC
    scenarios. Scenarios are independent steady daily screening calculations;
    the first EC value is the reference for reported volume and runtime deltas.
    """
    if not isinstance(irrigation_water_ec_scenarios_ds_m, (list, tuple)):
        raise ValueError("EC scenarios must be a list or tuple.")
    if len(irrigation_water_ec_scenarios_ds_m) < 2:
        raise ValueError("At least two EC scenarios are required.")

    scenarios = []
    seen = set()
    for index, raw_ec in enumerate(irrigation_water_ec_scenarios_ds_m, start=1):
        if (
            not isinstance(raw_ec, (int, float))
            or isinstance(raw_ec, bool)
            or not math.isfinite(raw_ec)
            or raw_ec < 0
        ):
            raise ValueError(f"EC scenario {index} must be finite and non-negative.")
        ec = float(raw_ec)
        if ec in seen:
            raise ValueError("EC scenarios must contain unique values.")
        seen.add(ec)
        plan = plan_daily_irrigation_from_salinity(
            sector_design=sector_design,
            crops_by_sector=crops_by_sector,
            et0_mm_day=et0_mm_day,
            irrigation_water_ec_ds_m=ec,
            crop_max_soil_ec_ds_m_by_sector=crop_max_soil_ec_ds_m_by_sector,
            available_runtime_hours_per_day=available_runtime_hours_per_day,
            application_efficiency_percent=application_efficiency_percent,
            effective_rainfall_mm_day=effective_rainfall_mm_day,
            crop_specific_thresholds=crop_specific_thresholds,
            target_yield_percent=target_yield_percent,
        )
        summary = plan["schedule"]["summary"]
        scenarios.append({
            "irrigation_water_ec_ds_m": ec,
            "daily_irrigation_volume_l": summary["total_daily_water_requirement_l"],
            "daily_runtime_hours": summary["total_runtime_hours"],
            "fits_available_runtime": summary["fits_available_runtime"],
            "plan": plan,
        })

    reference = scenarios[0]
    reference_volume = reference["daily_irrigation_volume_l"]
    reference_runtime = reference["daily_runtime_hours"]
    for scenario in scenarios:
        scenario["additional_daily_volume_vs_reference_l"] = (
            scenario["daily_irrigation_volume_l"] - reference_volume
        )
        scenario["additional_runtime_vs_reference_hours"] = (
            scenario["daily_runtime_hours"] - reference_runtime
        )

    return {
        "method": "independent_daily_drip_salinity_scenario_comparison",
        "reference_ec_ds_m": reference["irrigation_water_ec_ds_m"],
        "scenario_count": len(scenarios),
        "scenarios": scenarios,
        "summary": {
            "minimum_daily_volume_l": min(
                item["daily_irrigation_volume_l"] for item in scenarios
            ),
            "maximum_daily_volume_l": max(
                item["daily_irrigation_volume_l"] for item in scenarios
            ),
            "maximum_daily_runtime_hours": max(
                item["daily_runtime_hours"] for item in scenarios
            ),
            "scenarios_exceeding_runtime_capacity": [
                item["irrigation_water_ec_ds_m"]
                for item in scenarios
                if not item["fits_available_runtime"]
            ],
        },
        "limitations": [
            "Each EC scenario is an independent steady daily screening calculation, not a seasonal salt-balance simulation.",
            "The FAO high-frequency drip leaching estimate assumes adequate drainage and does not represent soil texture, wetted fraction, groundwater, or spatial salt distribution.",
            "The first supplied EC value is the comparison reference. Scenario order does not imply likelihood or forecast probability.",
            "Use measured irrigation-water EC and locally appropriate crop ECe thresholds. Validate drainage and soil salinity in the field.",
        ],
    }



def compare_soil_water_and_salinity_plans(
    soil_water_plan,
    salinity_plan,
    relative_tolerance_percent=10.0,
):
    """
    Reconcile independent soil-water refill and salinity-adjusted daily plans.

    Soil-water refill volume is converted to an average daily indicator by
    dividing it by the estimated irrigation interval. This is a comparison
    only: the two source plans retain their original calculations and are
    never added together.
    """
    if not isinstance(soil_water_plan, dict):
        raise ValueError("Soil-water plan must be a dictionary.")
    if not isinstance(salinity_plan, dict):
        raise ValueError("Salinity plan must be a dictionary.")
    if (
        not isinstance(relative_tolerance_percent, (int, float))
        or isinstance(relative_tolerance_percent, bool)
        or not math.isfinite(relative_tolerance_percent)
        or relative_tolerance_percent < 0
        or relative_tolerance_percent >= 100
    ):
        raise ValueError("Relative tolerance must be finite and from 0 up to, but not including, 100 percent.")

    soil_sectors = soil_water_plan.get("sectors")
    salinity_sectors = salinity_plan.get("schedule", {}).get("sectors")
    if not isinstance(soil_sectors, list) or not soil_sectors:
        raise ValueError("Soil-water plan must contain a non-empty sectors list.")
    if not isinstance(salinity_sectors, list) or not salinity_sectors:
        raise ValueError("Salinity plan schedule must contain a non-empty sectors list.")

    def index_sectors(items, label):
        indexed = {}
        for index, item in enumerate(items, start=1):
            if not isinstance(item, dict):
                raise ValueError(f"{label} sector {index} must be an object.")
            name = item.get("name")
            if not isinstance(name, str) or not name.strip() or name in indexed:
                raise ValueError(f"{label} sector names must be non-empty and unique.")
            indexed[name] = item
        return indexed

    soil_by_name = index_sectors(soil_sectors, "Soil-water")
    salinity_by_name = index_sectors(salinity_sectors, "Salinity")
    if set(soil_by_name) != set(salinity_by_name):
        raise ValueError("Soil-water and salinity plans must contain the same sector names.")

    comparisons = []
    for name in sorted(soil_by_name):
        soil = soil_by_name[name]
        salinity = salinity_by_name[name]
        try:
            irrigation = soil["soil_water_trigger"]["irrigation"]
            refill_volume = float(irrigation["gross_application_volume_l"])
            interval_days = float(irrigation["estimated_interval_days"])
            refill_runtime = float(soil["estimated_runtime_hours"])
            salinity_volume = float(salinity["daily_water_requirement_l"])
            salinity_runtime = float(salinity["runtime_hours"])
        except (KeyError, TypeError, ValueError, OverflowError):
            raise ValueError(
                f"Sector '{name}' is missing comparable soil-water or salinity plan values."
            ) from None

        values = (refill_volume, interval_days, refill_runtime, salinity_volume, salinity_runtime)
        if any(not math.isfinite(value) for value in values):
            raise ValueError(f"Sector '{name}' comparison values must be finite.")
        if refill_volume < 0 or refill_runtime < 0 or salinity_volume < 0 or salinity_runtime < 0:
            raise ValueError(f"Sector '{name}' water volumes and runtimes must be non-negative.")
        if interval_days <= 0:
            raise ValueError(f"Sector '{name}' soil-water interval must be positive.")

        soil_daily_average = refill_volume / interval_days
        soil_daily_runtime_average = refill_runtime / interval_days
        volume_difference = salinity_volume - soil_daily_average
        runtime_difference = salinity_runtime - soil_daily_runtime_average
        if soil_daily_average > 0:
            volume_difference_percent = volume_difference / soil_daily_average * 100.0
        else:
            volume_difference_percent = 0.0 if salinity_volume == 0 else None
        if soil_daily_runtime_average > 0:
            runtime_difference_percent = runtime_difference / soil_daily_runtime_average * 100.0
        else:
            runtime_difference_percent = 0.0 if salinity_runtime == 0 else None

        if volume_difference_percent is None:
            status = "not_comparable_zero_soil_water_average"
        elif volume_difference_percent > relative_tolerance_percent:
            status = "salinity_daily_demand_higher"
        elif volume_difference_percent < -relative_tolerance_percent:
            status = "salinity_daily_demand_lower"
        else:
            status = "within_relative_tolerance"

        sensor_decision = salinity.get("sensor_decision")
        sensor_gate_status = salinity.get("sensor_gate_status", "not_assessed")
        if sensor_decision == "verify_sensor" or sensor_gate_status == "withheld_sensor_verification":
            operational_status = "withheld_sensor_verification"
        elif sensor_decision == "hold" or sensor_gate_status == "withheld_drainage_review":
            operational_status = "withheld_drainage_review"
        elif sensor_decision == "monitor" or sensor_gate_status == "monitoring_required":
            operational_status = "monitoring_required"
        elif sensor_decision in (None, "not_supplied") or sensor_gate_status == "sensor_data_not_supplied":
            operational_status = "sensor_data_not_supplied"
        else:
            operational_status = "screening_only_not_execution_authorization"

        comparisons.append({
            "name": name,
            "operational_status": operational_status,
            "sensor_decision": sensor_decision or "not_supplied",
            "sensor_gate_status": sensor_gate_status,
            "soil_water_refill_volume_l": refill_volume,
            "soil_water_interval_days": interval_days,
            "soil_water_average_daily_volume_l": soil_daily_average,
            "soil_water_average_daily_runtime_hours": soil_daily_runtime_average,
            "salinity_daily_water_requirement_l": salinity_volume,
            "salinity_daily_runtime_hours": salinity_runtime,
            "daily_volume_difference_l": volume_difference,
            "daily_volume_difference_percent": volume_difference_percent,
            "daily_runtime_difference_hours": runtime_difference,
            "daily_runtime_difference_percent": runtime_difference_percent,
            "status": status,
        })

    return {
        "method": "independent_soil_water_and_salinity_plan_reconciliation",
        "relative_tolerance_percent": float(relative_tolerance_percent),
        "sectors": comparisons,
        "summary": {
            "sector_count": len(comparisons),
            "salinity_daily_demand_higher_count": sum(
                item["status"] == "salinity_daily_demand_higher" for item in comparisons
            ),
            "salinity_daily_demand_lower_count": sum(
                item["status"] == "salinity_daily_demand_lower" for item in comparisons
            ),
            "within_relative_tolerance_count": sum(
                item["status"] == "within_relative_tolerance" for item in comparisons
            ),
            "not_comparable_count": sum(
                item["status"] == "not_comparable_zero_soil_water_average" for item in comparisons
            ),
            "withheld_sensor_verification_count": sum(
                item["operational_status"] == "withheld_sensor_verification" for item in comparisons
            ),
            "withheld_drainage_review_count": sum(
                item["operational_status"] == "withheld_drainage_review" for item in comparisons
            ),
            "monitoring_required_count": sum(
                item["operational_status"] == "monitoring_required" for item in comparisons
            ),
            "sensor_data_not_supplied_count": sum(
                item["operational_status"] == "sensor_data_not_supplied" for item in comparisons
            ),
            "screening_only_count": sum(
                item["operational_status"] == "screening_only_not_execution_authorization" for item in comparisons
            ),
        },
        "interpretation": [
            "Soil-water average daily volume equals gross refill volume divided by its estimated interval.",
            "The comparison is diagnostic and does not replace either source plan or alter the irrigation calendar.",
            "Differences reflect distinct model inputs and assumptions, including root-zone storage, crop mix, leaching, and application efficiency.",
            "Do not add the two plan volumes. Validate crop areas, root depth, wetted fraction, application efficiency, soil moisture, and drainage before changing field runtime.",
        ],
    }
