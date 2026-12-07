"""Readable technical reporting for integrated complete-plan results."""

import json
from html import escape


def _mapping(value):
    return value if isinstance(value, dict) else {}


def _number(value, digits=2):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return "غير متاح"
    return f"{value:,.{digits}f}"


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
        "language": language,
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
    markdown = "\n".join(lines)
    if language != "ar":
        translations = {"fr":{"الحالة العامة":"État général","الحالة الهيدروليكية":"État hydraulique","عدد قطاعات الري":"Nombre de secteurs","تصميم القطاعات":"Conception des secteurs","القطاع":"Secteur","التدفق التصميمي (ل/س)":"Débit de conception (L/h)","التدفق التشغيلي (م³/ث)":"Débit de fonctionnement (m³/s)","فرق التدفق (%)":"Écart de débit (%)","مطابقة التدفق":"Conformité du débit","ضغط النقاطات":"Pression des goutteurs","غير متاح":"Non disponible","خطة مياه التربة":"Plan hydrique du sol","توافق زمن التشغيل":"Compatibilité de la durée de fonctionnement","زمن التشغيل التسلسلي (ساعة)":"Durée totale de fonctionnement (h)","أقصر فاصل ري (يوم)":"Intervalle minimal (jours)","أطول فاصل ري (يوم)":"Intervalle maximal (jours)","تقويم الري":"Calendrier d’irrigation","عدد أحداث الري":"Nombre d’événements","جودة المياه والملوحة":"Qualité de l’eau et salinité","تقييد الملوحة":"Restriction de salinité","تقييد النفاذية":"Restriction d’infiltration","تشخيص منطقة البلل والحساسات":"Diagnostic de la zone humidifiée et des capteurs","تحذيرات ومراجعات":"Alertes et vérifications","حدود التقرير":"Limites du rapport","هذا التشخيص وصفي ولا يصدر قرار ري.":"Ce diagnostic est descriptif et ne produit aucune décision d’irrigation.","True":"Oui","False":"Non","none":"aucune","تقرير فني متكامل لتصميم وجدولة الري":"Rapport technique intégré de conception et de planification de l’irrigation","جميع الأيام ضمن الوقت المتاح":"Tous les jours respectent la durée disponible","الأيام المتجاوزة للوقت المتاح":"Jours dépassant la durée disponible","تقييم جودة المياه: لم يُطلب":"Évaluation de la qualité de l’eau : non demandée","التشخيص المكاني لمنطقة البلل: لم يُطلب":"Diagnostic spatial de la zone humidifiée : non demandé","التشخيص حسب العمق: لم يُطلب":"Diagnostic par profondeur : non demandé","مراجعة التوزيع المكاني مطلوبة":"Une vérification de la distribution spatiale est requise","مراجعة مكانية أو عمقية مطلوبة":"Une vérification spatiale ou en profondeur est requise","لا توجد تحذيرات مسجلة في ملخص القرار.":"Aucune alerte n’est enregistrée dans le résumé de décision.","يعرض التقرير نتائج النماذج والمدخلات المتاحة دون إعادة حسابها.":"Le rapport présente les résultats des modèles et les données disponibles sans les recalculer.","يجب التحقق من بيانات المضخة والأنابيب والتربة والمياه ميدانياً قبل التنفيذ.":"Les données de la pompe, des conduites, du sol et de l’eau doivent être vérifiées sur le terrain avant l’exécution.","لا يحوّل تشخيص الحساسات إلى قرار ري تلقائي.":"Le diagnostic des capteurs ne devient pas une décision automatique d’irrigation.","تخطيط الغسيل المرتبط بالملوحة: لم يُطلب":"Plan de lessivage lié à la salinité : non demandé","لم يُطلب":"Non demandé"},"en":{"الحالة العامة":"Overall status","الحالة الهيدروليكية":"Hydraulic status","عدد قطاعات الري":"Number of sectors","تصميم القطاعات":"Sector design","القطاع":"Sector","التدفق التصميمي (ل/س)":"Design flow (L/h)","التدفق التشغيلي (م³/ث)":"Operating flow (m³/s)","فرق التدفق (%)":"Flow difference (%)","مطابقة التدفق":"Flow compliance","ضغط النقاطات":"Emitter pressure","غير متاح":"Not available","خطة مياه التربة":"Soil-water plan","توافق زمن التشغيل":"Available runtime fit","زمن التشغيل التسلسلي (ساعة)":"Total sequential runtime (h)","أقصر فاصل ري (يوم)":"Shortest interval (days)","أطول فاصل ري (يوم)":"Longest interval (days)","تقويم الري":"Irrigation calendar","عدد أحداث الري":"Number of irrigation events","جودة المياه والملوحة":"Water quality and salinity","تقييد الملوحة":"Salinity restriction","تقييد النفاذية":"Infiltration restriction","تشخيص منطقة البلل والحساسات":"Wetted-zone and sensor diagnostics","تحذيرات ومراجعات":"Warnings and review items","حدود التقرير":"Report limitations","هذا التشخيص وصفي ولا يصدر قرار ري.":"This diagnostic is descriptive and does not issue an irrigation decision.","True":"Yes","False":"No","none":"none","تقرير فني متكامل لتصميم وجدولة الري":"Integrated Irrigation Design and Scheduling Technical Report","جميع الأيام ضمن الوقت المتاح":"All days fit available runtime","الأيام المتجاوزة للوقت المتاح":"Days exceeding available runtime","تقييم جودة المياه: لم يُطلب":"Water-quality assessment: not requested","التشخيص المكاني لمنطقة البلل: لم يُطلب":"Spatial wetted-zone diagnostic: not requested","التشخيص حسب العمق: لم يُطلب":"Depth-resolved diagnostic: not requested","مراجعة التوزيع المكاني مطلوبة":"Spatial distribution review required","مراجعة مكانية أو عمقية مطلوبة":"Spatial or depth review required","لا توجد تحذيرات مسجلة في ملخص القرار.":"No warnings are recorded in the decision summary.","يعرض التقرير نتائج النماذج والمدخلات المتاحة دون إعادة حسابها.":"The report presents model results and available inputs without recalculating them.","يجب التحقق من بيانات المضخة والأنابيب والتربة والمياه ميدانياً قبل التنفيذ.":"Pump, pipe, soil, and water data require field verification before implementation.","لا يحوّل تشخيص الحساسات إلى قرار ري تلقائي.":"Sensor diagnostics do not become an automatic irrigation decision.","تخطيط الغسيل المرتبط بالملوحة: لم يُطلب":"Salinity leaching plan: not requested","لم يُطلب":"Not requested"}}[language]
        for source in sorted(translations, key=len, reverse=True):
            markdown = markdown.replace(source, translations[source])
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
