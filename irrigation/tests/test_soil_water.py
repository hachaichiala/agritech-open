import pytest

from irrigation.calculations import calculate_irrigation_trigger


def _calculate(**overrides):
    values = {
        "field_capacity_vwc": 0.30,
        "wilting_point_vwc": 0.15,
        "root_depth_m": 0.60,
        "depletion_fraction": 0.50,
        "crop_et_mm_day": 5.0,
        "irrigated_area_m2": 100.0,
        "application_efficiency_percent": 90.0,
        "sector_flow_lph": 1000.0,
    }
    values.update(overrides)
    return calculate_irrigation_trigger(**values)


def test_fao56_irrigation_trigger_calculates_interval_refill_and_runtime():
    result = _calculate()

    assert result["soil_water"]["total_available_water_mm"] == pytest.approx(90.0)
    assert result["soil_water"]["readily_available_water_mm"] == pytest.approx(45.0)
    assert result["irrigation"]["estimated_interval_days"] == pytest.approx(9.0)
    assert result["irrigation"]["gross_application_depth_mm"] == pytest.approx(50.0)
    assert result["irrigation"]["gross_application_volume_l"] == pytest.approx(5000.0)
    assert result["irrigation"]["estimated_runtime_hours"] == pytest.approx(5.0)


def test_leaching_fraction_increases_application_depth_and_runtime():
    result = _calculate(leaching_fraction=0.20)
    irrigation = result["irrigation"]

    assert irrigation["estimated_interval_days"] == pytest.approx(9.0)
    assert irrigation["net_refill_depth_mm"] == pytest.approx(45.0)
    assert irrigation["intentional_leaching_depth_mm"] == pytest.approx(11.25)
    assert irrigation["root_zone_infiltration_depth_mm"] == pytest.approx(56.25)
    assert irrigation["gross_application_depth_mm"] == pytest.approx(62.5)
    assert irrigation["gross_application_volume_l"] == pytest.approx(6250.0)
    assert irrigation["estimated_runtime_hours"] == pytest.approx(6.25)


@pytest.mark.parametrize("leaching_fraction", [-0.01, 1.0, 1.5, float("inf"), float("nan")])
def test_invalid_leaching_fraction_is_rejected(leaching_fraction):
    with pytest.raises(ValueError, match="Leaching fraction"):
        _calculate(leaching_fraction=leaching_fraction)


def test_boolean_leaching_fraction_is_rejected():
    with pytest.raises(ValueError, match="Leaching fraction"):
        _calculate(leaching_fraction=True)


def test_measured_soil_moisture_triggers_at_fao56_RAW_threshold():
    from irrigation.calculations import assess_soil_moisture_trigger

    result = assess_soil_moisture_trigger(
        measured_vwc=0.225,
        field_capacity_vwc=0.30,
        wilting_point_vwc=0.15,
        root_depth_m=0.60,
        depletion_fraction=0.50,
    )

    assert result["soil_water"]["total_available_water_mm"] == pytest.approx(90.0)
    assert result["soil_water"]["readily_available_water_mm"] == pytest.approx(45.0)
    assert result["soil_water"]["measured_depletion_mm"] == pytest.approx(45.0)
    assert result["soil_water"]["measured_depletion_percent_of_TAW"] == pytest.approx(50.0)
    assert result["decision"]["irrigation_trigger_reached"] is True
    assert result["decision"]["status"] == "irrigate"


def test_measured_soil_moisture_below_RAW_keeps_monitoring():
    from irrigation.calculations import assess_soil_moisture_trigger

    result = assess_soil_moisture_trigger(
        measured_vwc=0.25,
        field_capacity_vwc=0.30,
        wilting_point_vwc=0.15,
        root_depth_m=0.60,
        depletion_fraction=0.50,
    )

    assert result["soil_water"]["measured_depletion_mm"] == pytest.approx(30.0)
    assert result["soil_water"]["remaining_depletion_before_trigger_mm"] == pytest.approx(15.0)
    assert result["decision"]["irrigation_trigger_reached"] is False
    assert result["decision"]["status"] == "monitor"


def test_measured_soil_moisture_at_wilting_point_requires_sensor_verification():
    from irrigation.calculations import assess_soil_moisture_trigger

    result = assess_soil_moisture_trigger(
        measured_vwc=0.15,
        field_capacity_vwc=0.30,
        wilting_point_vwc=0.15,
        root_depth_m=0.60,
        depletion_fraction=0.50,
    )

    assert result["soil_condition"]["status"] == "below_wilting_point"
    assert result["soil_condition"]["below_wilting_point"] is False
    assert result["soil_condition"]["at_or_below_wilting_point"] is True
    assert result["decision"]["status"] == "verify_sensor"
    assert "at or below the wilting point" in result["decision"]["reason"].lower()
    assert result["decision"]["recommendation"] == (
        "verify_sensor_and_assess_crop_stress_before_irrigation"
    )


def test_measured_soil_moisture_reports_depletion_below_wilting_point():
    from irrigation.calculations import assess_soil_moisture_trigger

    result = assess_soil_moisture_trigger(
        measured_vwc=0.10,
        field_capacity_vwc=0.30,
        wilting_point_vwc=0.15,
        root_depth_m=0.60,
        depletion_fraction=0.50,
    )

    assert result["soil_water"]["measured_depletion_mm"] == pytest.approx(120.0)
    assert result["soil_water"]["depletion_beyond_trigger_mm"] == pytest.approx(75.0)
    assert result["decision"]["status"] == "verify_sensor"
    assert result["decision"]["recommendation"] == "verify_sensor_and_assess_crop_stress_before_irrigation"


@pytest.mark.parametrize("measured_vwc", [-0.01, 1.01, float("inf"), float("nan"), True])
def test_invalid_measured_soil_water_content_is_rejected(measured_vwc):
    from irrigation.calculations import assess_soil_moisture_trigger

    with pytest.raises(ValueError, match="Measured soil-water content"):
        assess_soil_moisture_trigger(
            measured_vwc=measured_vwc,
            field_capacity_vwc=0.30,
            wilting_point_vwc=0.15,
            root_depth_m=0.60,
            depletion_fraction=0.50,
        )



def test_measured_moisture_plan_calculates_refill_leaching_and_runtime():
    from irrigation.calculations import plan_irrigation_from_measured_soil_moisture

    result = plan_irrigation_from_measured_soil_moisture(
        measured_vwc=0.20,
        field_capacity_vwc=0.30,
        wilting_point_vwc=0.15,
        root_depth_m=0.60,
        depletion_fraction=0.50,
        irrigated_area_m2=100.0,
        application_efficiency_percent=90.0,
        sector_flow_lph=1000.0,
        leaching_fraction=0.20,
    )

    plan = result["irrigation_plan"]
    assert result["decision"]["status"] == "irrigate"
    assert plan["net_refill_depth_mm"] == pytest.approx(60.0)
    assert plan["intentional_leaching_depth_mm"] == pytest.approx(15.0)
    assert plan["root_zone_infiltration_depth_mm"] == pytest.approx(75.0)
    assert plan["gross_application_depth_mm"] == pytest.approx(83.3333333333)
    assert plan["gross_application_volume_l"] == pytest.approx(8333.3333333)
    assert plan["estimated_runtime_hours"] == pytest.approx(8.3333333333)


def test_measured_moisture_plan_does_not_schedule_irrigation_before_trigger():
    from irrigation.calculations import plan_irrigation_from_measured_soil_moisture

    result = plan_irrigation_from_measured_soil_moisture(
        measured_vwc=0.25,
        field_capacity_vwc=0.30,
        wilting_point_vwc=0.15,
        root_depth_m=0.60,
        depletion_fraction=0.50,
        irrigated_area_m2=100.0,
        application_efficiency_percent=90.0,
        sector_flow_lph=1000.0,
        leaching_fraction=0.20,
    )

    assert result["decision"]["status"] == "monitor"
    assert result["irrigation_plan"]["status"] == "not_due"
    assert result["irrigation_plan"]["gross_application_volume_l"] == 0.0
    assert result["irrigation_plan"]["estimated_runtime_hours"] == 0.0


@pytest.mark.parametrize(
    "overrides, message",
    [
        ({"irrigated_area_m2": 0}, "Irrigated area"),
        ({"application_efficiency_percent": 101}, "Application efficiency"),
        ({"sector_flow_lph": 0}, "Sector flow"),
        ({"leaching_fraction": 1}, "Leaching fraction"),
    ],
)
def test_measured_moisture_plan_rejects_invalid_hydraulic_inputs(overrides, message):
    from irrigation.calculations import plan_irrigation_from_measured_soil_moisture

    values = {
        "measured_vwc": 0.20,
        "field_capacity_vwc": 0.30,
        "wilting_point_vwc": 0.15,
        "root_depth_m": 0.60,
        "depletion_fraction": 0.50,
        "irrigated_area_m2": 100.0,
        "application_efficiency_percent": 90.0,
        "sector_flow_lph": 1000.0,
    }
    values.update(overrides)
    with pytest.raises(ValueError, match=message):
        plan_irrigation_from_measured_soil_moisture(**values)



def test_measured_moisture_classifies_above_field_capacity_and_holds_irrigation():
    from irrigation.calculations import assess_soil_moisture_trigger

    result = assess_soil_moisture_trigger(
        measured_vwc=0.34,
        field_capacity_vwc=0.30,
        wilting_point_vwc=0.15,
        root_depth_m=0.60,
        depletion_fraction=0.50,
    )

    assert result["soil_condition"]["status"] == "above_field_capacity"
    assert result["soil_condition"]["water_above_field_capacity_mm"] == pytest.approx(24.0)
    assert result["soil_condition"]["above_field_capacity"] is True
    assert result["decision"]["status"] == "monitor"
    assert result["decision"]["recommendation"] == "hold_irrigation_and_check_drainage"


def test_measured_moisture_below_wilting_point_flags_sensor_verification():
    from irrigation.calculations import assess_soil_moisture_trigger

    result = assess_soil_moisture_trigger(
        measured_vwc=0.10,
        field_capacity_vwc=0.30,
        wilting_point_vwc=0.15,
        root_depth_m=0.60,
        depletion_fraction=0.50,
    )

    assert result["soil_condition"]["status"] == "below_wilting_point"
    assert result["soil_condition"]["below_wilting_point"] is True
    assert result["decision"]["recommendation"] == "verify_sensor_and_assess_crop_stress_before_irrigation"


def test_measured_moisture_within_available_water_recommends_monitoring():
    from irrigation.calculations import assess_soil_moisture_trigger

    result = assess_soil_moisture_trigger(
        measured_vwc=0.25,
        field_capacity_vwc=0.30,
        wilting_point_vwc=0.15,
        root_depth_m=0.60,
        depletion_fraction=0.50,
    )

    assert result["soil_condition"]["status"] == "within_available_water"
    assert result["decision"]["recommendation"] == "continue_monitoring"



def test_root_zone_vwc_uses_layer_thickness_weighted_average():
    from irrigation.calculations import calculate_root_zone_average_vwc

    result = calculate_root_zone_average_vwc(
        sensor_readings=[
            {"measured_vwc": 0.30, "layer_thickness_m": 0.20},
            {"measured_vwc": 0.20, "layer_thickness_m": 0.40},
        ],
        root_depth_m=0.60,
    )

    assert result["measured_root_zone_average_vwc"] == pytest.approx(0.2333333333)
    assert result["covered_depth_m"] == pytest.approx(0.60)


@pytest.mark.parametrize(
    "readings, depth, message",
    [
        ([], 0.6, "non-empty"),
        ([{"measured_vwc": 0.2, "layer_thickness_m": 0.2}], 0.6, "cover the root depth"),
        ([{"measured_vwc": 1.1, "layer_thickness_m": 0.6}], 0.6, "must not exceed 1"),
        ([{"measured_vwc": 0.2, "layer_thickness_m": 0}], 0.6, "layer thickness"),
        ([{"measured_vwc": 0.2}], 0.6, "must include"),
    ],
)
def test_root_zone_vwc_rejects_invalid_sensor_layers(readings, depth, message):
    from irrigation.calculations import calculate_root_zone_average_vwc

    with pytest.raises(ValueError, match=message):
        calculate_root_zone_average_vwc(readings, depth)



def test_sensor_layer_plan_combines_weighted_average_and_irrigation_decision():
    from irrigation.calculations import plan_irrigation_from_sensor_layers

    result = plan_irrigation_from_sensor_layers(
        sensor_readings=[
            {"measured_vwc": 0.18, "layer_thickness_m": 0.20},
            {"measured_vwc": 0.20, "layer_thickness_m": 0.40},
        ],
        field_capacity_vwc=0.30,
        wilting_point_vwc=0.15,
        root_depth_m=0.60,
        depletion_fraction=0.50,
        irrigated_area_m2=100.0,
        application_efficiency_percent=90.0,
        sector_flow_lph=1000.0,
    )

    assert result["sensor_aggregation"]["measured_root_zone_average_vwc"] == pytest.approx(0.1933333333)
    assert result["soil_water"]["measured_vwc"] == pytest.approx(0.1933333333)
    assert result["decision"]["status"] == "irrigate"
    assert result["irrigation_plan"]["status"] == "scheduled"


def test_sensor_layer_plan_rejects_incomplete_root_zone_coverage():
    from irrigation.calculations import plan_irrigation_from_sensor_layers

    with pytest.raises(ValueError, match="cover the root depth"):
        plan_irrigation_from_sensor_layers(
            sensor_readings=[
                {"measured_vwc": 0.20, "layer_thickness_m": 0.20},
            ],
            field_capacity_vwc=0.30,
            wilting_point_vwc=0.15,
            root_depth_m=0.60,
            depletion_fraction=0.50,
            irrigated_area_m2=100.0,
            application_efficiency_percent=90.0,
            sector_flow_lph=1000.0,
        )



def test_below_wilting_point_sensor_reading_does_not_create_normal_irrigation_plan():
    from irrigation.calculations import plan_irrigation_from_measured_soil_moisture

    result = plan_irrigation_from_measured_soil_moisture(
        measured_vwc=0.10,
        field_capacity_vwc=0.30,
        wilting_point_vwc=0.15,
        root_depth_m=0.60,
        depletion_fraction=0.50,
        irrigated_area_m2=100.0,
        application_efficiency_percent=90.0,
        sector_flow_lph=1000.0,
    )

    assert result["decision"]["status"] == "verify_sensor"
    assert result["irrigation_plan"]["status"] == "requires_sensor_verification"
    assert result["irrigation_plan"]["gross_application_volume_l"] == 0.0
    assert result["irrigation_plan"]["estimated_runtime_hours"] == 0.0


@pytest.mark.parametrize(
    "condition, status, expected",
    [
        ("above_field_capacity", "monitor", "hold"),
        ("below_wilting_point", "verify_sensor", "verify_sensor"),
        ("irrigation_threshold_reached", "irrigate", "irrigate"),
        ("within_available_water", "monitor", "monitor"),
    ],
)
def test_sensor_assessments_map_to_safe_calendar_decisions(condition, status, expected):
    from irrigation.calculations import map_soil_moisture_assessments_to_sector_decisions

    result = map_soil_moisture_assessments_to_sector_decisions({
        "orchard": {
            "soil_condition": {"status": condition},
            "decision": {"status": status},
        },
    })

    assert result == {"orchard": expected}


def test_sensor_assessment_mapper_rejects_incomplete_assessments():
    from irrigation.calculations import map_soil_moisture_assessments_to_sector_decisions

    with pytest.raises(ValueError, match="soil_condition and decision"):
        map_soil_moisture_assessments_to_sector_decisions({
            "orchard": {"decision": {"status": "monitor"}},
        })



@pytest.mark.parametrize(
    "condition, status, message",
    [
        ("unknown_condition", "monitor", "unsupported soil-condition status"),
        ("within_available_water", "irrigate", "inconsistent with its soil condition"),
        ("irrigation_threshold_reached", "monitor", "inconsistent with its soil condition"),
        ("below_wilting_point", "monitor", "inconsistent with its soil condition"),
    ],
)
def test_sensor_assessment_mapper_rejects_unknown_or_inconsistent_states(
    condition, status, message
):
    from irrigation.calculations import map_soil_moisture_assessments_to_sector_decisions

    with pytest.raises(ValueError, match=message):
        map_soil_moisture_assessments_to_sector_decisions({
            "orchard": {
                "soil_condition": {"status": condition},
                "decision": {"status": status},
            },
        })


def test_sensor_layer_plan_requires_verification_at_root_zone_wilting_point():
    from irrigation.calculations import plan_irrigation_from_sensor_layers

    result = plan_irrigation_from_sensor_layers(
        sensor_readings=[
            {"measured_vwc": 0.15, "layer_thickness_m": 0.20},
            {"measured_vwc": 0.15, "layer_thickness_m": 0.40},
        ],
        field_capacity_vwc=0.30,
        wilting_point_vwc=0.15,
        root_depth_m=0.60,
        depletion_fraction=0.50,
        irrigated_area_m2=100.0,
        application_efficiency_percent=90.0,
        sector_flow_lph=1000.0,
    )

    assert result["sensor_aggregation"]["measured_root_zone_average_vwc"] == pytest.approx(0.15)
    assert result["soil_condition"]["at_or_below_wilting_point"] is True
    assert result["decision"]["status"] == "verify_sensor"
    assert result["irrigation_plan"]["status"] == "requires_sensor_verification"
    assert result["irrigation_plan"]["gross_application_volume_l"] == 0.0


def test_sensor_assessment_mapper_rejects_empty_mapping():
    from irrigation.calculations import map_soil_moisture_assessments_to_sector_decisions

    with pytest.raises(ValueError, match="non-empty sector mapping"):
        map_soil_moisture_assessments_to_sector_decisions({})


def test_sensor_layer_plan_flags_local_wet_and_dry_layers_hidden_by_average():
    from irrigation.calculations import plan_irrigation_from_sensor_layers

    result = plan_irrigation_from_sensor_layers(
        sensor_readings=[
            {"measured_vwc": 0.35, "layer_thickness_m": 0.20},
            {"measured_vwc": 0.10, "layer_thickness_m": 0.40},
        ],
        field_capacity_vwc=0.30,
        wilting_point_vwc=0.15,
        root_depth_m=0.60,
        depletion_fraction=0.50,
        irrigated_area_m2=100.0,
        application_efficiency_percent=90.0,
        sector_flow_lph=1000.0,
    )

    assert result["sensor_aggregation"]["measured_root_zone_average_vwc"] == pytest.approx(0.1833333333)
    assert [layer["status"] for layer in result["sensor_aggregation"]["layer_conditions"]] == [
        "above_field_capacity",
        "at_or_below_wilting_point",
    ]
    assert result["sensor_aggregation"]["spatial_review_required"] is True
    assert result["sensor_aggregation"]["decision_gate"] == "verify_sensor_distribution"
    assert result["decision"]["status"] == "verify_sensor"
    assert result["root_zone_average_decision"]["status"] == "irrigate"
    assert result["irrigation_plan"]["status"] == "requires_sensor_verification"
    assert result["irrigation_plan"]["gross_application_volume_l"] == 0.0
    assert result["irrigation_plan"]["estimated_runtime_hours"] == 0.0
    assert result["irrigation_plan"]["deferred_candidate"]["gross_application_volume_l"] > 0
    assert any("conceal locally wet or dry layers" in limitation for limitation in result["sensor_aggregation"]["limitations"])


def test_spatial_root_zone_vwc_uses_represented_volume_weights():
    from irrigation.calculations import calculate_volume_weighted_root_zone_vwc

    result = calculate_volume_weighted_root_zone_vwc(
        sensor_readings=[
            {
                "position": "near_emitter_upper_root_zone",
                "measured_vwc": 0.30,
                "represented_volume_m3": 0.02,
            },
            {
                "position": "between_emitters_lower_root_zone",
                "measured_vwc": 0.18,
                "represented_volume_m3": 0.08,
            },
        ],
        effective_root_zone_volume_m3=0.10,
    )

    assert result["measured_root_zone_average_vwc"] == pytest.approx(0.204)
    assert result["represented_volume_m3"] == pytest.approx(0.10)
    assert len(result["sensor_control_volumes"]) == 2


@pytest.mark.parametrize(
    "readings, root_volume, message",
    [
        ([], 0.1, "non-empty"),
        (
            [{"position": "near emitter", "measured_vwc": 0.2, "represented_volume_m3": 0.05}],
            0.1,
            "sum to the effective root-zone volume",
        ),
        (
            [{"position": "near emitter", "measured_vwc": 0.2, "represented_volume_m3": 0.11}],
            0.1,
            "sum to the effective root-zone volume",
        ),
        (
            [{"position": "near emitter", "measured_vwc": 1.1, "represented_volume_m3": 0.1}],
            0.1,
            "must not exceed 1",
        ),
        (
            [{"position": "", "measured_vwc": 0.2, "represented_volume_m3": 0.1}],
            0.1,
            "position must be a non-empty string",
        ),
        (
            [{"position": "near emitter", "measured_vwc": 0.2, "represented_volume_m3": 0}],
            0.1,
            "represented volume",
        ),
    ],
)
def test_spatial_root_zone_vwc_rejects_invalid_control_volumes(
    readings, root_volume, message
):
    from irrigation.calculations import calculate_volume_weighted_root_zone_vwc

    with pytest.raises(ValueError, match=message):
        calculate_volume_weighted_root_zone_vwc(readings, root_volume)


def test_spatial_sensor_assessment_flags_local_wet_and_dry_zones():
    from irrigation.calculations import assess_spatial_root_zone_sensor_distribution

    result = assess_spatial_root_zone_sensor_distribution(
        sensor_readings=[
            {"position": "near_emitter", "measured_vwc": 0.36, "represented_volume_m3": 0.02},
            {"position": "outer_root_zone", "measured_vwc": 0.12, "represented_volume_m3": 0.08},
        ],
        effective_root_zone_volume_m3=0.10,
        field_capacity_vwc=0.30,
        wilting_point_vwc=0.15,
    )

    assert result["measured_root_zone_average_vwc"] == pytest.approx(0.168)
    assert result["average_condition"] == "within_available_water"
    assert result["has_local_wet_zone"] is True
    assert result["has_local_dry_zone"] is True
    assert result["spatial_review_required"] is True
    assert result["irrigation_decision"] == "not_assessed"
    assert result["sensor_vwc_spread"] == pytest.approx(0.24)
    assert result["minimum_fraction_of_available_water_remaining"] == pytest.approx(0.0)
    assert result["maximum_fraction_of_available_water_remaining"] == pytest.approx(1.0)
    assert result["available_water_fraction_spread"] == pytest.approx(1.0)
    assert [x["condition"] for x in result["sensor_control_volumes"]] == [
        "above_field_capacity", "at_or_below_wilting_point"
    ]


def test_spatial_sensor_assessment_accepts_uniform_available_zone():
    from irrigation.calculations import assess_spatial_root_zone_sensor_distribution

    result = assess_spatial_root_zone_sensor_distribution(
        sensor_readings=[
            {"position": "near_emitter", "measured_vwc": 0.24, "represented_volume_m3": 0.04},
            {"position": "outer_root_zone", "measured_vwc": 0.22, "represented_volume_m3": 0.06},
        ],
        effective_root_zone_volume_m3=0.10,
        field_capacity_vwc=0.30,
        wilting_point_vwc=0.15,
    )

    assert result["average_condition"] == "within_available_water"
    assert result["spatial_review_required"] is False
    assert result["sensor_vwc_spread"] == pytest.approx(0.02)
    assert result["available_water_fraction_spread"] == pytest.approx(0.02 / 0.15)
    assert result["has_local_wet_zone"] is False
    assert result["has_local_dry_zone"] is False


def test_spatial_sensor_assessment_rejects_invalid_soil_water_limits():
    from irrigation.calculations import assess_spatial_root_zone_sensor_distribution

    with pytest.raises(ValueError, match="wilting point < field capacity"):
        assess_spatial_root_zone_sensor_distribution(
            sensor_readings=[
                {"position": "near_emitter", "measured_vwc": 0.24, "represented_volume_m3": 0.10},
            ],
            effective_root_zone_volume_m3=0.10,
            field_capacity_vwc=0.15,
            wilting_point_vwc=0.30,
        )


def test_mixed_wet_and_normal_layers_require_review_even_when_average_is_below_raw():
    from irrigation.calculations import plan_irrigation_from_sensor_layers

    result = plan_irrigation_from_sensor_layers(
        sensor_readings=[
            {"measured_vwc": 0.35, "layer_thickness_m": 0.20},
            {"measured_vwc": 0.25, "layer_thickness_m": 0.40},
        ],
        field_capacity_vwc=0.30,
        wilting_point_vwc=0.15,
        root_depth_m=0.60,
        depletion_fraction=0.50,
        irrigated_area_m2=100.0,
        application_efficiency_percent=90.0,
        sector_flow_lph=1000.0,
    )

    assert result["root_zone_average_decision"]["status"] == "monitor"
    assert result["decision"]["status"] == "verify_sensor"
    assert result["irrigation_plan"]["status"] == "requires_sensor_verification"
    assert result["sensor_aggregation"]["decision_gate"] == "verify_sensor_distribution"


def test_spatial_sensor_disagreement_blocks_sector_irrigation_despite_dry_depth_average():
    from irrigation.calculations import plan_irrigation_from_sensor_layers

    result = plan_irrigation_from_sensor_layers(
        sensor_readings=[
            {"measured_vwc": 0.20, "layer_thickness_m": 0.20},
            {"measured_vwc": 0.20, "layer_thickness_m": 0.20},
        ],
        field_capacity_vwc=0.30,
        wilting_point_vwc=0.15,
        root_depth_m=0.40,
        depletion_fraction=0.50,
        irrigated_area_m2=100.0,
        application_efficiency_percent=90.0,
        sector_flow_lph=400.0,
        spatial_sensor_readings=[
            {"position": "near_emitter", "measured_vwc": 0.35, "represented_volume_m3": 0.06},
            {"position": "between_trees", "measured_vwc": 0.12, "represented_volume_m3": 0.04},
        ],
        effective_root_zone_volume_m3=0.10,
    )

    assert result["root_zone_average_decision"]["status"] == "irrigate"
    assert result["sensor_aggregation"]["spatial_sensor_assessment"]["has_local_wet_zone"] is True
    assert result["sensor_aggregation"]["spatial_sensor_assessment"]["has_local_dry_zone"] is True
    assert result["sensor_aggregation"]["decision_gate_reasons"] == [
        "Spatial sensor positions disagree on moisture condition.",
        "Depth-layer and spatial sensor assessments disagree.",
        "Spatial sensor positions disagree on the RAW irrigation threshold.",
        "Depth-layer and spatial sensor assessments disagree on the RAW irrigation threshold.",
    ]
    assert result["decision"]["status"] == "verify_sensor"
    assert result["irrigation_plan"]["status"] == "requires_sensor_verification"
    assert result["irrigation_plan"]["gross_application_volume_l"] == 0.0


def test_consistent_spatial_sensor_positions_do_not_override_depth_plan():
    from irrigation.calculations import plan_irrigation_from_sensor_layers

    result = plan_irrigation_from_sensor_layers(
        sensor_readings=[
            {"measured_vwc": 0.18, "layer_thickness_m": 0.20},
            {"measured_vwc": 0.18, "layer_thickness_m": 0.20},
        ],
        field_capacity_vwc=0.30,
        wilting_point_vwc=0.15,
        root_depth_m=0.40,
        depletion_fraction=0.50,
        irrigated_area_m2=100.0,
        application_efficiency_percent=90.0,
        sector_flow_lph=400.0,
        spatial_sensor_readings=[
            {"position": "near_emitter", "measured_vwc": 0.22, "represented_volume_m3": 0.05},
            {"position": "between_trees", "measured_vwc": 0.20, "represented_volume_m3": 0.05},
        ],
        effective_root_zone_volume_m3=0.10,
    )

    assert result["decision"]["status"] == "irrigate"
    assert result["irrigation_plan"]["status"] == "scheduled"
    assert result["sensor_aggregation"]["spatial_sensor_assessment"]["spatial_review_required"] is False


def test_sensor_layer_plan_requires_spatial_readings_and_volume_together():
    from irrigation.calculations import plan_irrigation_from_sensor_layers

    with pytest.raises(ValueError, match="must be supplied together"):
        plan_irrigation_from_sensor_layers(
            sensor_readings=[{"measured_vwc": 0.2, "layer_thickness_m": 0.4}],
            field_capacity_vwc=0.3,
            wilting_point_vwc=0.15,
            root_depth_m=0.4,
            depletion_fraction=0.5,
            irrigated_area_m2=100.0,
            application_efficiency_percent=90.0,
            sector_flow_lph=400.0,
            spatial_sensor_readings=[
                {"position": "near_emitter", "measured_vwc": 0.2, "represented_volume_m3": 0.1}
            ],
        )


def test_spatial_wet_zone_conflicting_with_depth_profile_requires_sensor_review():
    from irrigation.calculations import plan_irrigation_from_sensor_layers

    result = plan_irrigation_from_sensor_layers(
        sensor_readings=[
            {"measured_vwc": 0.18, "layer_thickness_m": 0.20},
            {"measured_vwc": 0.18, "layer_thickness_m": 0.20},
        ],
        field_capacity_vwc=0.30,
        wilting_point_vwc=0.15,
        root_depth_m=0.40,
        depletion_fraction=0.50,
        irrigated_area_m2=100.0,
        application_efficiency_percent=90.0,
        sector_flow_lph=400.0,
        spatial_sensor_readings=[
            {"position": "near_emitter_upper_root_zone", "measured_vwc": 0.35, "represented_volume_m3": 0.05},
            {"position": "between_trees_upper_root_zone", "measured_vwc": 0.34, "represented_volume_m3": 0.05},
        ],
        effective_root_zone_volume_m3=0.10,
    )

    assert result["root_zone_average_decision"]["status"] == "irrigate"
    assert result["sensor_aggregation"]["decision_gate_reasons"] == [
        "Depth-layer and spatial sensor assessments disagree.",
        "Depth-layer and spatial sensor assessments disagree on the RAW irrigation threshold.",
    ]
    assert result["decision"]["status"] == "verify_sensor"
    assert result["irrigation_plan"]["gross_application_volume_l"] == 0.0


def test_spatial_sensors_straddling_raw_threshold_require_review_even_within_available_water():
    from irrigation.calculations import plan_irrigation_from_sensor_layers

    result = plan_irrigation_from_sensor_layers(
        sensor_readings=[
            {"measured_vwc": 0.225, "layer_thickness_m": 0.20},
            {"measured_vwc": 0.225, "layer_thickness_m": 0.20},
        ],
        field_capacity_vwc=0.30,
        wilting_point_vwc=0.15,
        root_depth_m=0.40,
        depletion_fraction=0.50,
        irrigated_area_m2=100.0,
        application_efficiency_percent=90.0,
        sector_flow_lph=400.0,
        spatial_sensor_readings=[
            {"position": "near_emitter", "measured_vwc": 0.21, "represented_volume_m3": 0.05},
            {"position": "between_trees", "measured_vwc": 0.24, "represented_volume_m3": 0.05},
        ],
        effective_root_zone_volume_m3=0.10,
    )

    spatial = result["sensor_aggregation"]["spatial_sensor_assessment"]
    assert all(
        item["condition"] == "within_available_water"
        for item in spatial["sensor_control_volumes"]
    )
    assert [
        item["raw_irrigation_threshold_reached"]
        for item in spatial["sensor_control_volumes"]
    ] == [True, False]
    assert result["root_zone_average_decision"]["status"] == "irrigate"
    assert result["sensor_aggregation"]["raw_trigger_review_required"] is True
    assert result["sensor_aggregation"]["spatial_review_required"] is True
    assert result["decision"]["status"] == "verify_sensor"
    assert result["irrigation_plan"]["status"] == "requires_sensor_verification"
    assert result["irrigation_plan"]["gross_application_volume_l"] == 0.0
    assert (
        "Spatial sensor positions disagree on the RAW irrigation threshold."
        in result["sensor_aggregation"]["decision_gate_reasons"]
    )
