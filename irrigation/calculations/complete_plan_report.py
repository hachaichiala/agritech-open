"""Readable technical reporting for integrated complete-plan results."""

import json
from html import escape


def _mapping(value):
    return value if isinstance(value, dict) else {}


def _number(value, digits=2):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return "غير متاح"
    return f"{value:,.{digits}f}"


def build_complete_plan_report(plan_result):
    """Build an Arabic Markdown and JSON summary from a complete-plan result.

    The report summarizes existing calculations. It does not recalculate
    hydraulics, alter schedules, or turn diagnostic observations into decisions.
    """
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
    sectors = []
    for item in sector_items:
        if not isinstance(item, dict):
            continue
        analysis = _mapping(item.get("analysis"))
        duty = _mapping(analysis.get("design_duty"))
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
            "npsh_analysis": analysis.get("npsh_analysis"),
        })

    soil_summary = _mapping(soil_plan.get("summary"))
    calendar_summary = _mapping(calendar.get("summary"))
    salinity = _mapping(decision.get("salinity_irrigation_assessment"))
    water_quality = _mapping(decision.get("water_quality_assessment"))
    network = _mapping(decision.get("network_pump_assessment"))
    wetting = _mapping(decision.get("drip_wetted_root_zone_assessment"))
    depth = _mapping(decision.get("depth_resolved_wetted_root_zone_assessment"))
    warnings = decision.get("warnings", [])
    if not isinstance(warnings, list):
        warnings = [str(warnings)]

    report = {
        "title": "Integrated Irrigation Technical Report",
        "overall_hydraulic_status": decision.get("overall_hydraulic_status"),
        "sector_count": len(sectors),
        "sectors": sectors,
        "soil_water_summary": dict(soil_summary),
        "irrigation_calendar_summary": dict(calendar_summary),
        "salinity_assessment": dict(salinity) if salinity else None,
        "water_quality_assessment": dict(water_quality) if water_quality else None,
        "network_pump_assessment": dict(network) if network else None,
        "drip_wetted_root_zone_assessment": dict(wetting) if wetting else None,
        "depth_resolved_wetted_root_zone_assessment": dict(depth) if depth else None,
        "warnings": [str(value) for value in warnings],
    }

    lines = [
        "# تقرير فني متكامل لتصميم وجدولة الري",
        "",
        "## الحالة العامة",
        f"- الحالة الهيدروليكية: {report['overall_hydraulic_status'] or 'غير محددة'}",
        f"- عدد قطاعات الري: {report['sector_count']}",
        "",
        "## تصميم القطاعات",
        "| القطاع | التدفق التصميمي (ل/س) | التدفق التشغيلي (م³/ث) | فرق التدفق (%) | مطابقة التدفق | ضغط النقاطات |",
        "|---|---:|---:|---:|---|---|",
    ]
    for sector in sectors:
        flow_match = sector["operating_flow_matches_sector_design"]
        pressure_ok = sector["all_emitters_within_pressure_range"]
        lines.append(
            "| "
            + " | ".join([
                str(sector["name"]),
                _number(sector["design_flow_lph"]),
                _number(sector["operating_flow_m3_s"], 6),
                _number(sector["flow_difference_percent"]),
                str(flow_match) if flow_match is not None else "غير متاح",
                str(pressure_ok) if pressure_ok is not None else "غير متاح",
            ])
            + " |"
        )

    lines.extend([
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
    report["markdown"] = "\n".join(lines)
    report["html"] = (
        "<!doctype html>\n"
        '<html lang="ar" dir="rtl">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        "<title>تقرير فني متكامل للري</title>\n"
        "<style>\n"
        "body{font-family:Arial,Tahoma,sans-serif;line-height:1.7;margin:2rem auto;"
        "padding:0 1.25rem;max-width:1000px;color:#17212b;background:#fff}"
        "pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit}"
        "@media print{body{margin:0;max-width:none;padding:0 8mm}}\n"
        "</style>\n</head>\n<body>\n<pre>"
        + escape(report["markdown"])
        + "</pre>\n</body>\n</html>\n"
    )
    report["json"] = json.dumps(
        {key: value for key, value in report.items() if key not in {"markdown", "json"}},
        ensure_ascii=False,
        indent=2,
        allow_nan=False,
    )
    return report
