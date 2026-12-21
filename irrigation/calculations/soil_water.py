"""
Soil-water storage and irrigation-trigger calculations.

The module uses the FAO-56 total available water and readily available
water concepts. Inputs are site- and crop-specific measurements or estimates.
"""

import math


def _positive_finite(value, label, allow_zero=False):
    if (
        not isinstance(value, (int, float))
        or isinstance(value, bool)
        or not math.isfinite(value)
        or (value < 0 if allow_zero else value <= 0)
    ):
        qualifier = "non-negative" if allow_zero else "positive"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return float(value)


def calculate_irrigation_trigger(
    field_capacity_vwc,
    wilting_point_vwc,
    root_depth_m,
    depletion_fraction,
    crop_et_mm_day,
    irrigated_area_m2,
    application_efficiency_percent,
    sector_flow_lph,
    leaching_fraction=0.0,
):
    """
    Estimate irrigation trigger interval and refill runtime from root-zone water.

    Volumetric soil-water contents are fractions (m3/m3), not percentages.
    Irrigation is triggered when RAW is depleted and refills that depletion.

    leaching_fraction is the intentional fraction of root-zone infiltrated
    irrigation water that drains below the root zone. Application efficiency
    must exclude this intentional leaching water to avoid double counting.
    The interval is based on crop ET and soil-water depletion; leaching
    increases the refill depth and runtime, not the depletion interval.
    """
    fc = _positive_finite(field_capacity_vwc, "Field capacity", allow_zero=True)
    wp = _positive_finite(wilting_point_vwc, "Wilting point", allow_zero=True)
    if fc > 1 or wp > 1 or fc <= wp:
        raise ValueError(
            "Soil water contents must satisfy 0 <= wilting point < field capacity <= 1."
        )

    root_depth = _positive_finite(root_depth_m, "Root depth")
    p = _positive_finite(depletion_fraction, "Depletion fraction")
    if p > 1:
        raise ValueError("Depletion fraction must not exceed 1.")

    etc = _positive_finite(crop_et_mm_day, "Crop ET")
    area = _positive_finite(irrigated_area_m2, "Irrigated area")
    efficiency = _positive_finite(
        application_efficiency_percent, "Application efficiency"
    )
    if efficiency > 100:
        raise ValueError("Application efficiency must not exceed 100 percent.")
    flow = _positive_finite(sector_flow_lph, "Sector flow")
    lr = _positive_finite(leaching_fraction, "Leaching fraction", allow_zero=True)
    if lr >= 1:
        raise ValueError("Leaching fraction must be less than 1.")

    taw_mm = 1000.0 * (fc - wp) * root_depth
    raw_mm = p * taw_mm
    interval_days = raw_mm / etc
    root_zone_infiltration_mm = raw_mm / (1.0 - lr)
    leaching_depth_mm = root_zone_infiltration_mm - raw_mm
    gross_depth_mm = root_zone_infiltration_mm / (efficiency / 100.0)
    net_volume_l = raw_mm * area
    root_zone_infiltration_volume_l = root_zone_infiltration_mm * area
    gross_volume_l = gross_depth_mm * area
    runtime_hours = gross_volume_l / flow

    return {
        "method": "FAO56_TAW_RAW_irrigation_trigger_with_optional_leaching",
        "soil_water": {
            "field_capacity_vwc": fc,
            "wilting_point_vwc": wp,
            "available_water_capacity_m3_m3": fc - wp,
            "root_depth_m": root_depth,
            "total_available_water_mm": taw_mm,
            "depletion_fraction": p,
            "readily_available_water_mm": raw_mm,
        },
        "irrigation": {
            "crop_et_mm_day": etc,
            "estimated_interval_days": interval_days,
            "net_refill_depth_mm": raw_mm,
            "leaching_fraction": lr,
            "intentional_leaching_depth_mm": leaching_depth_mm,
            "root_zone_infiltration_depth_mm": root_zone_infiltration_mm,
            "gross_application_depth_mm": gross_depth_mm,
            "irrigated_area_m2": area,
            "net_refill_volume_l": net_volume_l,
            "root_zone_infiltration_volume_l": root_zone_infiltration_volume_l,
            "gross_application_volume_l": gross_volume_l,
            "application_efficiency_percent": efficiency,
            "sector_flow_lph": flow,
            "estimated_runtime_hours": runtime_hours,
            "estimated_runtime_minutes": runtime_hours * 60.0,
        },
        "limitations": [
            "The estimate assumes irrigation starts at RAW depletion and refills the root-zone depletion to field capacity.",
            "Soil-water contents, effective root depth, depletion fraction, and crop ET must represent the crop and site.",
            "The calculation assumes uniform soil and root distribution across the entered irrigated area.",
            "The wetted fraction of drip irrigation, rainfall, runoff, capillary rise, groundwater contribution, and spatial salt redistribution are not modeled.",
            "The leaching fraction is an explicit user input. The function does not derive it from ECw or crop tolerance.",
            "Application efficiency must exclude intentional leaching losses; otherwise leaching would be counted twice.",
            "The interval is a planning estimate. Check soil moisture and adjust for field conditions.",
        ],
    }


def assess_soil_moisture_trigger(
    measured_vwc,
    field_capacity_vwc,
    wilting_point_vwc,
    root_depth_m,
    depletion_fraction,
):
    """
    Compare measured root-zone water content with the FAO-56 RAW trigger.

    measured_vwc must represent a root-zone average (m3/m3). A point sensor
    reading is not representative of the whole root zone unless the user
    establishes that relationship through field calibration.
    """
    measured = _positive_finite(measured_vwc, "Measured soil-water content", allow_zero=True)
    fc = _positive_finite(field_capacity_vwc, "Field capacity", allow_zero=True)
    wp = _positive_finite(wilting_point_vwc, "Wilting point", allow_zero=True)
    if measured > 1:
        raise ValueError("Measured soil-water content must not exceed 1.")
    if fc > 1 or wp > 1 or fc <= wp:
        raise ValueError(
            "Soil water contents must satisfy 0 <= wilting point < field capacity <= 1."
        )

    depth = _positive_finite(root_depth_m, "Root depth")
    fraction = _positive_finite(depletion_fraction, "Depletion fraction")
    if fraction > 1:
        raise ValueError("Depletion fraction must not exceed 1.")

    taw_mm = 1000.0 * (fc - wp) * depth
    raw_mm = fraction * taw_mm
    signed_depletion_mm = 1000.0 * (fc - measured) * depth
    depletion_mm = max(0.0, signed_depletion_mm)
    remaining_raw_mm = max(0.0, raw_mm - depletion_mm)
    beyond_raw_mm = max(0.0, depletion_mm - raw_mm)
    trigger_reached = depletion_mm >= raw_mm - 1e-9
    if measured > fc:
        moisture_condition = "above_field_capacity"
        recommendation = "hold_irrigation_and_check_drainage"
    elif measured <= wp:
        moisture_condition = "below_wilting_point"
        recommendation = "verify_sensor_and_assess_crop_stress_before_irrigation"
    elif trigger_reached:
        moisture_condition = "irrigation_threshold_reached"
        recommendation = "irrigate"
    else:
        moisture_condition = "within_available_water"
        recommendation = "continue_monitoring"

    return {
        "method": "FAO56_measured_root_zone_depletion_vs_RAW",
        "soil_water": {
            "measured_vwc": measured,
            "field_capacity_vwc": fc,
            "wilting_point_vwc": wp,
            "root_depth_m": depth,
            "total_available_water_mm": taw_mm,
            "depletion_fraction": fraction,
            "readily_available_water_mm": raw_mm,
            "measured_depletion_mm": depletion_mm,
            "measured_depletion_percent_of_TAW": (
                100.0 * depletion_mm / taw_mm
            ),
            "remaining_depletion_before_trigger_mm": remaining_raw_mm,
            "depletion_beyond_trigger_mm": beyond_raw_mm,
            "water_above_field_capacity_mm": max(0.0, -signed_depletion_mm),
        },
        "soil_condition": {
            "status": moisture_condition,
            "water_above_field_capacity_mm": max(0.0, -signed_depletion_mm),
            "below_wilting_point": measured < wp,
            "at_or_below_wilting_point": measured <= wp,
            "above_field_capacity": measured > fc,
        },
        "decision": {
            "irrigation_trigger_reached": trigger_reached,
            "status": (
                "verify_sensor"
                if moisture_condition == "below_wilting_point"
                else "irrigate" if trigger_reached else "monitor"
            ),
            "recommendation": recommendation,
            "reason": (
                "Measured VWC is at or below the wilting point. Verify sensor calibration and assess crop stress."
                if moisture_condition == "below_wilting_point"
                else "Measured root-zone depletion has reached or exceeded RAW."
                if trigger_reached
                else "Measured root-zone depletion is still below RAW."
            ),
        },
        "limitations": [
            "Measured VWC must represent the effective root-zone average, not an uncalibrated point reading.",
            "The calculation assumes uniform soil-water content and effective root depth.",
            "Check multiple representative locations and depths in drip-irrigated soil before acting on a single sensor value.",
            "The trigger does not calculate refill volume, irrigation runtime, rainfall contribution, or salinity leaching.",
        ],
    }



def plan_irrigation_from_measured_soil_moisture(
    measured_vwc,
    field_capacity_vwc,
    wilting_point_vwc,
    root_depth_m,
    depletion_fraction,
    irrigated_area_m2,
    application_efficiency_percent,
    sector_flow_lph,
    leaching_fraction=0.0,
):
    """
    Assess a measured root-zone VWC and calculate refill only when RAW is reached.

    Net refill restores the measured root-zone deficit to field capacity.
    Intentional leaching is added as a fraction of infiltrated water. Application
    efficiency must exclude this intentional drainage to avoid double counting.
    """
    assessment = assess_soil_moisture_trigger(
        measured_vwc=measured_vwc,
        field_capacity_vwc=field_capacity_vwc,
        wilting_point_vwc=wilting_point_vwc,
        root_depth_m=root_depth_m,
        depletion_fraction=depletion_fraction,
    )
    area = _positive_finite(irrigated_area_m2, "Irrigated area")
    efficiency = _positive_finite(
        application_efficiency_percent, "Application efficiency"
    )
    if efficiency > 100:
        raise ValueError("Application efficiency must not exceed 100 percent.")
    flow = _positive_finite(sector_flow_lph, "Sector flow")
    lr = _positive_finite(leaching_fraction, "Leaching fraction", allow_zero=True)
    if lr >= 1:
        raise ValueError("Leaching fraction must be less than 1.")

    should_irrigate = assessment["decision"]["status"] == "irrigate"
    net_refill_mm = (
        assessment["soil_water"]["measured_depletion_mm"] if should_irrigate else 0.0
    )
    root_zone_infiltration_mm = net_refill_mm / (1.0 - lr)
    leaching_depth_mm = root_zone_infiltration_mm - net_refill_mm
    gross_depth_mm = root_zone_infiltration_mm / (efficiency / 100.0)
    net_volume_l = net_refill_mm * area
    infiltration_volume_l = root_zone_infiltration_mm * area
    gross_volume_l = gross_depth_mm * area
    runtime_hours = gross_volume_l / flow

    assessment["irrigation_plan"] = {
        "status": (
            "scheduled"
            if should_irrigate
            else "requires_sensor_verification"
            if assessment["decision"]["status"] == "verify_sensor"
            else "not_due"
        ),
        "recommendation": assessment["decision"]["recommendation"],
        "net_refill_depth_mm": net_refill_mm,
        "leaching_fraction": lr,
        "intentional_leaching_depth_mm": leaching_depth_mm,
        "root_zone_infiltration_depth_mm": root_zone_infiltration_mm,
        "gross_application_depth_mm": gross_depth_mm,
        "irrigated_area_m2": area,
        "net_refill_volume_l": net_volume_l,
        "root_zone_infiltration_volume_l": infiltration_volume_l,
        "gross_application_volume_l": gross_volume_l,
        "application_efficiency_percent": efficiency,
        "sector_flow_lph": flow,
        "estimated_runtime_hours": runtime_hours,
        "estimated_runtime_minutes": runtime_hours * 60.0,
    }
    assessment["limitations"].extend([
        "The refill restores the measured root-zone deficit to field capacity; it does not add a separate refill of RAW.",
        "Leaching fraction is an explicit input and is not inferred from irrigation-water or soil salinity.",
        "Application efficiency must exclude intentional leaching losses.",
    ])
    return assessment



def map_soil_moisture_assessments_to_sector_decisions(assessments_by_sector):
    """
    Convert completed root-zone moisture assessments into calendar decisions.

    Above-field-capacity readings take precedence and map to "hold".
    Below-wilting-point readings map to "verify_sensor". Other decisions
    follow the assessment status: irrigate, monitor, or verify_sensor.
    """
    if not isinstance(assessments_by_sector, dict) or not assessments_by_sector:
        raise ValueError(
            "Soil-moisture assessments must be supplied as a non-empty sector mapping."
        )

    decisions = {}
    for name, assessment in assessments_by_sector.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Assessment sector names must be non-empty strings.")
        if not isinstance(assessment, dict):
            raise ValueError(f"Assessment for sector '{name}' must be a dictionary.")
        soil_condition = assessment.get("soil_condition")
        decision = assessment.get("decision")
        if not isinstance(soil_condition, dict) or not isinstance(decision, dict):
            raise ValueError(
                f"Assessment for sector '{name}' must include soil_condition and decision objects."
            )

        condition = soil_condition.get("status")
        status = decision.get("status")
        expected_statuses = {
            "above_field_capacity": "monitor",
            "below_wilting_point": "verify_sensor",
            "irrigation_threshold_reached": "irrigate",
            "within_available_water": "monitor",
        }
        if condition not in expected_statuses:
            raise ValueError(
                f"Assessment for sector '{name}' has an unsupported soil-condition status."
            )
        if status != expected_statuses[condition]:
            raise ValueError(
                f"Assessment for sector '{name}' has a decision status inconsistent with its soil condition."
            )
        decisions[name] = (
            "hold" if condition == "above_field_capacity"
            else "verify_sensor" if condition == "below_wilting_point"
            else status
        )
    return decisions


def calculate_root_zone_average_vwc(sensor_readings, root_depth_m):
    """
    Calculate a thickness-weighted VWC average across the effective root zone.

    sensor_readings is a non-empty sequence of mappings with measured_vwc
    and layer_thickness_m keys. Each reading represents its stated soil layer.
    Layer thicknesses must cover the supplied root depth exactly, within 1 mm.
    """
    depth = _positive_finite(root_depth_m, "Root depth")
    if not isinstance(sensor_readings, (list, tuple)) or not sensor_readings:
        raise ValueError("Sensor readings must be a non-empty list or tuple.")

    weighted_water = 0.0
    covered_depth = 0.0
    normalized_readings = []
    for index, reading in enumerate(sensor_readings):
        if not isinstance(reading, dict):
            raise ValueError(f"Sensor reading {index} must be a mapping.")
        if "measured_vwc" not in reading or "layer_thickness_m" not in reading:
            raise ValueError(
                f"Sensor reading {index} must include measured_vwc and layer_thickness_m."
            )
        vwc = _positive_finite(
            reading["measured_vwc"],
            f"Sensor reading {index} VWC",
            allow_zero=True,
        )
        if vwc > 1:
            raise ValueError(f"Sensor reading {index} VWC must not exceed 1.")
        thickness = _positive_finite(
            reading["layer_thickness_m"],
            f"Sensor reading {index} layer thickness",
        )
        weighted_water += vwc * thickness
        covered_depth += thickness
        normalized_readings.append({
            "measured_vwc": vwc,
            "layer_thickness_m": thickness,
        })

    if not math.isclose(covered_depth, depth, rel_tol=0.0, abs_tol=0.001):
        raise ValueError(
            "Sensor layer thicknesses must cover the root depth within 0.001 m."
        )

    return {
        "method": "layer_thickness_weighted_root_zone_vwc",
        "root_depth_m": depth,
        "covered_depth_m": covered_depth,
        "measured_root_zone_average_vwc": weighted_water / covered_depth,
        "sensor_layers": normalized_readings,
        "limitations": [
            "Each sensor reading must represent the average VWC of its assigned layer.",
            "Layer thicknesses are weighting depths, not sensor spacing unless each sensor represents the full intervening layer.",
            "Representative locations across the wetted root zone must be selected and field calibrated.",
        ],
    }



def calculate_volume_weighted_root_zone_vwc(
    sensor_readings,
    effective_root_zone_volume_m3,
):
    """
    Estimate representative VWC from spatial sensor control volumes.

    Each reading must represent a distinct, non-overlapping portion of the
    effective wetted root-zone volume. The caller supplies each represented
    volume; the function does not infer geometry from sensor spacing.
    """
    root_volume = _positive_finite(
        effective_root_zone_volume_m3, "Effective root-zone volume"
    )
    if not isinstance(sensor_readings, (list, tuple)) or not sensor_readings:
        raise ValueError("Spatial sensor readings must be a non-empty list or tuple.")

    weighted_water = 0.0
    represented_volume = 0.0
    normalized_readings = []
    for index, reading in enumerate(sensor_readings):
        if not isinstance(reading, dict):
            raise ValueError(f"Spatial sensor reading {index} must be a mapping.")
        required = {"measured_vwc", "represented_volume_m3", "position"}
        if not required.issubset(reading):
            raise ValueError(
                f"Spatial sensor reading {index} must include measured_vwc, "
                "represented_volume_m3, and position."
            )
        vwc = _positive_finite(
            reading["measured_vwc"],
            f"Spatial sensor reading {index} VWC",
            allow_zero=True,
        )
        if vwc > 1:
            raise ValueError(f"Spatial sensor reading {index} VWC must not exceed 1.")
        volume = _positive_finite(
            reading["represented_volume_m3"],
            f"Spatial sensor reading {index} represented volume",
        )
        position = reading["position"]
        if not isinstance(position, str) or not position.strip():
            raise ValueError(
                f"Spatial sensor reading {index} position must be a non-empty string."
            )
        weighted_water += vwc * volume
        represented_volume += volume
        normalized_readings.append({
            "position": position.strip(),
            "measured_vwc": vwc,
            "represented_volume_m3": volume,
        })

    tolerance = max(1e-9, root_volume * 1e-6)
    if not math.isclose(
        represented_volume, root_volume, rel_tol=0.0, abs_tol=tolerance
    ):
        raise ValueError(
            "Sensor represented volumes must sum to the effective root-zone volume "
            "within 1e-6 relative tolerance. Check field geometry separately for gaps or overlap."
        )

    return {
        "method": "volume_weighted_spatial_root_zone_vwc",
        "effective_root_zone_volume_m3": root_volume,
        "represented_volume_m3": represented_volume,
        "measured_root_zone_average_vwc": weighted_water / represented_volume,
        "sensor_control_volumes": normalized_readings,
        "limitations": [
            "Each sensor value must represent the average VWC of its assigned three-dimensional control volume.",
            "Control volumes must be distinct and non-overlapping and together cover the effective root-zone volume.",
            "The effective wetted root-zone geometry and sensor representativeness require field assessment.",
            "Do not infer represented volumes from sensor spacing alone.",
            "A spatial average can conceal local wet or dry zones; review individual readings before sector-wide irrigation decisions.",
        ],
    }



def assess_spatial_root_zone_sensor_distribution(
    sensor_readings,
    effective_root_zone_volume_m3,
    field_capacity_vwc,
    wilting_point_vwc,
):
    """Diagnose local wet/dry conditions without issuing an irrigation schedule."""
    fc = _positive_finite(field_capacity_vwc, "Field capacity", allow_zero=True)
    wp = _positive_finite(wilting_point_vwc, "Wilting point", allow_zero=True)
    if fc > 1 or wp > 1 or fc <= wp:
        raise ValueError(
            "Soil water contents must satisfy 0 <= wilting point < field capacity <= 1."
        )

    average = calculate_volume_weighted_root_zone_vwc(
        sensor_readings=sensor_readings,
        effective_root_zone_volume_m3=effective_root_zone_volume_m3,
    )
    assessed = []
    has_wet = False
    has_dry = False
    for reading in average["sensor_control_volumes"]:
        measured = reading["measured_vwc"]
        if measured > fc:
            condition = "above_field_capacity"
            has_wet = True
        elif measured <= wp:
            condition = "at_or_below_wilting_point"
            has_dry = True
        else:
            condition = "within_available_water"
        remaining = min(1.0, max(0.0, (measured - wp) / (fc - wp)))
        assessed.append({
            **reading,
            "condition": condition,
            "fraction_of_available_water_remaining": remaining,
            "local_depletion_fraction_of_taw": 1.0 - remaining,
        })

    mean = average["measured_root_zone_average_vwc"]
    mean_condition = (
        "above_field_capacity" if mean > fc
        else "at_or_below_wilting_point" if mean <= wp
        else "within_available_water"
    )
    conditions = {item["condition"] for item in assessed}
    available_water_fractions = [
        item["fraction_of_available_water_remaining"] for item in assessed
    ]
    sensor_vwc_values = [item["measured_vwc"] for item in assessed]
    minimum_available_water = min(available_water_fractions)
    maximum_available_water = max(available_water_fractions)
    return {
        "method": "volume_weighted_spatial_sensor_condition_assessment",
        "effective_root_zone_volume_m3": average["effective_root_zone_volume_m3"],
        "represented_volume_m3": average["represented_volume_m3"],
        "measured_root_zone_average_vwc": mean,
        "average_condition": mean_condition,
        "minimum_sensor_vwc": min(sensor_vwc_values),
        "maximum_sensor_vwc": max(sensor_vwc_values),
        "sensor_vwc_spread": max(sensor_vwc_values) - min(sensor_vwc_values),
        "minimum_fraction_of_available_water_remaining": minimum_available_water,
        "maximum_fraction_of_available_water_remaining": maximum_available_water,
        "available_water_fraction_spread": (
            maximum_available_water - minimum_available_water
        ),
        "sensor_control_volumes": assessed,
        "has_local_wet_zone": has_wet,
        "has_local_dry_zone": has_dry,
        "spatial_review_required": has_wet or has_dry or len(conditions) > 1,
        "irrigation_decision": "not_assessed",
        "limitations": [
            "This output is a spatial diagnostic, not an irrigation schedule.",
            "Each reading must represent the average VWC of its assigned three-dimensional control volume.",
            "Control volumes must be independently defined, non-overlapping, and representative of the effective root-zone volume.",
            "A localized wetted-zone average is not interchangeable with a field-area average for ET-based irrigation scheduling.",
            "Available-water fractions are local comparisons against FC and WP and do not account for crop-specific root uptake weighting.",
            "VWC and available-water-fraction spreads describe observed sensor variation; no universal irrigation gate threshold is assumed.",
        ],
    }


def plan_irrigation_from_sensor_layers(
    sensor_readings,
    field_capacity_vwc,
    wilting_point_vwc,
    root_depth_m,
    depletion_fraction,
    irrigated_area_m2,
    application_efficiency_percent,
    sector_flow_lph,
    leaching_fraction=0.0,
    spatial_sensor_readings=None,
    effective_root_zone_volume_m3=None,
):
    """
    Average multi-depth sensor readings and create a measured-moisture plan.

    Each reading must represent its assigned soil layer. This helper does not
    infer layer boundaries or sensor representativeness from sensor spacing.
    """
    if (spatial_sensor_readings is None) != (effective_root_zone_volume_m3 is None):
        raise ValueError(
            "Spatial sensor readings and effective root-zone volume must be supplied together."
        )
    spatial_assessment = None
    if spatial_sensor_readings is not None:
        spatial_assessment = assess_spatial_root_zone_sensor_distribution(
            sensor_readings=spatial_sensor_readings,
            effective_root_zone_volume_m3=effective_root_zone_volume_m3,
            field_capacity_vwc=field_capacity_vwc,
            wilting_point_vwc=wilting_point_vwc,
        )

    trigger_fraction = _positive_finite(
        depletion_fraction, "Depletion fraction"
    )
    if trigger_fraction > 1:
        raise ValueError("Depletion fraction must not exceed 1.")
    fc = _positive_finite(field_capacity_vwc, "Field capacity", allow_zero=True)
    wp = _positive_finite(wilting_point_vwc, "Wilting point", allow_zero=True)
    if fc > 1 or wp > 1 or fc <= wp:
        raise ValueError(
            "Soil water contents must satisfy 0 <= wilting point < field capacity <= 1."
        )
    local_raw_trigger_vwc = fc - trigger_fraction * (fc - wp)

    average = calculate_root_zone_average_vwc(sensor_readings, root_depth_m)
    plan = plan_irrigation_from_measured_soil_moisture(
        measured_vwc=average["measured_root_zone_average_vwc"],
        field_capacity_vwc=field_capacity_vwc,
        wilting_point_vwc=wilting_point_vwc,
        root_depth_m=root_depth_m,
        depletion_fraction=depletion_fraction,
        irrigated_area_m2=irrigated_area_m2,
        application_efficiency_percent=application_efficiency_percent,
        sector_flow_lph=sector_flow_lph,
        leaching_fraction=leaching_fraction,
    )
    layer_conditions = []
    for index, reading in enumerate(average["sensor_layers"], start=1):
        measured = reading["measured_vwc"]
        if measured > field_capacity_vwc:
            status = "above_field_capacity"
        elif measured <= wilting_point_vwc:
            status = "at_or_below_wilting_point"
        else:
            status = "within_available_water"
        layer_conditions.append({
            "layer_index": index,
            "measured_vwc": measured,
            "layer_thickness_m": reading["layer_thickness_m"],
            "status": status,
            "raw_irrigation_threshold_reached": (
                measured <= local_raw_trigger_vwc + 1e-9
            ),
        })

    average["layer_conditions"] = layer_conditions
    layer_statuses = {item["status"] for item in layer_conditions}
    layer_raw_trigger_states = {
        item["raw_irrigation_threshold_reached"] for item in layer_conditions
    }
    spatial_statuses = set()
    spatial_raw_trigger_states = set()
    if spatial_assessment is not None:
        for item in spatial_assessment["sensor_control_volumes"]:
            item["raw_irrigation_threshold_reached"] = (
                item["measured_vwc"] <= local_raw_trigger_vwc + 1e-9
            )
        spatial_statuses = {
            item["condition"]
            for item in spatial_assessment["sensor_control_volumes"]
        }
        spatial_raw_trigger_states = {
            item["raw_irrigation_threshold_reached"]
            for item in spatial_assessment["sensor_control_volumes"]
        }
        average["spatial_sensor_assessment"] = spatial_assessment
    raw_trigger_review_required = (
        len(layer_raw_trigger_states) > 1
        or len(spatial_raw_trigger_states) > 1
        or (
            bool(layer_raw_trigger_states)
            and bool(spatial_raw_trigger_states)
            and layer_raw_trigger_states != spatial_raw_trigger_states
        )
    )
    average["raw_trigger_review_required"] = raw_trigger_review_required
    average["spatial_review_required"] = (
        any(item["status"] != "within_available_water" for item in layer_conditions)
        or (
            spatial_assessment is not None
            and spatial_assessment["spatial_review_required"]
        )
        or raw_trigger_review_required
    )

    decision_gate_reasons = []
    if len(layer_statuses) > 1:
        decision_gate_reasons.append(
            "Root-zone depth layers disagree on moisture condition."
        )
    if len(spatial_statuses) > 1:
        decision_gate_reasons.append(
            "Spatial sensor positions disagree on moisture condition."
        )
    if spatial_statuses and layer_statuses and spatial_statuses != layer_statuses:
        decision_gate_reasons.append(
            "Depth-layer and spatial sensor assessments disagree."
        )
    if len(layer_raw_trigger_states) > 1:
        decision_gate_reasons.append(
            "Root-zone depth layers disagree on the RAW irrigation threshold."
        )
    if len(spatial_raw_trigger_states) > 1:
        decision_gate_reasons.append(
            "Spatial sensor positions disagree on the RAW irrigation threshold."
        )
    if (
        layer_raw_trigger_states
        and spatial_raw_trigger_states
        and layer_raw_trigger_states != spatial_raw_trigger_states
    ):
        decision_gate_reasons.append(
            "Depth-layer and spatial sensor assessments disagree on the RAW irrigation threshold."
        )
    if decision_gate_reasons:
        average["decision_gate"] = "verify_sensor_distribution"
        average["decision_gate_reasons"] = decision_gate_reasons
        average["decision_gate_reason"] = (
            " ".join(decision_gate_reasons)
            + " Review sensor placement, represented soil volumes, and wetted-zone coverage "
            "before making a sector-wide decision."
        )
        plan["root_zone_average_decision"] = dict(plan["decision"])
        plan["decision"] = {
            **plan["decision"],
            "status": "verify_sensor",
            "recommendation": "verify_sensor_distribution_before_sector_irrigation",
            "reason": average["decision_gate_reason"],
        }
        irrigation_plan = plan["irrigation_plan"]
        if irrigation_plan["status"] == "scheduled":
            irrigation_plan["deferred_candidate"] = {
                key: irrigation_plan[key]
                for key in (
                    "net_refill_depth_mm",
                    "intentional_leaching_depth_mm",
                    "root_zone_infiltration_depth_mm",
                    "gross_application_depth_mm",
                    "net_refill_volume_l",
                    "root_zone_infiltration_volume_l",
                    "gross_application_volume_l",
                    "estimated_runtime_hours",
                    "estimated_runtime_minutes",
                )
            }
            for key in (
                "net_refill_depth_mm",
                "intentional_leaching_depth_mm",
                "root_zone_infiltration_depth_mm",
                "gross_application_depth_mm",
                "net_refill_volume_l",
                "root_zone_infiltration_volume_l",
                "gross_application_volume_l",
                "estimated_runtime_hours",
                "estimated_runtime_minutes",
            ):
                irrigation_plan[key] = 0.0
        irrigation_plan["status"] = "requires_sensor_verification"
        irrigation_plan["recommendation"] = (
            "verify_sensor_distribution_before_sector_irrigation"
        )
    average["limitations"].append(
        "The weighted average can conceal locally wet or dry layers; review layer-level conditions before applying a sector-wide decision."
    )
    plan["sensor_aggregation"] = average
    plan["method"] = "layer_weighted_sensor_average_with_FAO56_irrigation_plan"
    return plan
