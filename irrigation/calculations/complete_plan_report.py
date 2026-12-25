"""Readable technical reporting for integrated complete-plan results."""

import json
import math
from html import escape


def _mapping(value):
    return value if isinstance(value, dict) else {}



def _has_complete_field_emitter_measurement(measurement):
    """Return True only when field uniformity has a usable, representative sample."""
    if not isinstance(measurement, dict):
        return False
    sample = _mapping(measurement.get("sample"))
    uniformity = _mapping(measurement.get("uniformity"))
    measurements = measurement.get("measurements")
    if not isinstance(measurements, list) or len(measurements) < 4:
        return False
    count = sample.get("emitter_count")
    if isinstance(count, bool) or not isinstance(count, int) or count != len(measurements):
        return False
    for key in (
        "low_quarter_discharge_uniformity_percent",
        "flow_coefficient_of_variation_percent",
    ):
        value = uniformity.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            return False
    if not 0 <= uniformity["low_quarter_discharge_uniformity_percent"] <= 100:
        return False
    if uniformity["flow_coefficient_of_variation_percent"] < 0:
        return False
    positions = set()
    has_lateral_ids = [
        item.get("lateral_id") is not None
        for item in measurements
        if isinstance(item, dict)
    ]
    if len(has_lateral_ids) != len(measurements) or (any(has_lateral_ids) and not all(has_lateral_ids)):
        return False
    for item in measurements:
        if not isinstance(item, dict):
            return False
        flow = item.get("measured_flow_lph")
        if isinstance(flow, bool) or not isinstance(flow, (int, float)) or not math.isfinite(flow) or flow <= 0:
            return False
        position = item.get("position")
        if position not in {"head", "middle", "tail"}:
            return False
        positions.add(position)
        lateral_id = item.get("lateral_id")
        if lateral_id is not None and (
            not isinstance(lateral_id, str) or not lateral_id.strip()
        ):
            return False
    return positions == {"head", "middle", "tail"}


def _number(value, digits=2):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return "غير متاح"
    return f"{value:,.{digits}f}"



def _shown(value):
    if value is None:
        return "غير متاح"
    if isinstance(value, bool):
        return "نعم" if value else "لا"
    if isinstance(value, (int, float)):
        return _number(value, 3)
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, allow_nan=False)
    return str(value)


def _markdown_to_html(markdown):
    """Render the report's limited Markdown vocabulary as semantic HTML."""
    rendered = []
    lines = markdown.splitlines()
    index = 0
    in_list = False
    while index < len(lines):
        line = lines[index]
        if line.startswith("|") and index + 1 < len(lines) and lines[index + 1].startswith("|---"):
            if in_list:
                rendered.append("</ul>")
                in_list = False
            headers = [cell.strip() for cell in line.strip("|").split("|")]
            rendered.append("<table><thead><tr>")
            rendered.extend(f"<th scope=\"col\">{escape(cell)}</th>" for cell in headers)
            rendered.append("</tr></thead><tbody>")
            index += 2
            while index < len(lines) and lines[index].startswith("|"):
                cells = [cell.strip() for cell in lines[index].strip("|").split("|")]
                rendered.append("<tr>")
                rendered.extend(f"<td>{escape(cell)}</td>" for cell in cells)
                rendered.append("</tr>")
                index += 1
            rendered.append("</tbody></table>")
            continue
        if in_list and not line.startswith("- "):
            rendered.append("</ul>")
            in_list = False
        if not line:
            index += 1
            continue
        if line.startswith("### "):
            rendered.append(f"<h3>{escape(line[4:])}</h3>")
        elif line.startswith("## "):
            rendered.append(f"<h2>{escape(line[3:])}</h2>")
        elif line.startswith("# "):
            rendered.append(f"<h1>{escape(line[2:])}</h1>")
        elif line.startswith("- "):
            if not in_list:
                rendered.append("<ul>")
                in_list = True
            rendered.append(f"<li>{escape(line[2:])}</li>")
        else:
            rendered.append(f"<p>{escape(line)}</p>")
        index += 1
    if in_list:
        rendered.append("</ul>")
    return "\n".join(rendered)


def build_complete_plan_report(plan_result, language="ar"):
    """Build an Arabic Markdown and JSON summary from a complete-plan result.

    The report summarizes existing calculations. It does not recalculate
    hydraulics, alter schedules, or turn diagnostic observations into decisions.
    """
    if language not in {"ar", "fr", "en"}:
        raise ValueError("Report language must be one of: ar, fr, en.")
    if not isinstance(plan_result, dict):
        raise ValueError("Complete-plan report input must be a dictionary.")

    sector_design = _mapping(plan_result.get("sector_design"))
    soil_plan = _mapping(plan_result.get("soil_water_plan"))
    calendar = _mapping(plan_result.get("irrigation_calendar"))
    decision = _mapping(plan_result.get("decision_summary"))
    if not sector_design or not soil_plan or not calendar or not decision:
        raise ValueError(
            "Complete-plan report requires sector_design, soil_water_plan, "
            "irrigation_calendar, and decision_summary objects."
        )

    sector_items = sector_design.get("sectors", [])
    if not isinstance(sector_items, list):
        raise ValueError("sector_design.sectors must be a list.")
    field_measurements_by_sector = _mapping(
        plan_result.get("field_emitter_uniformity_by_sector")
    )
    sectors = []
    for item in sector_items:
        if not isinstance(item, dict):
            continue
        analysis = _mapping(item.get("analysis"))
        duty = _mapping(analysis.get("design_duty"))
        sector_analysis = _mapping(analysis.get("sector_analysis"))
        flow_distribution = _mapping(sector_analysis.get("emitter_flow_distribution"))
        emitter_type = sector_analysis.get("emitter_type")
        field_measurement = _mapping(field_measurements_by_sector.get(item.get("name")))
        field_uniformity = _mapping(field_measurement.get("uniformity"))
        has_field_measurement = _has_complete_field_emitter_measurement(field_measurement)
        has_incomplete_field_measurement = bool(field_measurement) and not has_field_measurement
        modeled = (
            emitter_type == "non_compensating"
            and bool(flow_distribution)
            and sector_analysis.get("manifold_converged") is True
        )
        uniformity = {
            "status": "modeled" if modeled else "not_estimated",
            "source": "hydraulic_model" if modeled else None,
            "emitter_type": emitter_type,
            "low_quarter_distribution_uniformity_percent": (
                flow_distribution.get("low_quarter_distribution_uniformity_percentage")
                if modeled else None
            ),
            "minimum_to_maximum_flow_ratio_percent": (
                flow_distribution.get("minimum_to_maximum_flow_ratio_percentage")
                if modeled else None
            ),
            "minimum_emitter_flow_lph": (
                flow_distribution.get("minimum_flow_lph") if modeled else None
            ),
            "maximum_emitter_flow_lph": (
                flow_distribution.get("maximum_flow_lph") if modeled else None
            ),
            "minimum_emitter_pressure_bar": sector_analysis.get("minimum_emitter_pressure_bar"),
            "maximum_emitter_pressure_bar": sector_analysis.get("maximum_emitter_pressure_bar"),
            "field_validation": (
                "completed" if has_field_measurement
                else "incomplete" if has_incomplete_field_measurement
                else "required"
            ),
            "field_measurement_required": not has_field_measurement,
            "field_measurement": dict(field_measurement) if field_measurement else None,
            "limitations": (
                "Hydraulic model estimate based on supplied emitter and pipe data. "
                "Field measurements are required to verify actual discharge uniformity, "
                "including manufacturing variation, clogging, wear, and operating conditions."
            ),
        }
        sectors.append({
            "name": item.get("name", "غير مسمى"),
            "design_flow_lph": duty.get("sector_design_flow_lph"),
            "design_flow_m3_s": duty.get("sector_design_flow_m3_s"),
            "operating_flow_m3_s": duty.get("operating_flow_m3_s"),
            "flow_difference_percent": duty.get("flow_difference_percent"),
            "operating_flow_matches_sector_design": duty.get(
                "operating_flow_matches_sector_design"
            ),
            "all_emitters_within_pressure_range": duty.get(
                "all_emitters_within_pressure_range"
            ),
            "emitter_flow_uniformity": uniformity,
            "npsh_analysis": analysis.get("npsh_analysis"),
        })

    soil_summary = _mapping(soil_plan.get("summary"))
    calendar_summary = _mapping(calendar.get("summary"))
    salinity = _mapping(decision.get("salinity_irrigation_assessment"))
    water_quality = _mapping(
        plan_result.get("water_quality_assessment")
        or decision.get("water_quality_assessment")
    )
    salt_load = _mapping(plan_result.get("salt_load_assessment"))
    salt_balance = _mapping(plan_result.get("salt_balance_assessment"))
    leaching_requirement = _mapping(plan_result.get("leaching_requirement_assessment"))
    network = _mapping(decision.get("network_pump_assessment"))
    network_analysis = _mapping(plan_result.get("network_pump_analysis"))
    pump_analysis = _mapping(network_analysis.get("pump_analysis"))
    pump_operating_point = _mapping(pump_analysis.get("operating_point"))
    pump_power = _mapping(pump_analysis.get("power"))
    npsh = _mapping(network_analysis.get("npsh_analysis"))
    wetting = _mapping(decision.get("drip_wetted_root_zone_assessment"))
    depth = _mapping(decision.get("depth_resolved_wetted_root_zone_assessment"))
    sensor_plans = _mapping(
        plan_result.get("soil_moisture_sensor_plans_by_sector")
    )
    warnings = decision.get("warnings", [])
    if not isinstance(warnings, list):
        warnings = [str(warnings)]
    reconciliation = _mapping(
        plan_result.get("soil_water_salinity_reconciliation")
    )
    reconciliation_summary = _mapping(reconciliation.get("summary"))
    soil_sector_items = soil_plan.get("sectors", [])
    if not isinstance(soil_sector_items, list):
        soil_sector_items = []
    soil_sector_summaries = []
    for item in soil_sector_items:
        if not isinstance(item, dict):
            continue
        trigger = _mapping(item.get("soil_water_trigger"))
        irrigation = _mapping(trigger.get("irrigation"))
        soil_sector_summaries.append({
            "name": item.get("name", "غير مسمى"),
            "estimated_runtime_hours": item.get("estimated_runtime_hours"),
            "gross_application_volume_l": irrigation.get(
                "gross_application_volume_l"
            ),
            "estimated_interval_days": irrigation.get(
                "estimated_interval_days"
            ),
        })
    salinity_plan = _mapping(plan_result.get("salinity_plan"))
    salinity_schedule = _mapping(salinity_plan.get("schedule"))
    salinity_sector_items = salinity_schedule.get("sectors", [])
    if not isinstance(salinity_sector_items, list):
        salinity_sector_items = []

    crop_specific_leaching_by_sector = {}
    for sector_name, sector_leaching in _mapping(
        salinity_plan.get("leaching_by_sector")
    ).items():
        if not isinstance(sector_leaching, dict):
            continue
        if sector_leaching.get("method") != "crop_specific_fao_high_frequency_drip_leaching":
            continue
        crop_rows = []
        for crop_plan in sector_leaching.get("crop_plans", []):
            if not isinstance(crop_plan, dict):
                continue
            profile = _mapping(crop_plan.get("salinity_profile"))
            application = _mapping(
                _mapping(crop_plan.get("leaching_plan")).get("application")
            )
            crop_rows.append({
                "crop_name": crop_plan.get("name"),
                "target_yield_potential_percent": profile.get(
                    "target_yield_potential_percent"
                ),
                "target_root_zone_ece_ds_m": profile.get(
                    "target_root_zone_ece_ds_m"
                ),
                "profile_source": profile.get("profile_source"),
                "required_leaching_fraction": profile.get(
                    "required_leaching_fraction"
                ),
                "required_leaching_percent": profile.get(
                    "required_leaching_percent"
                ),
                "screening_status": profile.get("screening_status"),
                "gross_application_volume_l": application.get(
                    "gross_application_volume_l"
                ),
                "estimated_runtime_hours": application.get(
                    "estimated_runtime_hours"
                ),
            })
        crop_specific_leaching_by_sector[sector_name] = {
            "crops": crop_rows,
            "sector_gross_application_volume_l": _mapping(
                sector_leaching.get("application")
            ).get("gross_application_volume_l"),
            "sector_estimated_runtime_hours": _mapping(
                sector_leaching.get("application")
            ).get("estimated_runtime_hours"),
            "sector_flow_lph": _mapping(
                sector_leaching.get("application")
            ).get("sector_flow_lph"),
            "target_yield_percent": salinity_plan.get("target_yield_percent"),
            "execution_scope": "salinity_screening_schedule_not_operational_calendar",
        }

    report = {
        "language": language,
        "title": "Integrated Irrigation Technical Report",
        "overall_hydraulic_status": decision.get("overall_hydraulic_status"),
        "sector_count": len(sectors),
        "sectors": sectors,
        "soil_water_summary": dict(soil_summary),
        "soil_water_sectors": soil_sector_summaries,
        "irrigation_calendar_summary": dict(calendar_summary),
        "salinity_assessment": dict(salinity) if salinity else None,
        "salinity_sector_schedule": [
            dict(item) for item in salinity_sector_items if isinstance(item, dict)
        ],
        "soil_water_salinity_reconciliation": (
            dict(reconciliation_summary) if reconciliation_summary else None
        ),
        "water_quality_assessment": dict(water_quality) if water_quality else None,
        "salt_load_assessment": dict(salt_load) if salt_load else None,
        "salt_balance_assessment": dict(salt_balance) if salt_balance else None,
        "leaching_requirement_assessment": dict(leaching_requirement) if leaching_requirement else None,
        "crop_specific_leaching_by_sector": (
            crop_specific_leaching_by_sector or None
        ),
        "network_pump_assessment": dict(network) if network else None,
        "network_pump_analysis": dict(network_analysis) if network_analysis else None,
        "pump_operating_point": dict(pump_operating_point) if pump_operating_point else None,
        "pump_power": dict(pump_power) if pump_power else None,
        "measured_pump_performance": dict(plan_result["measured_pump_performance"]) if isinstance(plan_result.get("measured_pump_performance"), dict) else None,
        "filter_pressure_trend": dict(plan_result["filter_pressure_trend"]) if isinstance(plan_result.get("filter_pressure_trend"), dict) else None,
        "filter_cleaning_assessment": dict(plan_result["filter_cleaning_assessment"]) if isinstance(plan_result.get("filter_cleaning_assessment"), dict) else None,
        "filter_backwash_demand": dict(plan_result["filter_backwash_demand"]) if isinstance(plan_result.get("filter_backwash_demand"), dict) else None,
        "fertigation_design": dict(plan_result["fertigation_design"]) if isinstance(plan_result.get("fertigation_design"), dict) else None,
        "fertigation_injector_assessment": dict(plan_result["fertigation_injector_assessment"]) if isinstance(plan_result.get("fertigation_injector_assessment"), dict) else None,
        "actual_fertigation_assessment": dict(plan_result["actual_fertigation_assessment"]) if isinstance(plan_result.get("actual_fertigation_assessment"), dict) else None,
        "metered_irrigation_event": dict(plan_result["metered_irrigation_event"]) if isinstance(plan_result.get("metered_irrigation_event"), dict) else None,
        "metered_irrigation_depth": dict(plan_result["metered_irrigation_depth"]) if isinstance(plan_result.get("metered_irrigation_depth"), dict) else None,
        "field_irrigation_application": dict(plan_result["field_irrigation_application"]) if isinstance(plan_result.get("field_irrigation_application"), dict) else None,
        "water_meter_accuracy_assessment": dict(plan_result["water_meter_accuracy_assessment"]) if isinstance(plan_result.get("water_meter_accuracy_assessment"), dict) else None,
        "npsh_analysis": dict(npsh) if npsh else None,
        "drip_wetted_root_zone_assessment": dict(wetting) if wetting else None,
        "depth_resolved_wetted_root_zone_assessment": dict(depth) if depth else None,
        "soil_moisture_sensor_plans_by_sector": (
            {name: dict(value) for name, value in sensor_plans.items() if isinstance(value, dict)}
            if sensor_plans else None
        ),
        "warnings": [str(value) for value in warnings],
    }

    hydraulic_status_labels = {
        "passed": {"ar": "ناجح", "fr": "Conforme", "en": "Passed"},
        "failed": {"ar": "فاشل", "fr": "Échec", "en": "Failed"},
        "partially_assessed": {
            "ar": "تقييم جزئي", "fr": "Évaluation partielle",
            "en": "Partially assessed",
        },
        "not_assessed": {"ar": "غير مقيم", "fr": "Non évalué", "en": "Not assessed"},
    }
    precision_note = {
        "ar": "يحفظ JSON الدقة الرقمية الأصلية. تُنسق قيم Markdown وHTML للعرض، غالباً بمنزلتين عشريتين، مع عرض بعض التدفقات بثلاث أو ست منازل.",
        "fr": "Le JSON conserve la précision numérique d’origine. Markdown et HTML arrondissent les valeurs pour l’affichage, généralement à deux décimales, avec certains débits à trois ou six décimales.",
        "en": "JSON preserves source numeric precision. Markdown and HTML format values for display, usually to two decimals, with selected flow values shown to three or six decimals.",
    }[language]
    overall_status = report.get("overall_hydraulic_status")
    overall_status_text = hydraulic_status_labels.get(
        overall_status, hydraulic_status_labels["not_assessed"]
    )[language]
    network_status_text = hydraulic_status_labels.get(
        network.get("status"), hydraulic_status_labels["not_assessed"]
    )[language]

    lines = [
        "# تقرير فني متكامل لتصميم وجدولة الري",
        "",
        "## الحالة العامة",
        f"- {precision_note}",
        f"- الحالة الهيدروليكية: {overall_status_text}",
        f"- عدد قطاعات الري: {report['sector_count']}",
        "",
        "## تصميم القطاعات",
        "| القطاع | التدفق التصميمي (ل/س) | التدفق التشغيلي (م³/ث) | فرق التدفق (%) | مطابقة التدفق | ضغط النقاطات | DU الهيدروليكي (%) | DU الحقلي (%) | نسبة الأدنى/الأعلى (%) | ضغط النقاطات الأدنى/الأعلى (bar) | حالة النموذج | التحقق الحقلي |",
        "|---|---:|---:|---:|---|---|---:|---:|---:|---|---|---|",
    ]
    for sector in sectors:
        flow_match = sector["operating_flow_matches_sector_design"]
        pressure_ok = sector["all_emitters_within_pressure_range"]
        field_measurement = _mapping(sector["emitter_flow_uniformity"].get("field_measurement"))
        field_stats = (
            _mapping(field_measurement.get("uniformity"))
            if sector["emitter_flow_uniformity"].get("field_validation") == "completed"
            else {}
        )
        lines.append(
            "| "
            + " | ".join([
                str(sector["name"]),
                _number(sector["design_flow_lph"]),
                _number(sector["operating_flow_m3_s"], 6),
                _number(sector["flow_difference_percent"]),
                str(flow_match) if flow_match is not None else "غير متاح",
                str(pressure_ok) if pressure_ok is not None else "غير متاح",
                _number(sector["emitter_flow_uniformity"]["low_quarter_distribution_uniformity_percent"]),
                _number(field_stats.get("low_quarter_discharge_uniformity_percent")),
                _number(sector["emitter_flow_uniformity"]["minimum_to_maximum_flow_ratio_percent"]),
                (
                    f"{_number(sector['emitter_flow_uniformity']['minimum_emitter_pressure_bar'])} / "
                    f"{_number(sector['emitter_flow_uniformity']['maximum_emitter_pressure_bar'])}"
                ),
                sector["emitter_flow_uniformity"]["status"],
                (
                    "مكتمل" if sector["emitter_flow_uniformity"]["field_validation"] == "completed"
                    else "غير مكتمل" if sector["emitter_flow_uniformity"]["field_validation"] == "incomplete"
                    else "مطلوب"
                ),
            ])
            + " |"
        )

    lines.extend([
        "",
        "",
        "## انتظام تصريف النقاطات والتحقق الحقلي",
        "- القيم الموسومة modeled تقديرات هيدروليكية من نموذج النقاطات غير المعوضة، وليست قياسات ميدانية.",
        "- يعرض DU الحقلي فقط عند إدخال قياسات تصريف فعلية. تقاس عينات ممثلة عند بداية الخط ووسطه ونهايته وتحت ضغط مستقر.",
        "- عند غياب توزيع التصريف المحسوب، تظهر الحالة not_estimated ولا يُفترض DU يساوي 100%.",
        "- القياسات الحقلية منفصلة عن التقديرات الهيدروليكية، ولا تستبدل قيم النموذج.",
        "",
        "## خطة مياه التربة",
        f"- توافق زمن التشغيل: {soil_summary.get('fits_available_runtime', 'غير متاح')}",
        f"- زمن التشغيل التسلسلي (ساعة): {_number(soil_summary.get('total_sequential_runtime_hours'))}",
        f"- أقصر فاصل ري (يوم): {_number(soil_summary.get('shortest_estimated_irrigation_interval_days'))}",
        f"- أطول فاصل ري (يوم): {_number(soil_summary.get('longest_estimated_irrigation_interval_days'))}",
        "",
        "## تقويم الري",
        f"- عدد أحداث الري: {calendar_summary.get('total_irrigation_events', 'غير متاح')}",
        f"- الأيام المتجاوزة للوقت المتاح: {len(calendar_summary.get('overloaded_days', [])) if isinstance(calendar_summary.get('overloaded_days', []), list) else 'غير متاح'}",
        f"- جميع الأيام ضمن الوقت المتاح: {calendar_summary.get('all_days_fit_available_runtime', 'غير متاح')}",
        "",
        "## جودة المياه والملوحة",
    ])
    if report["water_quality_assessment"] is None:
        lines.append("- تقييم جودة المياه: لم يُطلب")
    else:
        lines.extend([
            f"- تقييد الملوحة: {water_quality.get('salinity_restriction', 'غير متاح')}",
            f"- SAR: {_number(water_quality.get('sar'))}",
            f"- تقييد النفاذية: {water_quality.get('infiltration_restriction', 'غير متاح')}",
        ])
    if report["salinity_assessment"] is not None:
        lines.extend([
            f"- توافق طلب الري المعدل للملوحة مع الوقت المتاح: {salinity.get('fits_available_runtime', 'غير متاح')}",
            f"- زمن التشغيل بعد تعديل الملوحة (ساعة): {_number(salinity.get('total_runtime_hours'))}",
        ])
    else:
        lines.append("- تخطيط الغسيل المرتبط بالملوحة: لم يُطلب")

    lines.extend(["", "## تقدير احتياج الغسل الملحي بالتنقيط"])
    if report.get("leaching_requirement_assessment") is None:
        lines.append("- تقدير الغسل النظري: لم يُطلب")
    elif leaching_requirement.get("status") != "assessed":
        lines.append(
            "- تقدير الغسل النظري: غير مكتمل، المدخلات الناقصة: "
            + ", ".join(leaching_requirement.get("missing_inputs", []))
        )
    else:
        leaching_values = _mapping(leaching_requirement.get("leaching"))
        application_values = _mapping(leaching_requirement.get("application"))
        lines.extend([
            f"- كسر الغسل النظري (%): {_number(leaching_values.get('required_leaching_percent'))}",
            f"- عمق الري الصافي مع الغسل (مم): {_number(leaching_values.get('net_depth_including_leaching_mm'))}",
            f"- عمق الغسل الصافي الإضافي (مم): {_number(leaching_values.get('additional_net_leaching_depth_mm'))}",
            f"- حجم التطبيق الإجمالي التقديري (لتر): {_number(application_values.get('gross_application_volume_l'))}",
            f"- زمن التشغيل التقديري (ساعة): {_number(application_values.get('estimated_runtime_hours'))}",
            "- هذا تقدير نظري مستقل، ولا يضاف تلقائياً إلى تقويم الري أو موازنة الصرف المقاس.",
        ])
    lines.extend(["", "## الغسل الملحي المحسوب حسب المحصول ضمن خطة الملوحة"])
    if not report.get("crop_specific_leaching_by_sector"):
        lines.append("- الغسل حسب المحصول: لم يُفعّل نمط العتبات الخاصة بالمحاصيل")
    else:
        for sector_name, sector_assessment in report["crop_specific_leaching_by_sector"].items():
            lines.extend([
                f"### القطاع: {sector_name}",
                f"- هدف الغلة المستخدم (%): {_number(sector_assessment.get('target_yield_percent'), 0)}",
                "| المحصول | ECe المستهدف (dS/m) | مصدر العتبة | كسر الغسل (%) | حجم التطبيق الإجمالي (لتر) | زمن التشغيل (ساعة) |",
                "|---|---:|---|---:|---:|---:|",
            ])
            for crop in sector_assessment.get("crops", []):
                source = (
                    "FAO 29، المراجعة 1، الجدول 4"
                    if crop.get("profile_source") == "FAO_29_Rev1_Table_4"
                    else "عتبة موثقة مدخلة للمحصول"
                )
                lines.append(
                    "| " + " | ".join([
                        str(crop.get("crop_name", "غير محدد")),
                        _number(crop.get("target_root_zone_ece_ds_m")),
                        source,
                        _number(crop.get("required_leaching_percent")),
                        _number(crop.get("gross_application_volume_l")),
                        _number(crop.get("estimated_runtime_hours")),
                    ]) + " |"
                )
            lines.extend([
                f"- إجمالي حجم القطاع (لتر): {_number(sector_assessment.get('sector_gross_application_volume_l'))}",
                f"- زمن القطاع التقديري (ساعة): {_number(sector_assessment.get('sector_estimated_runtime_hours'))}",
                "- تُحسب أحجام المحاصيل منفصلة ثم تُجمع باستخدام تدفق القطاع. هذه نتائج خطة الملوحة النظرية وليست قياسات صرف ميدانية أو أحداثاً مضافة إلى تقويم الري التشغيلي.",
            ])
    lines.extend(["", "## موازنة كتلة الأملاح من القياسات الميدانية"])
    if report["salt_load_assessment"] is None:
        lines.append("- كتلة الأملاح الداخلة مع الري: لم تُطلب")
    elif salt_load.get("status") != "assessed":
        lines.append("- كتلة الأملاح الداخلة: غير مقيمة، القياسات الناقصة: " + ", ".join(salt_load.get("missing_measurements", [])))
    else:
        load_values = _mapping(salt_load.get("salt_load"))
        lines.append(f"- كتلة المواد الذائبة الداخلة مع الري (كغ): {_number(load_values.get('dissolved_solids_mass_kg'))}")
    if report["salt_balance_assessment"] is None:
        lines.append("- موازنة الأملاح بين الري والصرف: لم تُطلب")
    elif salt_balance.get("status") != "assessed":
        lines.append("- موازنة الأملاح: غير مقيمة، القياسات الناقصة: " + ", ".join(salt_balance.get("missing_measurements", [])))
    else:
        balance_values = _mapping(salt_balance.get("salt_balance"))
        lines.extend([
            f"- كتلة الأملاح الداخلة (كغ): {_number(balance_values.get('irrigation_salt_input_kg'))}",
            f"- كتلة الأملاح الخارجة مع الصرف المقاس (كغ): {_number(balance_values.get('measured_drainage_salt_export_kg'))}",
            f"- صافي موازنة المواد الذائبة (كغ): {_number(balance_values.get('net_dissolved_solids_balance_kg'))}",
            f"- حالة الموازنة: {balance_values.get('status', 'غير متاح')}",
        ])
    lines.append("- لا يُستنتج TDS من ECw، ولا تُحسب موازنة الصرف دون قياس TDS وحجم مياه الصرف للفترة والحدود الحقلية نفسها.")
    lines.extend(["", "## تفاصيل الاحتياج حسب القطاع"])
    if soil_sector_summaries:
        lines.append("| القطاع | حجم الإضافة الإجمالي (لتر) | زمن التشغيل (ساعة) | فاصل الري (يوم) |")
        lines.append("|---|---:|---:|---:|")
        for item in soil_sector_summaries:
            lines.append(
                "| " + " | ".join([
                    str(item["name"]),
                    _number(item["gross_application_volume_l"]),
                    _number(item["estimated_runtime_hours"]),
                    _number(item["estimated_interval_days"]),
                ]) + " |"
            )
    else:
        lines.append("- تفاصيل مياه التربة حسب القطاع: غير متاحة")
    if report["salinity_sector_schedule"]:
        lines.append("")
        lines.append("### الطلب اليومي بعد تعديل الملوحة")
        lines.append("| القطاع | الاحتياج اليومي (لتر) | زمن التشغيل (ساعة) |")
        lines.append("|---|---:|---:|")
        for item in report["salinity_sector_schedule"]:
            lines.append(
                "| " + " | ".join([
                    str(item.get("name", "غير مسمى")),
                    _number(item.get("daily_water_requirement_l")),
                    _number(item.get("runtime_hours")),
                ]) + " |"
            )
    if report["soil_moisture_sensor_plans_by_sector"]:
        sensor_heading = {
            "ar": "## قراءات حساسات رطوبة التربة حسب القطاع",
            "fr": "## Mesures des capteurs d’humidité du sol par secteur",
            "en": "## Root-zone soil-moisture sensor plans by sector",
        }[language]
        lines.extend(["", sensor_heading])
        for sector_name, sensor_plan in report["soil_moisture_sensor_plans_by_sector"].items():
            aggregation = _mapping(sensor_plan.get("sensor_aggregation"))
            irrigation = _mapping(sensor_plan.get("irrigation_plan"))
            decision_data = _mapping(sensor_plan.get("decision"))
            spatial = _mapping(aggregation.get("spatial_sensor_assessment"))
            calibration = _mapping(sensor_plan.get("sensor_calibration_assessment"))
            average = aggregation.get("measured_root_zone_average_vwc")
            layer_count = len(aggregation.get("sensor_layers", []))
            spatial_review = aggregation.get(
                "spatial_review_required",
                spatial.get("spatial_review_required") if spatial else "not_supplied",
            )
            raw_trigger_review = aggregation.get("raw_trigger_review_required", False)
            if calibration:
                sensor_calibrations = _mapping(calibration.get("sensors"))
                if sensor_calibrations:
                    calibration_status = calibration.get("status", "unknown")
                    if language == "ar":
                        lines.append(f"  - حالة المعايرة: {calibration_status}.")
                    elif language == "fr":
                        lines.append(f"  - État de l’étalonnage : {calibration_status}.")
                    else:
                        lines.append(f"  - Calibration status: {calibration_status}.")
                    for sensor_id, sensor_calibration in sensor_calibrations.items():
                        fit = _mapping(sensor_calibration.get("fit"))
                        r_squared = fit.get("r_squared")
                        rmse = fit.get("root_mean_square_error_vwc")
                        if language == "ar":
                            lines.append(
                                f"  - معايرة الحساس {sensor_id}: R²={_number(r_squared, 4)}، "
                                f"RMSE={_number(rmse, 4)}، العينات={fit.get('sample_count', 'غير متاح')}."
                            )
                        elif language == "fr":
                            lines.append(
                                f"  - Capteur {sensor_id} : R²={_number(r_squared, 4)}, "
                                f"RMSE={_number(rmse, 4)}, échantillons={fit.get('sample_count', 'indisponible')}."
                            )
                        else:
                            lines.append(
                                f"  - Sensor {sensor_id}: R²={_number(r_squared, 4)}, "
                                f"RMSE={_number(rmse, 4)}, samples={fit.get('sample_count', 'unavailable')}."
                            )
                else:
                    fit = _mapping(calibration.get("fit"))
                    calibration_status = calibration.get("status", "unknown")
                    r_squared = fit.get("r_squared")
                    rmse = fit.get("root_mean_square_error_vwc")
                    if language == "ar":
                        lines.append(
                            f"  - المعايرة: الحالة={calibration_status}، "
                            f"R²={_number(r_squared, 4)}، RMSE={_number(rmse, 4)}، "
                            f"عدد العينات={fit.get('sample_count', 'غير متاح')}."
                        )
                    elif language == "fr":
                        lines.append(
                            f"  - Étalonnage : état={calibration_status}, "
                            f"R²={_number(r_squared, 4)}, RMSE={_number(rmse, 4)}, "
                            f"échantillons={fit.get('sample_count', 'indisponible')}."
                        )
                    else:
                        lines.append(
                            f"  - Calibration: status={calibration_status}, "
                            f"R²={_number(r_squared, 4)}, RMSE={_number(rmse, 4)}, "
                            f"samples={fit.get('sample_count', 'unavailable')}."
                        )
            if spatial:
                vwc_spread = spatial.get("sensor_vwc_spread")
                water_spread = spatial.get("available_water_fraction_spread")
                if language == "ar":
                    lines.append(
                        f"  - تفاوت الرطوبة بين المواقع: فرق VWC={_number(vwc_spread, 4)}، "
                        f"وفرق الماء المتاح المتبقي={_number(water_spread, 3)}."
                    )
                elif language == "fr":
                    lines.append(
                        f"  - Variation spatiale : écart VWC={_number(vwc_spread, 4)}, "
                        f"écart de fraction d’eau disponible restante={_number(water_spread, 3)}."
                    )
                else:
                    lines.append(
                        f"  - Spatial variation: VWC spread={_number(vwc_spread, 4)}, "
                        f"available-water fraction spread={_number(water_spread, 3)}."
                    )
            if calibration.get("status") == "review_required":
                reasons = calibration.get("review_reasons", [])
                if not isinstance(reasons, list):
                    reasons = [str(reasons)]
                if language == "ar":
                    lines.append("  - يلزم التحقق من جودة المعايرة قبل اعتماد قرار الري.")
                    lines.extend(f"    - سبب المراجعة: {reason}" for reason in reasons)
                elif language == "fr":
                    lines.append("  - Vérification de l’étalonnage requise avant toute décision d’irrigation.")
                    lines.extend(f"    - Motif de vérification : {reason}" for reason in reasons)
                else:
                    lines.append("  - Calibration review is required before relying on the irrigation decision.")
                    lines.extend(f"    - Review reason: {reason}" for reason in reasons)
            if language == "ar":
                lines.append(
                    f"- {sector_name}: متوسط الرطوبة الحجمي={_number(average, 3)}، "
                    f"عدد الطبقات={layer_count}، القرار={decision_data.get('status')}، "
                    f"حالة الخطة={irrigation.get('status')}، "
                    f"مراجعة التوزيع المكاني={_shown(spatial_review)}، "
                    f"مراجعة عتبة RAW={_shown(raw_trigger_review)}، "
                    f"حجم الري المعتمد (لتر)={_number(irrigation.get('gross_application_volume_l'))}، "
                    f"زمن التشغيل (ساعة)={_number(irrigation.get('estimated_runtime_hours'))}"
                )
            elif language == "fr":
                lines.append(
                    f"- {sector_name}: VWC moyenne={_number(average, 3)}, "
                    f"couches={layer_count}, décision={decision_data.get('status')}, "
                    f"état du plan={irrigation.get('status')}, "
                    f"revue spatiale requise={_shown(spatial_review)}, "
                    f"vérification du seuil RAW={_shown(raw_trigger_review)}, "
                    f"volume programmé (L)={_number(irrigation.get('gross_application_volume_l'))}, "
                    f"durée (h)={_number(irrigation.get('estimated_runtime_hours'))}"
                )
            else:
                lines.append(
                    f"- {sector_name}: average VWC={_number(average, 3)}, "
                    f"layers={layer_count}, decision={decision_data.get('status')}, "
                    f"plan status={irrigation.get('status')}, "
                    f"spatial review required={_shown(spatial_review)}, "
                    f"RAW threshold review={_shown(raw_trigger_review)}, "
                    f"scheduled volume (L)={_number(irrigation.get('gross_application_volume_l'))}, "
                    f"runtime (h)={_number(irrigation.get('estimated_runtime_hours'))}"
                )
    if report["soil_water_salinity_reconciliation"] is not None:
        summary = report["soil_water_salinity_reconciliation"]
        lines.extend([
            "",
            "## مطابقة خطة مياه التربة مع خطة الملوحة",
            f"- القطاعات المقارنة: {summary.get('sector_count', 'غير متاح')}",
            f"- طلب الملوحة الأعلى: {summary.get('salinity_daily_demand_higher_count', 'غير متاح')}",
            f"- طلب مياه التربة الأعلى: {summary.get('salinity_daily_demand_lower_count', 'غير متاح')}",
            f"- ضمن هامش المقارنة: {summary.get('within_relative_tolerance_count', 'غير متاح')}",
            f"- غير قابلة للمقارنة: {summary.get('not_comparable_count', 'غير متاح')}",
            f"- موقوفة للتحقق من الحساسات: {summary.get('withheld_sensor_verification_count', 'غير متاح')}",
            f"- موقوفة لمراجعة الصرف: {summary.get('withheld_drainage_review_count', 'غير متاح')}",
            f"- تتطلب متابعة القياسات: {summary.get('monitoring_required_count', 'غير متاح')}",
            f"- بيانات الحساسات غير متوفرة: {summary.get('sensor_data_not_supplied_count', 'غير متاح')}",
            "- المقارنة تشخيصية ولا تمثل إذناً بتشغيل الري أو الغسل الملحي.",
        ])
    if report["network_pump_assessment"] is not None:
        lines.extend([
            "",
            "## مطابقة الشبكة والمضخة",
            f"- الحالة: {network_status_text}",
            f"- القطاع المرجعي: {network.get('sector_name', 'غير متاح')}",
            f"- فرق التدفق عن التصميم (%): {_number(network.get('flow_difference_percent'))}",
            f"- ارتفاع الضخ عند نقطة التشغيل (م): {_number(network.get('operating_head_m'))}",
            f"- الفحوصات الفاشلة: {', '.join(network.get('failed_checks', [])) or 'لا يوجد'}",
        ])
        sector_rows = network.get("sector_design_flow_assessments", [])
        if isinstance(sector_rows, list) and sector_rows:
            status_labels = {
                "passed": {"ar": "ناجح", "fr": "Conforme", "en": "Passed"},
                "failed": {"ar": "فاشل", "fr": "Échec", "en": "Failed"},
                "not_assessed": {"ar": "غير مقيم", "fr": "Non évalué", "en": "Not assessed"},
            }
            headings = {
                "ar": "نتائج توافق المضخة حسب القطاع",
                "fr": "Compatibilité de la pompe par secteur",
                "en": "Pump compatibility by sector",
            }
            flow_labels = {
                "ar": ("التدفق التصميمي", "التدفق المحسوب عند الضغط المتاح", "التدفق في فرع الشبكة", "فرق التدفق", "ضغط المدخل المتاح", "ضغط المدخل التصميمي", "الحد الأدنى لضغط النقاطة", "أدنى ضغط فعلي للنقاطات", "أعلى ضغط فعلي للنقاطات", "الحد الأقصى لضغط النقاطة", "هامش الضغط"),
                "fr": ("Débit de conception", "Débit calculé à la pression disponible", "Débit de branche réseau", "Écart de débit", "Pression d’entrée disponible", "Pression d’entrée de conception", "Pression minimale des goutteurs", "Pression minimale réelle des goutteurs", "Pression maximale réelle des goutteurs", "Pression maximale autorisée aux goutteurs", "Marge de pression"),
                "en": ("Design flow", "Calculated flow at available pressure", "Network branch flow", "Flow difference", "Available inlet pressure", "Design inlet pressure", "Minimum emitter pressure", "Actual minimum emitter pressure", "Actual maximum emitter pressure", "Maximum allowed emitter pressure", "Pressure margin"),
            }
            (
                design_label, actual_flow_label, operating_label, difference_label,
                available_label, design_inlet_label, required_label,
                minimum_emitter_label, maximum_emitter_actual_label,
                maximum_label, margin_label,
            ) = flow_labels[language]
            lines.extend(["", f"### {headings[language]}"])
            for sector_row in sector_rows:
                sector_row = _mapping(sector_row)
                status = status_labels.get(
                    sector_row.get("status"), status_labels["not_assessed"]
                )[language]
                lines.append(
                    f"- {sector_row.get('sector_name', 'غير مسمى')}: {status}, "
                    f"{design_label}={_shown(sector_row.get('design_flow_lph'))} L/h, "
                    f"{actual_flow_label}={_shown(sector_row.get('actual_sector_flow_lph'))} L/h, "
                    f"{operating_label}={_shown(sector_row.get('operating_flow_lph'))} L/h, "
                    f"{difference_label}={_shown(sector_row.get('flow_difference_percent'))} %, "
                    f"{available_label}={_shown(sector_row.get('available_pressure_bar'))} bar, "
                    f"{design_inlet_label}={_shown(sector_row.get('design_inlet_pressure_bar'))} bar, "
                    f"{required_label}={_shown(sector_row.get('minimum_required_pressure_bar'))} bar, "
                    f"{minimum_emitter_label}={_shown(sector_row.get('minimum_emitter_pressure_bar'))} bar, "
                    f"{maximum_emitter_actual_label}={_shown(sector_row.get('maximum_emitter_pressure_bar'))} bar, "
                    f"{maximum_label}={_shown(sector_row.get('maximum_allowed_pressure_bar'))} bar, "
                    f"{margin_label}={_shown(sector_row.get('pressure_margin_bar'))} bar"
                )

    measured_pump = _mapping(report.get("measured_pump_performance"))
    lines.extend(["", "## قياس أداء المضخة ميدانياً"])
    if measured_pump:
        measured_performance = _mapping(measured_pump.get("performance"))
        for label, key in [
            ("التدفق المقاس (م³/ساعة)", "measured_flow_m3_h"),
            ("الارتفاع الديناميكي الكلي المقاس (م)", "measured_total_dynamic_head_m"),
            ("القدرة الكهربائية المقاسة (kW)", "measured_electrical_input_power_kw"),
        ]:
            lines.append(f"- {label}: {_shown(_mapping(measured_pump.get('measurements')).get(key))}")
        for label, key in [
            ("كفاءة الماء إلى السلك (%)", "wire_to_water_efficiency_percent"),
            ("الطاقة النوعية (kWh/m³)", "specific_energy_consumption_kwh_per_m3"),
            ("اتساق القياسات الفيزيائي", "physical_consistency_status"),
        ]:
            lines.append(f"- {label}: {_shown(measured_performance.get(key))}")
        lines.append("- هذا تقييم لنقطة التشغيل من قياسات متزامنة، وليس منحنى أداء للمضخة.")
    else:
        lines.append("- القياسات الميدانية لأداء المضخة: لم تُدخل")

    filter_trend = _mapping(report.get("filter_pressure_trend"))
    lines.extend(["", "## متابعة فرق ضغط المرشح"])
    if filter_trend:
        trend = _mapping(filter_trend.get("trend"))
        for label, key in [
            ("آخر فرق ضغط (bar)", "latest_differential_pressure_bar"),
            ("عتبة التنظيف (bar)", "cleaning_threshold_bar"),
            ("ميل تغير الضغط (bar/30 يوم)", "slope_bar_per_30_days"),
            ("الأيام المتوقعة لبلوغ العتبة", "projected_days_to_cleaning_threshold"),
            ("حالة الاتجاه", "status"),
        ]:
            lines.append(f"- {label}: {_shown(trend.get(key))}")
        lines.append("- التوقع مؤشر صيانة يفترض استمرار الاتجاه المرصود عند تدفق مماثل.")
    else:
        lines.append("- سجل فرق ضغط المرشح: لم يُدخل")

    filter_cleaning = _mapping(report.get("filter_cleaning_assessment"))
    lines.extend(["", "## تقييم فعالية تنظيف المرشح"])
    if filter_cleaning:
        cleaning = _mapping(filter_cleaning.get("assessment"))
        for label, key in [
            ("انخفاض فرق الضغط (bar)", "pressure_drop_reduction_bar"),
            ("نسبة الانخفاض (%)", "pressure_drop_reduction_percent"),
            ("حالة التنظيف", "cleaning_status"),
        ]:
            lines.append(f"- {label}: {_shown(cleaning.get(key))}")
        lines.append("- يجب قياس الضغط قبل التنظيف وبعده عند تدفق مستقر ومتقارب.")
    else:
        lines.append("- تقييم التنظيف: لم يُدخل")

    backwash = _mapping(report.get("filter_backwash_demand"))
    lines.extend(["", "## احتياجات مياه الغسيل العكسي للمرشحات"])
    if backwash:
        per_filter = _mapping(backwash.get("per_filter"))
        per_cycle = _mapping(backwash.get("per_cycle"))
        daily = _mapping(backwash.get("daily"))
        makeup = _mapping(backwash.get("makeup_supply"))
        for label, value in [
            ("حجم الغسيل لكل مرشح (لتر)", per_filter.get("backwash_water_volume_l")),
            ("حجم الغسيل لكل دورة (لتر)", per_cycle.get("total_backwash_water_volume_l")),
            ("ذروة تدفق الغسيل (لتر/ساعة)", per_cycle.get("peak_backwash_flow_lph")),
            ("زمن دورة الغسيل (دقيقة)", per_cycle.get("elapsed_backwash_time_minutes")),
            ("حجم الغسيل اليومي (لتر)", daily.get("backwash_water_volume_l")),
            ("حجم الغسيل اليومي (م³)", daily.get("backwash_water_volume_m3")),
        ]:
            lines.append(f"- {label}: {_shown(value)}")
        if makeup:
            lines.append(f"- زمن تعويض مياه الغسيل (دقيقة): {_shown(makeup.get("estimated_refill_time_minutes"))}")
        lines.append("- يجب اعتماد تدفق الغسيل ومدته من بيانات المصنع عند ضغط التشغيل الفعلي.")
    else:
        lines.append("- بيانات الغسيل العكسي: لم تُدخل")

    fertigation_design = _mapping(report.get("fertigation_design"))
    injector_assessment = _mapping(report.get("fertigation_injector_assessment"))
    actual_fertigation = _mapping(report.get("actual_fertigation_assessment"))
    lines.extend(["", "## تصميم التسميد مع مياه الري"])
    if fertigation_design:
        rates = _mapping(fertigation_design.get("rates"))
        totals = _mapping(fertigation_design.get("totals"))
        for label, value in [
            ("معدل حقن المحلول المخزون (لتر/ساعة)", rates.get("stock_solution_injection_l_h")),
            ("كتلة السماد المطلوبة (كغ/ساعة)", rates.get("fertilizer_mass_kg_h")),
            ("كتلة العنصر الغذائي (كغ/ساعة)", rates.get("nutrient_mass_kg_h")),
            ("إجمالي حجم المحلول (لتر)", totals.get("stock_solution_volume_l")),
            ("إجمالي كتلة السماد (كغ)", totals.get("fertilizer_mass_kg")),
        ]:
            lines.append(f"- {label}: {_shown(value)}")
        lines.append("- تركيز العنصر المستهدف هو التركيز المضاف، وليس التركيز الكلي الموجود مسبقاً في ماء المصدر.")
    else:
        lines.append("- تصميم جرعة التسميد: لم يُدخل")
    lines.extend(["", "## معايرة حاقن السماد"])
    if injector_assessment:
        assessment = _mapping(injector_assessment.get("assessment"))
        for label, key in [
            ("تدفق الحاقن المقاس (لتر/ساعة)", "measured_injector_flow_lph"),
            ("فرق التدفق عن الاسمي (لتر/ساعة)", "flow_difference_lph"),
            ("انحراف التدفق (%)", "flow_deviation_percent"),
            ("حالة المعايرة", "status"),
        ]:
            lines.append(f"- {label}: {_shown(assessment.get(key))}")
    else:
        lines.append("- قياسات معايرة الحاقن: لم تُدخل")
    lines.extend(["", "## تركيز السماد المقاس أثناء الحقن"])
    if actual_fertigation:
        delivered = _mapping(actual_fertigation.get("delivered_concentration"))
        for label, key in [
            ("تركيز العنصر المضاف (ملغ/لتر)", "added_nutrient_concentration_mg_l"),
            ("تركيز العنصر في ماء المصدر (ملغ/لتر)", "source_nutrient_concentration_mg_l"),
            ("التركيز النهائي (ملغ/لتر)", "final_nutrient_concentration_mg_l"),
        ]:
            lines.append(f"- {label}: {_shown(delivered.get(key))}")
        lines.append("- يعتمد التقييم على قياسات متزامنة لتدفق الحاقن وتدفق الري وتركيز المحلول المخزون.")
    else:
        lines.append("- قياس تركيز التسميد الفعلي: لم يُدخل")

    metered_event = _mapping(report.get("metered_irrigation_event"))
    metered_depth = _mapping(report.get("metered_irrigation_depth"))
    lines.extend(["", "## التحقق من حجم حدث الري بالعداد"])
    if metered_event:
        meter = _mapping(metered_event.get("meter"))
        operation = _mapping(metered_event.get("operation"))
        runtime = _mapping(metered_event.get("runtime_adjustment"))
        for label, value in [
            ("حجم الري المقاس (م³)", meter.get("measured_event_volume_m3")),
            ("الحجم المستهدف (م³)", operation.get("planned_target_volume_m3")),
            ("انحراف الحجم (%)", operation.get("volume_deviation_percent")),
            ("التدفق المتوسط المقاس (م³/ساعة)", operation.get("measured_average_flow_m3_h")),
            ("حالة حدث الري", operation.get("status")),
            ("زمن التشغيل الكلي المقدر (دقيقة)", runtime.get("estimated_total_runtime_at_measured_flow_minutes")),
        ]:
            lines.append(f"- {label}: {_shown(value)}")
        flow_comparison = _mapping(metered_event.get("flow_comparison"))
        if flow_comparison:
            lines.append(f"- فرق التدفق عن التصميم (%): {_shown(flow_comparison.get('flow_difference_percent'))}")
        lines.append("- تعديل زمن التشغيل تقدير مبني على متوسط التدفق المقاس، وليس تحكماً آلياً.")
    else:
        lines.append("- قياسات عداد حدث الري: لم تُدخل")
    lines.extend(["", "## عمق الري المحسوب من حجم العداد"])
    if metered_depth:
        application = _mapping(metered_depth.get("application"))
        for label, key in [
            ("عمق الإضافة الإجمالي (ملم)", "gross_applied_depth_mm"),
            ("عمق الإضافة الصافي التقديري (ملم)", "estimated_net_depth_mm"),
            ("العمق الصافي المستهدف (ملم)", "target_net_depth_mm"),
            ("انحراف العمق الصافي (%)", "net_depth_deviation_percent"),
            ("حالة تطبيق العمق", "status"),
        ]:
            lines.append(f"- {label}: {_shown(application.get(key))}")
        lines.append("- العمق الصافي تقديري ويعتمد على كفاءة التطبيق المدخلة، ولا يمثل قياساً مباشراً لتخزين ماء التربة.")
    else:
        lines.append("- تقييم عمق الري: لم يُطلب")

    field_application = _mapping(report.get("field_irrigation_application"))
    lines.extend(["", "## موازنة مياه منطقة الجذور بعد الري"])
    if field_application:
        for label, key in [
            ("حجم الري المطبق (م³)", "applied_volume_m3"),
            ("عمق الماء المطبق (ملم)", "applied_water_depth_mm"),
            ("عمق الماء المخزن في منطقة الجذور (ملم)", "root_zone_stored_water_depth_mm"),
            ("حجم الماء المخزن في منطقة الجذور (م³)", "root_zone_stored_water_volume_m3"),
            ("كفاءة التخزين الظاهرية (%)", "apparent_application_efficiency_percentage"),
            ("عمق الماء غير المحسوب (ملم)", "unaccounted_water_depth_mm"),
            ("حجم الماء غير المحسوب (م³)", "unaccounted_water_volume_m3"),
            ("تجاوز التخزين حجم الري", "storage_exceeds_applied_water"),
        ]:
            lines.append(f"- {label}: {_shown(field_application.get(key))}")
        lines.append(f"- تفسير الميزان: {_shown(field_application.get('interpretation'))}")
        lines.append("- الماء غير المحسوب لا يمثل قياساً مباشراً للرشح العميق أو الجريان السطحي.")
    else:
        lines.append("- قياسات رطوبة التربة قبل الري وبعده: لم تُدخل")

    meter_accuracy = _mapping(report.get("water_meter_accuracy_assessment"))
    lines.extend(["", "## معايرة دقة عداد المياه"])
    if meter_accuracy:
        meter = _mapping(meter_accuracy.get("meter"))
        reference = _mapping(meter_accuracy.get("reference"))
        assessment = _mapping(meter_accuracy.get("assessment"))
        correction = _mapping(meter_accuracy.get("correction"))
        for label, value in [
            ("الحجم المشار إليه بالعداد (م³)", meter.get("indicated_volume_m3")),
            ("الحجم المرجعي (م³)", reference.get("reference_volume_m3")),
            ("خطأ العداد (%)", assessment.get("error_percent")),
            ("حد الخطأ المقبول (%)", assessment.get("acceptable_error_percent")),
            ("حالة المعايرة", assessment.get("status")),
            ("معامل التصحيح التشخيصي", correction.get("multiplicative_correction_factor")),
            ("الحجم المصحح التقديري (م³)", correction.get("corrected_volume_estimate_m3")),
        ]:
            lines.append(f"- {label}: {_shown(value)}")
        lines.append("- معامل التصحيح لا يطبق تلقائياً على أحداث الري. استخدمه بعد التأكد من ثبات خطأ العداد ضمن مجال التدفق الفعلي.")
    else:
        lines.append("- قياسات معايرة عداد المياه: لم تُدخل")

    lines.extend(["", "## تفاصيل المضخة ونقطة التشغيل"])
    if report["network_pump_analysis"] is None:
        lines.append("- تحليل الشبكة والمضخة: لم يُطلب")
    else:
        for label, value in [
            ("تدفق نقطة التشغيل (لتر/ساعة)", pump_operating_point.get("flow_lph")),
            ("تدفق نقطة التشغيل (م³/ث)", pump_operating_point.get("flow_m3_s")),
            ("ارتفاع المضخة عند نقطة التشغيل (م)", pump_operating_point.get("pump_head_m")),
            ("ارتفاع منحنى النظام عند نقطة التشغيل (م)", pump_operating_point.get("system_head_m")),
            ("القدرة الهيدروليكية (واط)", pump_power.get("hydraulic_power_w")),
            ("قدرة عمود المضخة (واط)", pump_power.get("shaft_power_w")),
            ("القدرة الكهربائية الداخلة (واط)", pump_power.get("electrical_input_power_w")),
            ("كفاءة المضخة (%)", pump_power.get("pump_efficiency_percent")),
            ("كفاءة المحرك (%)", pump_power.get("motor_efficiency_percent")),
        ]:
            lines.append(f"- {label}: {_shown(value)}")
        checks = _mapping(_mapping(network_analysis.get("operating_point_assessment")).get("checks"))
        if checks:
            lines.append("### فحوصات نقطة التشغيل")
            for check_name, check in checks.items():
                lines.append(f"- {check_name}: {_shown(_mapping(check).get('status'))}")
        hydraulics = _mapping(network_analysis.get("operating_point_hydraulics"))
        for label, key in [
            ("ضغط الجذر المتاح (bar)", "available_root_pressure_bar"),
            ("ضغط الجذر المطلوب (bar)", "required_root_pressure_bar"),
            ("فاقد الاحتكاك upstream (م)", "upstream_friction_loss_m"),
            ("الفاقد الموضعي upstream (م)", "upstream_local_loss_m"),
            ("فاقد الترشيح والمكونات المتسلسلة upstream (م)", "upstream_series_component_loss_m"),
        ]:
            lines.append(f"- {label}: {_shown(hydraulics.get(key))}")
        component_assessment = _mapping(
            hydraulics.get("upstream_series_component_assessment")
        )
        component_rows = component_assessment.get("components", [])
        if isinstance(component_rows, list) and component_rows:
            lines.append("### فاقد كل مرشح أو صمام أو مكون متسلسل")
            for component in component_rows:
                component = _mapping(component)
                lines.append(
                    f"- {component.get('name', 'component')}: "
                    f"{_shown(component.get('estimated_head_loss_m'))} m"
                )

    lines.extend(["", "## فحص NPSH"])
    if report["npsh_analysis"] is None:
        lines.append("- تقييم NPSH: لم يُطلب، لا تتوفر بيانات السحب الكافية")
    else:
        if npsh.get("meets_npsh_requirement") is None:
            lines.append("- حالة تقييم NPSH: غير مكتمل، قيمة NPSHr غير متاحة للمقارنة")
        else:
            lines.append(f"- حالة تقييم NPSH: {'مستوفى' if npsh.get('meets_npsh_requirement') else 'غير مستوفى'}")
        for label, key in [
            ("NPSHa المتاح (م)", "available_npsh_m"),
            ("NPSHr المطلوب (م)", "required_npsh_m"),
            ("هامش NPSH (م)", "npsh_margin_m"),
            ("هامش NPSH الأدنى المطلوب للمشروع (م)", "minimum_npsh_margin_m"),
            ("استيفاء هامش NPSH الأدنى", "meets_npsh_margin_requirement"),
            ("استيفاء متطلب NPSH الأساسي", "meets_npsh_requirement"),
            ("الضغط الجوي المطلق (bar)", "atmospheric_pressure_bar_absolute"),
            ("ضغط البخار المطلق (bar)", "vapor_pressure_bar_absolute"),
            ("ارتفاع السحب الساكن (م)", "static_suction_head_m"),
            ("فاقد السحب (م)", "suction_losses_m"),
        ]:
            lines.append(f"- {label}: {_shown(npsh.get(key))}")

    lines.extend(["", "## تفاصيل جودة المياه"])
    if report["water_quality_assessment"] is None:
        lines.append("- تقييم جودة المياه: لم يُطلب")
    else:
        ions = _mapping(water_quality.get("specific_ion_toxicity"))
        for key, label in [("sodium", "الصوديوم"), ("chloride", "الكلوريد"), ("boron", "البورون")]:
            ion = _mapping(ions.get(key))
            value = ion.get("input_meq_l")
            if value is None:
                value = ion.get("input_mg_l")
            lines.append(f"- {label}: {_shown(ion.get('restriction'))}, القيمة المدخلة: {_shown(value)}")
        lines.extend([
            f"- ECw عند 25°C (dS/m): {_shown(water_quality.get('ecw_ds_m_at_25_c'))}",
            f"- أساس تقييم النفاذية: {_shown(water_quality.get('infiltration_assessment_basis'))}",
            f"- طريقة التقييم: {_shown(water_quality.get('method'))}",
        ])

    lines.extend(["", "## تشخيص منطقة البلل والحساسات"])
    if report["drip_wetted_root_zone_assessment"] is None:
        lines.append("- التشخيص المكاني لمنطقة البلل: لم يُطلب")
    else:
        lines.append(
            f"- مراجعة التوزيع المكاني مطلوبة: {wetting.get('spatial_review_required', 'غير متاح')}"
        )
    if report["depth_resolved_wetted_root_zone_assessment"] is None:
        lines.append("- التشخيص حسب العمق: لم يُطلب")
    else:
        lines.append(
            f"- عدد طبقات العمق: {depth.get('depth_band_count', 'غير متاح')}"
        )
        lines.append(
            f"- مراجعة مكانية أو عمقية مطلوبة: {depth.get('spatial_or_depth_review_required', 'غير متاح')}"
        )
        lines.append("- هذا التشخيص وصفي ولا يصدر قرار ري.")

    lines.extend(["", "## تحذيرات ومراجعات"])
    if report["warnings"]:
        lines.extend(f"- {warning}" for warning in report["warnings"])
    else:
        lines.append("- لا توجد تحذيرات مسجلة في ملخص القرار.")

    lines.extend([
        "",
        "## حدود التقرير",
        "- يعرض التقرير نتائج النماذج والمدخلات المتاحة دون إعادة حسابها.",
        "- يجب التحقق من بيانات المضخة والأنابيب والتربة والمياه ميدانياً قبل التنفيذ.",
        "- لا يحوّل تشخيص الحساسات إلى قرار ري تلقائي.",
    ])
    markdown = "\n".join(lines)
    if language == "ar":
        markdown = markdown.replace("True", "نعم").replace("False", "لا")
    if language != "ar":
        translations = {"fr":{"الحالة العامة":"État général","الحالة الهيدروليكية":"État hydraulique","عدد قطاعات الري":"Nombre de secteurs","تصميم القطاعات":"Conception des secteurs","القطاع":"Secteur","التدفق التصميمي (ل/س)":"Débit de conception (L/h)","التدفق التشغيلي (م³/ث)":"Débit de fonctionnement (m³/s)","فرق التدفق (%)":"Écart de débit (%)","مطابقة التدفق":"Conformité du débit","ضغط النقاطات":"Pression des goutteurs","DU الهيدروليكي (%)":"DU hydraulique (%)","نسبة الأدنى/الأعلى (%)":"Rapport min./max. (%)","ضغط النقاطات الأدنى/الأعلى (bar)":"Pressions min./max. des goutteurs (bar)","حالة الانتظام":"État de l’uniformité","modeled":"modélisé","not_estimated":"non estimé","| مكتمل |":"| Terminé |","| غير مكتمل |":"| Incomplet |","| مطلوب |":"| Requis |","انتظام تصريف النقاطات والتحقق الحقلي":"Uniformité des goutteurs et validation au champ","القيم الموسومة modeled تقديرات هيدروليكية من نموذج النقاطات غير المعوضة، وليست قياسات ميدانية.":"Les valeurs « modeled » sont des estimations hydrauliques pour goutteurs non compensants, pas des mesures au champ.","يلزم قياس تصريف عينة ممثلة من النقاطات عند بداية الخط ووسطه ونهايته للتحقق من الانتظام الفعلي.":"Mesurez un échantillon représentatif en tête, au milieu et en fin de rampe pour vérifier l’uniformité réelle.","عند غياب توزيع التصريف المحسوب، تظهر الحالة not_estimated ولا يُفترض DU يساوي 100%.":"Sans distribution calculée, le statut est not_estimated. Aucune DU de 100 % n’est présumée.","غير متاح":"Non disponible","خطة مياه التربة":"Plan hydrique du sol","توافق زمن التشغيل":"Compatibilité de la durée de fonctionnement","زمن التشغيل التسلسلي (ساعة)":"Durée totale de fonctionnement (h)","أقصر فاصل ري (يوم)":"Intervalle minimal (jours)","أطول فاصل ري (يوم)":"Intervalle maximal (jours)","تقويم الري":"Calendrier d’irrigation","عدد أحداث الري":"Nombre d’événements","جودة المياه والملوحة":"Qualité de l’eau et salinité","تقييد الملوحة":"Restriction de salinité","تقييد النفاذية":"Restriction d’infiltration","تشخيص منطقة البلل والحساسات":"Diagnostic de la zone humidifiée et des capteurs","تحذيرات ومراجعات":"Alertes et vérifications","حدود التقرير":"Limites du rapport","هذا التشخيص وصفي ولا يصدر قرار ري.":"Ce diagnostic est descriptif et ne produit aucune décision d’irrigation.","True":"Oui","False":"Non","none":"aucune","تقرير فني متكامل لتصميم وجدولة الري":"Rapport technique intégré de conception et de planification de l’irrigation","جميع الأيام ضمن الوقت المتاح":"Tous les jours respectent la durée disponible","الأيام المتجاوزة للوقت المتاح":"Jours dépassant la durée disponible","تقييم جودة المياه: لم يُطلب":"Évaluation de la qualité de l’eau : non demandée","التشخيص المكاني لمنطقة البلل: لم يُطلب":"Diagnostic spatial de la zone humidifiée : non demandé","التشخيص حسب العمق: لم يُطلب":"Diagnostic par profondeur : non demandé","مراجعة التوزيع المكاني مطلوبة":"Une vérification de la distribution spatiale est requise","مراجعة مكانية أو عمقية مطلوبة":"Une vérification spatiale ou en profondeur est requise","لا توجد تحذيرات مسجلة في ملخص القرار.":"Aucune alerte n’est enregistrée dans le résumé de décision.","يعرض التقرير نتائج النماذج والمدخلات المتاحة دون إعادة حسابها.":"Le rapport présente les résultats des modèles et les données disponibles sans les recalculer.","يجب التحقق من بيانات المضخة والأنابيب والتربة والمياه ميدانياً قبل التنفيذ.":"Les données de la pompe, des conduites, du sol et de l’eau doivent être vérifiées sur le terrain avant l’exécution.","لا يحوّل تشخيص الحساسات إلى قرار ري تلقائي.":"Le diagnostic des capteurs ne devient pas une décision automatique d’irrigation.","تخطيط الغسيل المرتبط بالملوحة: لم يُطلب":"Plan de lessivage lié à la salinité : non demandé","تفاصيل الاحتياج حسب القطاع":"Détails des besoins par secteur","حجم الإضافة الإجمالي (لتر)":"Volume brut appliqué (L)","زمن التشغيل (ساعة)":"Durée de fonctionnement (h)","فاصل الري (يوم)":"Intervalle d’irrigation (jours)","تفاصيل مياه التربة حسب القطاع: غير متاحة":"Détails hydriques par secteur : non disponibles","الطلب اليومي بعد تعديل الملوحة":"Demande journalière après correction de salinité","الاحتياج اليومي (لتر)":"Besoin journalier (L)","مطابقة خطة مياه التربة مع خطة الملوحة":"Comparaison du bilan hydrique et du plan de salinité","القطاعات المقارنة":"Secteurs comparés","طلب الملوحة الأعلى":"Demande de salinité supérieure","طلب مياه التربة الأعلى":"Demande hydrique supérieure","ضمن هامش المقارنة":"Dans la tolérance de comparaison","غير قابلة للمقارنة":"Non comparables","مطابقة الشبكة والمضخة":"Conformité du réseau et de la pompe","الحالة:":"État :","القطاع المرجعي:":"Secteur de référence :","فرق التدفق عن التصميم (%)":"Écart de débit par rapport à la conception (%)","ارتفاع الضخ عند نقطة التشغيل (م)":"Hauteur manométrique au point de fonctionnement (m)","الفحوصات الفاشلة:":"Contrôles en échec :","لم يُطلب":"Non demandé"},"en":{"الحالة العامة":"Overall status","الحالة الهيدروليكية":"Hydraulic status","عدد قطاعات الري":"Number of sectors","تصميم القطاعات":"Sector design","القطاع":"Sector","التدفق التصميمي (ل/س)":"Design flow (L/h)","التدفق التشغيلي (م³/ث)":"Operating flow (m³/s)","فرق التدفق (%)":"Flow difference (%)","مطابقة التدفق":"Flow compliance","ضغط النقاطات":"Emitter pressure","DU الهيدروليكي (%)":"Hydraulic DU (%)","نسبة الأدنى/الأعلى (%)":"Minimum/maximum ratio (%)","ضغط النقاطات الأدنى/الأعلى (bar)":"Minimum/maximum emitter pressure (bar)","حالة الانتظام":"Uniformity status","modeled":"modeled","not_estimated":"not estimated","| مكتمل |":"| Completed |","| غير مكتمل |":"| Incomplete |","| مطلوب |":"| Required |","انتظام تصريف النقاطات والتحقق الحقلي":"Emitter discharge uniformity and field validation","القيم الموسومة modeled تقديرات هيدروليكية من نموذج النقاطات غير المعوضة، وليست قياسات ميدانية.":"Values marked modeled are hydraulic estimates for non-compensating emitters, not field measurements.","يلزم قياس تصريف عينة ممثلة من النقاطات عند بداية الخط ووسطه ونهايته للتحقق من الانتظام الفعلي.":"Measure representative emitters at lateral head, middle, and tail to verify actual uniformity.","عند غياب توزيع التصريف المحسوب، تظهر الحالة not_estimated ولا يُفترض DU يساوي 100%.":"When calculated flow distribution is unavailable, status is not_estimated. DU is not assumed to be 100%.","غير متاح":"Not available","خطة مياه التربة":"Soil-water plan","توافق زمن التشغيل":"Available runtime fit","زمن التشغيل التسلسلي (ساعة)":"Total sequential runtime (h)","أقصر فاصل ري (يوم)":"Shortest interval (days)","أطول فاصل ري (يوم)":"Longest interval (days)","تقويم الري":"Irrigation calendar","عدد أحداث الري":"Number of irrigation events","جودة المياه والملوحة":"Water quality and salinity","تقييد الملوحة":"Salinity restriction","تقييد النفاذية":"Infiltration restriction","تشخيص منطقة البلل والحساسات":"Wetted-zone and sensor diagnostics","تحذيرات ومراجعات":"Warnings and review items","حدود التقرير":"Report limitations","هذا التشخيص وصفي ولا يصدر قرار ري.":"This diagnostic is descriptive and does not issue an irrigation decision.","True":"Yes","False":"No","none":"none","تقرير فني متكامل لتصميم وجدولة الري":"Integrated Irrigation Design and Scheduling Technical Report","جميع الأيام ضمن الوقت المتاح":"All days fit available runtime","الأيام المتجاوزة للوقت المتاح":"Days exceeding available runtime","تقييم جودة المياه: لم يُطلب":"Water-quality assessment: not requested","التشخيص المكاني لمنطقة البلل: لم يُطلب":"Spatial wetted-zone diagnostic: not requested","التشخيص حسب العمق: لم يُطلب":"Depth-resolved diagnostic: not requested","مراجعة التوزيع المكاني مطلوبة":"Spatial distribution review required","مراجعة مكانية أو عمقية مطلوبة":"Spatial or depth review required","لا توجد تحذيرات مسجلة في ملخص القرار.":"No warnings are recorded in the decision summary.","يعرض التقرير نتائج النماذج والمدخلات المتاحة دون إعادة حسابها.":"The report presents model results and available inputs without recalculating them.","يجب التحقق من بيانات المضخة والأنابيب والتربة والمياه ميدانياً قبل التنفيذ.":"Pump, pipe, soil, and water data require field verification before implementation.","لا يحوّل تشخيص الحساسات إلى قرار ري تلقائي.":"Sensor diagnostics do not become an automatic irrigation decision.","تخطيط الغسيل المرتبط بالملوحة: لم يُطلب":"Salinity leaching plan: not requested","تفاصيل الاحتياج حسب القطاع":"Sector-level demand details","حجم الإضافة الإجمالي (لتر)":"Gross application volume (L)","زمن التشغيل (ساعة)":"Runtime (h)","فاصل الري (يوم)":"Irrigation interval (days)","تفاصيل مياه التربة حسب القطاع: غير متاحة":"Sector-level soil-water details: unavailable","الطلب اليومي بعد تعديل الملوحة":"Daily demand after salinity adjustment","الاحتياج اليومي (لتر)":"Daily water demand (L)","مطابقة خطة مياه التربة مع خطة الملوحة":"Soil-water and salinity plan reconciliation","القطاعات المقارنة":"Compared sectors","طلب الملوحة الأعلى":"Higher salinity-adjusted demand","طلب مياه التربة الأعلى":"Higher soil-water demand","ضمن هامش المقارنة":"Within comparison tolerance","غير قابلة للمقارنة":"Not comparable","مطابقة الشبكة والمضخة":"Network and pump consistency","الحالة:":"Status:","القطاع المرجعي:":"Reference sector:","فرق التدفق عن التصميم (%)":"Flow difference from design (%)","ارتفاع الضخ عند نقطة التشغيل (م)":"Pump head at operating point (m)","الفحوصات الفاشلة:":"Failed checks:","لم يُطلب":"Not requested"}}[language]
        for source in sorted(translations, key=len, reverse=True):
            markdown = markdown.replace(source, translations[source])
    extra_translations = {
        "الغسل الملحي المحسوب حسب المحصول ضمن خطة الملوحة": ("Lessivage calculé par culture dans le plan de salinité", "Crop-specific leaching calculated in the salinity plan"),
        "الغسل حسب المحصول: لم يُفعّل نمط العتبات الخاصة بالمحاصيل": ("Lessivage par culture : le mode des seuils spécifiques n’est pas activé", "Crop-specific leaching: crop-specific threshold mode is not enabled"),
        "هدف الغلة المستخدم (%)": ("Objectif de rendement utilisé (%)", "Target yield used (%)"),
        "المحصول": ("Culture", "Crop"),
        "ECe المستهدف (dS/m)": ("ECe cible (dS/m)", "Target ECe (dS/m)"),
        "مصدر العتبة": ("Source du seuil", "Threshold source"),
        "كسر الغسل (%)": ("Fraction de lessivage (%)", "Leaching fraction (%)"),
        "حجم التطبيق الإجمالي (لتر)": ("Volume brut appliqué (L)", "Gross application volume (L)"),
        "زمن التشغيل (ساعة)": ("Durée de fonctionnement (h)", "Runtime (h)"),
        "إجمالي حجم القطاع (لتر)": ("Volume brut total du secteur (L)", "Total sector gross volume (L)"),
        "زمن القطاع التقديري (ساعة)": ("Durée estimée du secteur (h)", "Estimated sector runtime (h)"),
        "FAO 29، المراجعة 1، الجدول 4": ("FAO 29, Révision 1, Tableau 4", "FAO 29 Rev. 1, Table 4"),
        "عتبة موثقة مدخلة للمحصول": ("Seuil documenté fourni pour la culture", "Documented crop-specific supplied threshold"),
        "تُحسب أحجام المحاصيل منفصلة ثم تُجمع باستخدام تدفق القطاع. هذه نتائج خطة الملوحة النظرية وليست قياسات صرف ميدانية أو أحداثاً مضافة إلى تقويم الري التشغيلي.": ("Les volumes sont calculés séparément par culture puis additionnés avec le débit du secteur. Ces résultats théoriques ne sont ni des mesures de drainage au champ ni des événements ajoutés au calendrier opérationnel.", "Crop volumes are calculated separately and then summed using sector flow. These are theoretical salinity-plan results, not field drainage measurements or events added to the operational irrigation calendar."),
        "تقدير احتياج الغسل الملحي بالتنقيط": ("Estimation du besoin de lessivage au goutte-à-goutte", "Drip leaching requirement estimate"),
        "تقدير الغسل النظري: لم يُطلب": ("Estimation du lessivage théorique : non demandée", "Theoretical leaching estimate: not requested"),
        "تقدير الغسل النظري: غير مكتمل، المدخلات الناقصة: ": ("Estimation du lessivage théorique incomplète, données manquantes : ", "Theoretical leaching estimate incomplete, missing inputs: "),
        "كسر الغسل النظري (%)": ("Fraction théorique de lessivage (%)", "Theoretical leaching fraction (%)"),
        "عمق الري الصافي مع الغسل (مم)": ("Profondeur nette avec lessivage (mm)", "Net depth including leaching (mm)"),
        "عمق الغسل الصافي الإضافي (مم)": ("Profondeur nette supplémentaire de lessivage (mm)", "Additional net leaching depth (mm)"),
        "حجم التطبيق الإجمالي التقديري (لتر)": ("Volume brut d’application estimé (L)", "Estimated gross application volume (L)"),
        "زمن التشغيل التقديري (ساعة)": ("Durée de fonctionnement estimée (h)", "Estimated runtime (h)"),
        "هذا تقدير نظري مستقل، ولا يضاف تلقائياً إلى تقويم الري أو موازنة الصرف المقاس.": ("Cette estimation théorique est indépendante et n’est pas ajoutée automatiquement au calendrier d’irrigation ni au bilan du drainage mesuré.", "This theoretical estimate is separate and is not automatically added to the irrigation calendar or measured drainage balance."),
        "فاقد الترشيح والمكونات المتسلسلة upstream (م)": ("Perte de charge des filtres et composants en série en amont (m)", "Upstream filter and series-component head loss (m)"),
        "فاقد كل مرشح أو صمام أو مكون متسلسل": ("Perte de charge de chaque filtre, vanne ou composant en série", "Head loss for each filter, valve, or series component"),
        "متابعة فرق ضغط المرشح": ("Suivi de la perte de charge du filtre", "Filter differential-pressure monitoring"),
        "آخر فرق ضغط (bar)": ("Dernière perte de charge (bar)", "Latest differential pressure (bar)"),
        "عتبة التنظيف (bar)": ("Seuil de nettoyage (bar)", "Cleaning threshold (bar)"),
        "ميل تغير الضغط (bar/30 يوم)": ("Pente de pression (bar/30 jours)", "Pressure trend slope (bar/30 days)"),
        "الأيام المتوقعة لبلوغ العتبة": ("Jours estimés avant le seuil", "Estimated days to threshold"),
        "حالة الاتجاه": ("État de la tendance", "Trend status"),
        "سجل فرق ضغط المرشح: لم يُدخل": ("Historique de pression du filtre : non fourni", "Filter pressure history: not supplied"),
        "تقييم فعالية تنظيف المرشح": ("Évaluation de l’efficacité du nettoyage du filtre", "Filter cleaning effectiveness assessment"),
        "انخفاض فرق الضغط (bar)": ("Réduction de la perte de charge (bar)", "Pressure-drop reduction (bar)"),
        "نسبة الانخفاض (%)": ("Pourcentage de réduction (%)", "Reduction percentage (%)"),
        "حالة التنظيف": ("État du nettoyage", "Cleaning status"),
        "تقييم التنظيف: لم يُدخل": ("Évaluation du nettoyage : non fournie", "Cleaning assessment: not supplied"),
        "احتياجات مياه الغسيل العكسي للمرشحات": ("Besoins en eau de contre-lavage des filtres", "Filter backwash water demand"),
        "حجم الغسيل لكل مرشح (لتر)": ("Volume de contre-lavage par filtre (L)", "Backwash volume per filter (L)"),
        "حجم الغسيل لكل دورة (لتر)": ("Volume de contre-lavage par cycle (L)", "Backwash volume per cycle (L)"),
        "ذروة تدفق الغسيل (لتر/ساعة)": ("Débit de pointe du contre-lavage (L/h)", "Peak backwash flow (L/h)"),
        "زمن دورة الغسيل (دقيقة)": ("Durée du cycle de contre-lavage (min)", "Backwash cycle duration (min)"),
        "حجم الغسيل اليومي (لتر)": ("Volume quotidien de contre-lavage (L)", "Daily backwash volume (L)"),
        "حجم الغسيل اليومي (م³)": ("Volume quotidien de contre-lavage (m³)", "Daily backwash volume (m³)"),
        "بيانات الغسيل العكسي: لم تُدخل": ("Données de contre-lavage : non fournies", "Backwash data: not supplied"),
        "يجب اعتماد تدفق الغسيل ومدته من بيانات المصنع عند ضغط التشغيل الفعلي.": ("Le débit et la durée doivent provenir des données fabricant à la pression réelle de fonctionnement.", "Use manufacturer backwash flow and duration at the actual operating pressure."),
        "التوقع مؤشر صيانة يفترض استمرار الاتجاه المرصود عند تدفق مماثل.": ("La projection est un indicateur de maintenance supposant la poursuite de la tendance à débit comparable.", "The projection is a maintenance indicator assuming the observed trend continues at comparable flow."),
        "يجب قياس الضغط قبل التنظيف وبعده عند تدفق مستقر ومتقارب.": ("Mesurer la pression avant et après nettoyage à débit stable et comparable.", "Measure pressure before and after cleaning at stable, comparable flow."),
        "تصميم التسميد مع مياه الري": ("Conception de la fertigation", "Fertigation design"),
        "معدل حقن المحلول المخزون (لتر/ساعة)": ("Débit d’injection de la solution mère (L/h)", "Stock solution injection rate (L/h)"),
        "كتلة السماد المطلوبة (كغ/ساعة)": ("Masse d’engrais requise (kg/h)", "Required fertilizer mass (kg/h)"),
        "كتلة العنصر الغذائي (كغ/ساعة)": ("Masse d’élément nutritif (kg/h)", "Nutrient mass (kg/h)"),
        "إجمالي حجم المحلول (لتر)": ("Volume total de solution (L)", "Total stock solution volume (L)"),
        "إجمالي كتلة السماد (كغ)": ("Masse totale d’engrais (kg)", "Total fertilizer mass (kg)"),
        "تركيز العنصر المستهدف هو التركيز المضاف، وليس التركيز الكلي الموجود مسبقاً في ماء المصدر.": ("La cible représente la concentration ajoutée, pas la concentration totale déjà présente dans l’eau source.", "The target is the added concentration, not the total concentration already present in source water."),
        "تصميم جرعة التسميد: لم يُدخل": ("Conception de la dose : non fournie", "Fertilizer dose design: not supplied"),
        "معايرة حاقن السماد": ("Étalonnage de l’injecteur d’engrais", "Fertilizer injector calibration"),
        "تدفق الحاقن المقاس (لتر/ساعة)": ("Débit mesuré de l’injecteur (L/h)", "Measured injector flow (L/h)"),
        "فرق التدفق عن الاسمي (لتر/ساعة)": ("Écart par rapport au débit nominal (L/h)", "Flow difference from nominal (L/h)"),
        "انحراف التدفق (%)": ("Écart de débit (%)", "Flow deviation (%)"),
        "حالة المعايرة": ("État de l’étalonnage", "Calibration status"),
        "قياسات معايرة الحاقن: لم تُدخل": ("Mesures d’étalonnage : non fournies", "Injector calibration measurements: not supplied"),
        "تركيز السماد المقاس أثناء الحقن": ("Concentration mesurée pendant la fertigation", "Measured nutrient concentration during fertigation"),
        "تركيز العنصر المضاف (ملغ/لتر)": ("Concentration nutritive ajoutée (mg/L)", "Added nutrient concentration (mg/L)"),
        "تركيز العنصر في ماء المصدر (ملغ/لتر)": ("Concentration nutritive dans l’eau source (mg/L)", "Source-water nutrient concentration (mg/L)"),
        "التركيز النهائي (ملغ/لتر)": ("Concentration finale (mg/L)", "Final nutrient concentration (mg/L)"),
        "يعتمد التقييم على قياسات متزامنة لتدفق الحاقن وتدفق الري وتركيز المحلول المخزون.": ("L’évaluation repose sur des mesures simultanées du débit d’injection, du débit d’irrigation et de la concentration de la solution mère.", "The assessment uses simultaneous injector-flow, irrigation-flow, and stock-solution concentration measurements."),
        "قياس تركيز التسميد الفعلي: لم يُدخل": ("Mesure de concentration réelle : non fournie", "Actual fertigation concentration measurement: not supplied"),
        "التحقق من حجم حدث الري بالعداد": ("Vérification du volume d’irrigation mesuré", "Metered irrigation event volume check"),
        "حجم الري المقاس (م³)": ("Volume mesuré (m³)", "Measured irrigation volume (m³)"),
        "الحجم المستهدف (م³)": ("Volume cible (m³)", "Target volume (m³)"),
        "انحراف الحجم (%)": ("Écart de volume (%)", "Volume deviation (%)"),
        "التدفق المتوسط المقاس (م³/ساعة)": ("Débit moyen mesuré (m³/h)", "Measured average flow (m³/h)"),
        "حالة حدث الري": ("État de l’événement", "Irrigation event status"),
        "زمن التشغيل الكلي المقدر (دقيقة)": ("Durée totale estimée (min)", "Estimated total runtime (min)"),
        "فرق التدفق عن التصميم (%)": ("Écart de débit par rapport à la conception (%)", "Flow difference from design (%)"),
        "قياسات عداد حدث الري: لم تُدخل": ("Mesures du compteur : non fournies", "Irrigation meter readings: not supplied"),
        "تعديل زمن التشغيل تقدير مبني على متوسط التدفق المقاس، وليس تحكماً آلياً.": ("La correction du temps est une estimation fondée sur le débit moyen mesuré, pas une commande automatique.", "Runtime correction is an estimate based on measured average flow, not automatic control."),
        "عمق الري المحسوب من حجم العداد": ("Profondeur d’irrigation calculée à partir du compteur", "Irrigation depth calculated from metered volume"),
        "عمق الإضافة الإجمالي (ملم)": ("Lame brute appliquée (mm)", "Gross applied depth (mm)"),
        "عمق الإضافة الصافي التقديري (ملم)": ("Lame nette estimée (mm)", "Estimated net applied depth (mm)"),
        "العمق الصافي المستهدف (ملم)": ("Lame nette cible (mm)", "Target net depth (mm)"),
        "انحراف العمق الصافي (%)": ("Écart de lame nette (%)", "Net depth deviation (%)"),
        "حالة تطبيق العمق": ("État de la profondeur appliquée", "Applied depth status"),
        "العمق الصافي تقديري ويعتمد على كفاءة التطبيق المدخلة، ولا يمثل قياساً مباشراً لتخزين ماء التربة.": ("La lame nette est estimée selon l’efficacité saisie et ne mesure pas directement le stockage d’eau dans le sol.", "Net depth is estimated from the supplied application efficiency and does not directly measure soil-water storage."),
        "تقييم عمق الري: لم يُطلب": ("Évaluation de la profondeur : non demandée", "Irrigation depth assessment: not requested"),
        "موازنة مياه منطقة الجذور بعد الري": ("Bilan hydrique de la zone racinaire après irrigation", "Root-zone water balance after irrigation"),
        "حجم الري المطبق (م³)": ("Volume d’irrigation appliqué (m³)", "Applied irrigation volume (m³)"),
        "عمق الماء المطبق (ملم)": ("Lame d’eau appliquée (mm)", "Applied water depth (mm)"),
        "عمق الماء المخزن في منطقة الجذور (ملم)": ("Lame stockée dans la zone racinaire (mm)", "Water stored in root zone (mm)"),
        "حجم الماء المخزن في منطقة الجذور (م³)": ("Volume stocké dans la zone racinaire (m³)", "Water volume stored in root zone (m³)"),
        "كفاءة التخزين الظاهرية (%)": ("Efficacité apparente de stockage (%)", "Apparent storage efficiency (%)"),
        "عمق الماء غير المحسوب (ملم)": ("Lame d’eau non comptabilisée (mm)", "Unaccounted water depth (mm)"),
        "حجم الماء غير المحسوب (م³)": ("Volume d’eau non comptabilisé (m³)", "Unaccounted water volume (m³)"),
        "تجاوز التخزين حجم الري": ("Le stockage dépasse le volume appliqué", "Storage exceeds applied volume"),
        "تفسير الميزان:": ("Interprétation du bilan :", "Balance interpretation:"),
        "الماء غير المحسوب لا يمثل قياساً مباشراً للرشح العميق أو الجريان السطحي.": ("L’eau non comptabilisée ne mesure pas directement le drainage profond ou le ruissellement.", "Unaccounted water is not a direct measurement of deep percolation or runoff."),
        "قياسات رطوبة التربة قبل الري وبعده: لم تُدخل": ("Mesures d’humidité avant et après irrigation : non fournies", "Soil moisture measurements before and after irrigation: not supplied"),
        "معايرة دقة عداد المياه": ("Étalonnage de la précision du compteur d’eau", "Water-meter accuracy calibration"),
        "الحجم المشار إليه بالعداد (م³)": ("Volume indiqué par le compteur (m³)", "Meter-indicated volume (m³)"),
        "الحجم المرجعي (م³)": ("Volume de référence (m³)", "Reference volume (m³)"),
        "خطأ العداد (%)": ("Erreur du compteur (%)", "Meter error (%)"),
        "حد الخطأ المقبول (%)": ("Erreur acceptable (%)", "Acceptable error (%)"),
        "حالة المعايرة": ("État de l’étalonnage", "Calibration status"),
        "معامل التصحيح التشخيصي": ("Facteur de correction indicatif", "Diagnostic correction factor"),
        "الحجم المصحح التقديري (م³)": ("Volume corrigé estimé (m³)", "Estimated corrected volume (m³)"),
        "معامل التصحيح لا يطبق تلقائياً على أحداث الري. استخدمه بعد التأكد من ثبات خطأ العداد ضمن مجال التدفق الفعلي.": ("Le facteur de correction n’est pas appliqué automatiquement aux événements. Vérifiez la stabilité de l’erreur dans la plage réelle de débit avant son utilisation.", "The correction factor is not automatically applied to irrigation events. Verify meter error stability across the actual flow range before using it."),
        "قياسات معايرة عداد المياه: لم تُدخل": ("Mesures d’étalonnage du compteur : non fournies", "Water-meter calibration readings: not supplied"),
        "قياس أداء المضخة ميدانياً": ("Mesure sur site des performances de la pompe", "Field measurement of pump performance"),
        "التدفق المقاس (م³/ساعة)": ("Débit mesuré (m³/h)", "Measured flow (m³/h)"),
        "الارتفاع الديناميكي الكلي المقاس (م)": ("Hauteur manométrique totale mesurée (m)", "Measured total dynamic head (m)"),
        "القدرة الكهربائية المقاسة (kW)": ("Puissance électrique mesurée (kW)", "Measured electrical input power (kW)"),
        "كفاءة الماء إلى السلك (%)": ("Rendement global eau-électricité (%)", "Wire-to-water efficiency (%)"),
        "الطاقة النوعية (kWh/m³)": ("Consommation énergétique spécifique (kWh/m³)", "Specific energy consumption (kWh/m³)"),
        "اتساق القياسات الفيزيائي": ("Cohérence physique des mesures", "Measurement physical consistency"),
        "هذا تقييم لنقطة التشغيل من قياسات متزامنة، وليس منحنى أداء للمضخة.": ("Évaluation du point de fonctionnement à partir de mesures simultanées, pas une courbe de pompe.", "Operating-point assessment from simultaneous measurements, not a pump performance curve."),
        "القياسات الميدانية لأداء المضخة: لم تُدخل": ("Mesures de terrain des performances de la pompe : non fournies", "Pump field measurements: not supplied"),
        "تفاصيل المضخة ونقطة التشغيل": ("Détails de la pompe et du point de fonctionnement", "Pump and operating-point details"),
        "تحليل الشبكة والمضخة: لم يُطلب": ("Analyse du réseau et de la pompe : non demandée", "Network and pump analysis: not requested"),
        "تدفق نقطة التشغيل (لتر/ساعة)": ("Débit au point de fonctionnement (L/h)", "Operating-point flow (L/h)"),
        "تدفق نقطة التشغيل (م³/ث)": ("Débit au point de fonctionnement (m³/s)", "Operating-point flow (m³/s)"),
        "ارتفاع المضخة عند نقطة التشغيل (م)": ("Hauteur de pompe au point de fonctionnement (m)", "Pump head at operating point (m)"),
        "ارتفاع منحنى النظام عند نقطة التشغيل (م)": ("Hauteur du réseau au point de fonctionnement (m)", "System head at operating point (m)"),
        "القدرة الهيدروليكية (واط)": ("Puissance hydraulique (W)", "Hydraulic power (W)"),
        "قدرة عمود المضخة (واط)": ("Puissance à l’arbre (W)", "Pump shaft power (W)"),
        "القدرة الكهربائية الداخلة (واط)": ("Puissance électrique absorbée (W)", "Electrical input power (W)"),
        "كفاءة المضخة (%)": ("Rendement de la pompe (%)", "Pump efficiency (%)"),
        "كفاءة المحرك (%)": ("Rendement du moteur (%)", "Motor efficiency (%)"),
        "فحوصات نقطة التشغيل": ("Contrôles du point de fonctionnement", "Operating-point checks"),
        "ضغط الجذر المتاح (bar)": ("Pression disponible à la racine (bar)", "Available network-root pressure (bar)"),
        "ضغط الجذر المطلوب (bar)": ("Pression requise à la racine (bar)", "Required network-root pressure (bar)"),
        "فاقد الاحتكاك upstream (م)": ("Perte de charge par frottement amont (m)", "Upstream friction head loss (m)"),
        "الفاقد الموضعي upstream (م)": ("Perte de charge singulière amont (m)", "Upstream minor head loss (m)"),
        "فاقد الترشيح (م)": ("Perte de charge de filtration (m)", "Filtration head loss (m)"),
        "فحص NPSH": ("Vérification NPSH", "NPSH assessment"),
        "حالة تقييم NPSH: غير مكتمل، قيمة NPSHr غير متاحة للمقارنة": ("Évaluation NPSH incomplète : NPSHr indisponible pour comparaison", "NPSH assessment incomplete: NPSHr unavailable for comparison"),
        "حالة تقييم NPSH: مستوفى": ("Évaluation NPSH : conforme", "NPSH assessment: meets requirement"),
        "حالة تقييم NPSH: غير مستوفى": ("Évaluation NPSH : non conforme", "NPSH assessment: does not meet requirement"),
        "تقييم NPSH: لم يُطلب، لا تتوفر بيانات السحب الكافية": ("Évaluation NPSH : non demandée, données d’aspiration insuffisantes", "NPSH assessment: not requested, suction data unavailable"),
        "NPSHa المتاح (م)": ("NPSHa disponible (m)", "Available NPSHa (m)"),
        "NPSHr المطلوب (م)": ("NPSHr requis (m)", "Required NPSHr (m)"),
        "هامش NPSH (م)": ("Marge NPSH (m)", "NPSH margin (m)"),
        "هامش NPSH الأدنى المطلوب للمشروع (م)": ("Marge NPSH minimale requise par le projet (m)", "Project minimum NPSH margin (m)"),
        "استيفاء هامش NPSH الأدنى": ("Respect de la marge NPSH minimale", "Minimum NPSH margin met"),
        "استيفاء متطلب NPSH الأساسي": ("Exigence NPSH de base satisfaite", "Base NPSH requirement met"),
        "استيفاء متطلب NPSH": ("Exigence NPSH satisfaite", "NPSH requirement met"),
        "الضغط الجوي المطلق (bar)": ("Pression atmosphérique absolue (bar)", "Absolute atmospheric pressure (bar)"),
        "ضغط البخار المطلق (bar)": ("Pression absolue de vapeur (bar)", "Absolute vapor pressure (bar)"),
        "ارتفاع السحب الساكن (م)": ("Hauteur statique d’aspiration (m)", "Static suction head (m)"),
        "فاقد السحب (م)": ("Pertes d’aspiration (m)", "Suction losses (m)"),
        "DU الحقلي (%)": ("DU mesurée au champ (%)", "Field-measured DU (%)"),
        "حالة النموذج": ("État du modèle", "Model status"),
        "التحقق الحقلي": ("Validation au champ", "Field validation"),
        "مكتمل": ("Effectué", "Completed"),
        "مطلوب": ("Requis", "Required"),
        "يعرض DU الحقلي فقط عند إدخال قياسات تصريف فعلية. تقاس عينات ممثلة عند بداية الخط ووسطه ونهايته وتحت ضغط مستقر.": ("La DU mesurée au champ s’affiche uniquement lorsque des mesures réelles sont saisies. Prélevez des échantillons représentatifs en tête, au milieu et en fin de rampe, sous pression stable.", "Field DU appears only when actual discharge measurements are supplied. Sample representative emitters at lateral head, middle, and tail under stable pressure."),
        "القياسات الحقلية منفصلة عن التقديرات الهيدروليكية، ولا تستبدل قيم النموذج.": ("Les mesures de terrain restent distinctes des estimations hydrauliques et ne remplacent pas les valeurs du modèle.", "Field measurements remain separate from hydraulic estimates and do not replace model values."),
        "DU الهيدروليكي (%)": ("DU hydraulique (%)", "Hydraulic DU (%)"),
        "DU الحقلي": ("DU mesurée au champ", "Field-measured DU"),
        "قياسات فعلية": ("Mesures de terrain", "Field measurements"),
        "لم تُدخل قياسات حقلية": ("Aucune mesure de terrain saisie", "No field measurements supplied"),
        "تفاصيل جودة المياه": ("Détails de la qualité de l’eau", "Water-quality details"),
        "موازنة كتلة الأملاح من القياسات الميدانية": ("Bilan de masse des sels à partir des mesures de terrain", "Field-measured salt mass balance"),
        "كتلة الأملاح الداخلة مع الري: لم تُطلب": ("Charge saline apportée par l’irrigation : non demandée", "Irrigation salt load: not requested"),
        "كتلة الأملاح الداخلة: غير مقيمة، القياسات الناقصة: ": ("Charge saline non évaluée, mesures manquantes : ", "Irrigation salt load not assessed, missing measurements: "),
        "موازنة الأملاح: غير مقيمة، القياسات الناقصة: ": ("Bilan salin non évalué, mesures manquantes : ", "Salt balance not assessed, missing measurements: "),
        "موازنة الأملاح بين الري والصرف: لم تُطلب": ("Bilan des sels entre irrigation et drainage : non demandé", "Irrigation and drainage salt balance: not requested"),
        "كتلة المواد الذائبة الداخلة مع الري (كغ):": ("Masse de matières dissoutes apportée par l’irrigation (kg) :", "Dissolved-solids mass applied with irrigation (kg):"),
        "كتلة الأملاح الداخلة (كغ):": ("Masse de sels entrante (kg) :", "Incoming salt mass (kg):"),
        "كتلة الأملاح الخارجة مع الصرف المقاس (كغ):": ("Masse de sels exportée par le drainage mesuré (kg) :", "Salt mass exported in measured drainage (kg):"),
        "صافي موازنة المواد الذائبة (كغ):": ("Bilan net des matières dissoutes (kg) :", "Net dissolved-solids balance (kg):"),
        "حالة الموازنة:": ("État du bilan :", "Balance status:"),
        "لا يُستنتج TDS من ECw، ولا تُحسب موازنة الصرف دون قياس TDS وحجم مياه الصرف للفترة والحدود الحقلية نفسها.": ("Le TDS n’est pas déduit de l’ECw. Aucun bilan de drainage n’est calculé sans mesures du TDS et du volume drainé sur la même période et les mêmes limites de parcelle.", "TDS is not inferred from ECw. No drainage balance is calculated without measured drainage TDS and volume for the same accounting period and field boundary."),
        "القيمة المدخلة:": ("Valeur saisie :", "Input value:"),
        "الصوديوم": ("Sodium", "Sodium"),
        "الكلوريد": ("Chlorure", "Chloride"),
        "البورون": ("Bore", "Boron"),
        "ECw عند 25°C (dS/m)": ("CEw à 25 °C (dS/m)", "ECw at 25°C (dS/m)"),
        "أساس تقييم النفاذية:": ("Base d’évaluation de l’infiltration :", "Infiltration assessment basis:"),
        "طريقة التقييم:": ("Méthode d’évaluation :", "Assessment method:"),
        "نعم": ("Oui", "Yes"),
        "لا": ("Non", "No"),
        "غير متاح": ("Non disponible", "Not available"),
    }
    if language != "ar":
        language_index = 0 if language == "fr" else 1
        for source, labels in sorted(extra_translations.items(), key=lambda item: len(item[0]), reverse=True):
            markdown = markdown.replace(source, labels[language_index])
    report["title"] = {"ar": "تقرير فني متكامل للري", "fr": "Rapport technique intégré", "en": "Integrated Irrigation Technical Report"}[language]
    report["markdown"] = markdown
    html_direction = "rtl" if language == "ar" else "ltr"
    html_title = escape(report["title"])
    report["html"] = (
        "<!doctype html>\n"
        f'<html lang="{language}" dir="{html_direction}">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{html_title}</title>\n"
        "<style>\n"
        "body{font-family:Arial,Tahoma,sans-serif;line-height:1.7;margin:2rem auto;"
        "padding:0 1.25rem;max-width:1000px;color:#17212b;background:#fff}"
        "table{border-collapse:collapse;width:100%;margin:1rem 0}"
        "th,td{border:1px solid #cbd5e1;padding:.45rem;text-align:start}"
        "th{background:#f1f5f9}li{margin:.2rem 0}"
        "@media print{body{margin:0;max-width:none;padding:0 8mm}}\n"
        "</style>\n</head>\n<body>\n"
        + _markdown_to_html(report["markdown"])
        + "\n</body>\n</html>\n"
    )
    report["json"] = json.dumps(
        {key: value for key, value in report.items() if key not in {"markdown", "html", "json"}},
        ensure_ascii=False,
        indent=2,
        allow_nan=False,
    )
    return report
