"""Readable technical reporting for integrated complete-plan results."""

import json
from html import escape


def _mapping(value):
    return value if isinstance(value, dict) else {}


def _number(value, digits=2):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return "غير متاح"
    return f"{value:,.{digits}f}"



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
    return "\\n".join(rendered)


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
        ])
    if report["network_pump_assessment"] is not None:
        lines.extend([
            "",
            "## مطابقة الشبكة والمضخة",
            f"- الحالة: {network.get('status', 'غير متاح')}",
            f"- القطاع المرجعي: {network.get('sector_name', 'غير متاح')}",
            f"- فرق التدفق عن التصميم (%): {_number(network.get('flow_difference_percent'))}",
            f"- ارتفاع الضخ عند نقطة التشغيل (م): {_number(network.get('operating_head_m'))}",
            f"- الفحوصات الفاشلة: {', '.join(network.get('failed_checks', [])) or 'لا يوجد'}",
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
    if language != "ar":
        translations = {"fr":{"الحالة العامة":"État général","الحالة الهيدروليكية":"État hydraulique","عدد قطاعات الري":"Nombre de secteurs","تصميم القطاعات":"Conception des secteurs","القطاع":"Secteur","التدفق التصميمي (ل/س)":"Débit de conception (L/h)","التدفق التشغيلي (م³/ث)":"Débit de fonctionnement (m³/s)","فرق التدفق (%)":"Écart de débit (%)","مطابقة التدفق":"Conformité du débit","ضغط النقاطات":"Pression des goutteurs","غير متاح":"Non disponible","خطة مياه التربة":"Plan hydrique du sol","توافق زمن التشغيل":"Compatibilité de la durée de fonctionnement","زمن التشغيل التسلسلي (ساعة)":"Durée totale de fonctionnement (h)","أقصر فاصل ري (يوم)":"Intervalle minimal (jours)","أطول فاصل ري (يوم)":"Intervalle maximal (jours)","تقويم الري":"Calendrier d’irrigation","عدد أحداث الري":"Nombre d’événements","جودة المياه والملوحة":"Qualité de l’eau et salinité","تقييد الملوحة":"Restriction de salinité","تقييد النفاذية":"Restriction d’infiltration","تشخيص منطقة البلل والحساسات":"Diagnostic de la zone humidifiée et des capteurs","تحذيرات ومراجعات":"Alertes et vérifications","حدود التقرير":"Limites du rapport","هذا التشخيص وصفي ولا يصدر قرار ري.":"Ce diagnostic est descriptif et ne produit aucune décision d’irrigation.","True":"Oui","False":"Non","none":"aucune","تقرير فني متكامل لتصميم وجدولة الري":"Rapport technique intégré de conception et de planification de l’irrigation","جميع الأيام ضمن الوقت المتاح":"Tous les jours respectent la durée disponible","الأيام المتجاوزة للوقت المتاح":"Jours dépassant la durée disponible","تقييم جودة المياه: لم يُطلب":"Évaluation de la qualité de l’eau : non demandée","التشخيص المكاني لمنطقة البلل: لم يُطلب":"Diagnostic spatial de la zone humidifiée : non demandé","التشخيص حسب العمق: لم يُطلب":"Diagnostic par profondeur : non demandé","مراجعة التوزيع المكاني مطلوبة":"Une vérification de la distribution spatiale est requise","مراجعة مكانية أو عمقية مطلوبة":"Une vérification spatiale ou en profondeur est requise","لا توجد تحذيرات مسجلة في ملخص القرار.":"Aucune alerte n’est enregistrée dans le résumé de décision.","يعرض التقرير نتائج النماذج والمدخلات المتاحة دون إعادة حسابها.":"Le rapport présente les résultats des modèles et les données disponibles sans les recalculer.","يجب التحقق من بيانات المضخة والأنابيب والتربة والمياه ميدانياً قبل التنفيذ.":"Les données de la pompe, des conduites, du sol et de l’eau doivent être vérifiées sur le terrain avant l’exécution.","لا يحوّل تشخيص الحساسات إلى قرار ري تلقائي.":"Le diagnostic des capteurs ne devient pas une décision automatique d’irrigation.","تخطيط الغسيل المرتبط بالملوحة: لم يُطلب":"Plan de lessivage lié à la salinité : non demandé","تفاصيل الاحتياج حسب القطاع":"Détails des besoins par secteur","حجم الإضافة الإجمالي (لتر)":"Volume brut appliqué (L)","زمن التشغيل (ساعة)":"Durée de fonctionnement (h)","فاصل الري (يوم)":"Intervalle d’irrigation (jours)","تفاصيل مياه التربة حسب القطاع: غير متاحة":"Détails hydriques par secteur : non disponibles","الطلب اليومي بعد تعديل الملوحة":"Demande journalière après correction de salinité","الاحتياج اليومي (لتر)":"Besoin journalier (L)","مطابقة خطة مياه التربة مع خطة الملوحة":"Comparaison du bilan hydrique et du plan de salinité","القطاعات المقارنة":"Secteurs comparés","طلب الملوحة الأعلى":"Demande de salinité supérieure","طلب مياه التربة الأعلى":"Demande hydrique supérieure","ضمن هامش المقارنة":"Dans la tolérance de comparaison","غير قابلة للمقارنة":"Non comparables","مطابقة الشبكة والمضخة":"Conformité du réseau et de la pompe","الحالة:":"État :","القطاع المرجعي:":"Secteur de référence :","فرق التدفق عن التصميم (%)":"Écart de débit par rapport à la conception (%)","ارتفاع الضخ عند نقطة التشغيل (م)":"Hauteur manométrique au point de fonctionnement (m)","الفحوصات الفاشلة:":"Contrôles en échec :","لم يُطلب":"Non demandé"},"en":{"الحالة العامة":"Overall status","الحالة الهيدروليكية":"Hydraulic status","عدد قطاعات الري":"Number of sectors","تصميم القطاعات":"Sector design","القطاع":"Sector","التدفق التصميمي (ل/س)":"Design flow (L/h)","التدفق التشغيلي (م³/ث)":"Operating flow (m³/s)","فرق التدفق (%)":"Flow difference (%)","مطابقة التدفق":"Flow compliance","ضغط النقاطات":"Emitter pressure","غير متاح":"Not available","خطة مياه التربة":"Soil-water plan","توافق زمن التشغيل":"Available runtime fit","زمن التشغيل التسلسلي (ساعة)":"Total sequential runtime (h)","أقصر فاصل ري (يوم)":"Shortest interval (days)","أطول فاصل ري (يوم)":"Longest interval (days)","تقويم الري":"Irrigation calendar","عدد أحداث الري":"Number of irrigation events","جودة المياه والملوحة":"Water quality and salinity","تقييد الملوحة":"Salinity restriction","تقييد النفاذية":"Infiltration restriction","تشخيص منطقة البلل والحساسات":"Wetted-zone and sensor diagnostics","تحذيرات ومراجعات":"Warnings and review items","حدود التقرير":"Report limitations","هذا التشخيص وصفي ولا يصدر قرار ري.":"This diagnostic is descriptive and does not issue an irrigation decision.","True":"Yes","False":"No","none":"none","تقرير فني متكامل لتصميم وجدولة الري":"Integrated Irrigation Design and Scheduling Technical Report","جميع الأيام ضمن الوقت المتاح":"All days fit available runtime","الأيام المتجاوزة للوقت المتاح":"Days exceeding available runtime","تقييم جودة المياه: لم يُطلب":"Water-quality assessment: not requested","التشخيص المكاني لمنطقة البلل: لم يُطلب":"Spatial wetted-zone diagnostic: not requested","التشخيص حسب العمق: لم يُطلب":"Depth-resolved diagnostic: not requested","مراجعة التوزيع المكاني مطلوبة":"Spatial distribution review required","مراجعة مكانية أو عمقية مطلوبة":"Spatial or depth review required","لا توجد تحذيرات مسجلة في ملخص القرار.":"No warnings are recorded in the decision summary.","يعرض التقرير نتائج النماذج والمدخلات المتاحة دون إعادة حسابها.":"The report presents model results and available inputs without recalculating them.","يجب التحقق من بيانات المضخة والأنابيب والتربة والمياه ميدانياً قبل التنفيذ.":"Pump, pipe, soil, and water data require field verification before implementation.","لا يحوّل تشخيص الحساسات إلى قرار ري تلقائي.":"Sensor diagnostics do not become an automatic irrigation decision.","تخطيط الغسيل المرتبط بالملوحة: لم يُطلب":"Salinity leaching plan: not requested","تفاصيل الاحتياج حسب القطاع":"Sector-level demand details","حجم الإضافة الإجمالي (لتر)":"Gross application volume (L)","زمن التشغيل (ساعة)":"Runtime (h)","فاصل الري (يوم)":"Irrigation interval (days)","تفاصيل مياه التربة حسب القطاع: غير متاحة":"Sector-level soil-water details: unavailable","الطلب اليومي بعد تعديل الملوحة":"Daily demand after salinity adjustment","الاحتياج اليومي (لتر)":"Daily water demand (L)","مطابقة خطة مياه التربة مع خطة الملوحة":"Soil-water and salinity plan reconciliation","القطاعات المقارنة":"Compared sectors","طلب الملوحة الأعلى":"Higher salinity-adjusted demand","طلب مياه التربة الأعلى":"Higher soil-water demand","ضمن هامش المقارنة":"Within comparison tolerance","غير قابلة للمقارنة":"Not comparable","مطابقة الشبكة والمضخة":"Network and pump consistency","الحالة:":"Status:","القطاع المرجعي:":"Reference sector:","فرق التدفق عن التصميم (%)":"Flow difference from design (%)","ارتفاع الضخ عند نقطة التشغيل (م)":"Pump head at operating point (m)","الفحوصات الفاشلة:":"Failed checks:","لم يُطلب":"Not requested"}}[language]
        for source in sorted(translations, key=len, reverse=True):
            markdown = markdown.replace(source, translations[source])
    report["title"] = {"ar": "تقرير فني متكامل للري", "fr": "Rapport technique intégré", "en": "Integrated Irrigation Technical Report"}[language]
    report["markdown"] = markdown
    html_direction = "rtl" if language == "ar" else "ltr"
    html_title = escape(report["title"])
    report["html"] = (
        "<!doctype html>\\n"
        f'<html lang="{language}" dir="{html_direction}">\\n'
        "<head>\\n"
        '<meta charset="utf-8">\\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\\n'
        f"<title>{html_title}</title>\\n"
        "<style>\\n"
        "body{font-family:Arial,Tahoma,sans-serif;line-height:1.7;margin:2rem auto;"
        "padding:0 1.25rem;max-width:1000px;color:#17212b;background:#fff}"
        "table{border-collapse:collapse;width:100%;margin:1rem 0}"
        "th,td{border:1px solid #cbd5e1;padding:.45rem;text-align:start}"
        "th{background:#f1f5f9}li{margin:.2rem 0}"
        "@media print{body{margin:0;max-width:none;padding:0 8mm}}\\n"
        "</style>\\n</head>\\n<body>\\n"
        + _markdown_to_html(report["markdown"])
        + "\\n</body>\\n</html>\\n"
    )
    report["json"] = json.dumps(
        {key: value for key, value in report.items() if key not in {"markdown", "html", "json"}},
        ensure_ascii=False,
        indent=2,
        allow_nan=False,
    )
    return report
