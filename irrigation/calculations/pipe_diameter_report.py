"""Structured JSON-ready and Markdown reporting for pipe diameter decisions."""

import json
from html import escape


def _number(value, digits=3):
    if value is None:
        return "غير متاح"
    return f"{value:,.{digits}f}"


def build_pipe_diameter_report(decision_result, language="ar"):
    """Build a concise report from analyze_pipe_diameter_decision output.

    The returned data is JSON-serializable. The Markdown version is intended
    for readable technical summaries and preserves units in every value.
    """
    if language not in {"ar", "fr", "en"}:
        raise ValueError("Report language must be one of: ar, fr, en.")
    if not isinstance(decision_result, dict):
        raise ValueError("Decision result must be a dictionary.")

    recommendation = decision_result.get("recommendation")
    comparison = decision_result.get("hydraulic_and_economic_comparison")
    lifecycle = decision_result.get("life_cycle_analysis")
    if not isinstance(recommendation, dict):
        raise ValueError("Decision recommendation is required.")
    if not isinstance(comparison, dict) or not isinstance(comparison.get("scenarios"), list):
        raise ValueError("Hydraulic and economic scenarios are required.")
    if not isinstance(lifecycle, dict) or not isinstance(lifecycle.get("scenarios"), list):
        raise ValueError("Life-cycle analysis is required.")

    lifecycle_by_diameter = {
        item.get("pipe_diameter_m"): item
        for item in lifecycle["scenarios"]
        if isinstance(item, dict)
    }
    velocity_by_diameter = {
        item.get("pipe_diameter_m"): item
        for item in decision_result.get("velocity_assessments", [])
        if isinstance(item, dict)
    }
    pressure_by_diameter = {
        item.get("pipe_diameter_m"): item
        for item in decision_result.get("pressure_assessments", [])
        if isinstance(item, dict)
    }

    alternatives = []
    for scenario in comparison["scenarios"]:
        if not isinstance(scenario, dict):
            raise ValueError("Each comparison scenario must be a dictionary.")
        diameter = scenario.get("pipe_diameter_m")
        velocity = velocity_by_diameter.get(diameter)
        pressure = pressure_by_diameter.get(diameter)
        item = {
            "pipe_diameter_m": diameter,
            "hydraulic_status": scenario.get("status"),
            "economic_status": scenario.get("economic_status"),
            "velocity_assessment": dict(velocity) if velocity else None,
            "pressure_assessment": dict(pressure) if pressure else None,
        }
        analysis = scenario.get("analysis")
        if isinstance(analysis, dict):
            pump = analysis.get("pump_analysis", {})
            point = pump.get("operating_point", {})
            power = pump.get("power", {})
            item["operating_point"] = {
                "flow_m3_s": point.get("flow_m3_s"),
                "flow_l_s": (
                    point.get("flow_m3_s") * 1000
                    if point.get("flow_m3_s") is not None else None
                ),
                "head_m": point.get("head_m"),
            }
            item["power"] = {
                "hydraulic_power_w": power.get("hydraulic_power_w"),
                "shaft_power_w": power.get("shaft_power_w"),
                "electrical_input_power_w": power.get("electrical_input_power_w"),
                "pump_efficiency_percent": power.get("pump_efficiency_percent"),
                "motor_efficiency_percent": power.get("motor_efficiency_percent"),
            }
            motor_check = pump.get("motor_power_check")
            if motor_check is not None:
                item["motor_power_check"] = dict(motor_check)
        economics = scenario.get("economics")
        if isinstance(economics, dict):
            item["economics"] = {
                "pipe_purchase_cost_tnd": economics.get("pipe_purchase_cost_tnd"),
                "energy_cost_over_period_tnd": economics.get("energy_cost_over_period_tnd"),
                "total_cost_over_period_tnd": economics.get("total_cost_over_period_tnd"),
            }
        life = lifecycle_by_diameter.get(diameter)
        if isinstance(life, dict) and life.get("status") == "calculated":
            costs = life.get("costs", {})
            item["life_cycle_cost"] = {
                "net_present_life_cycle_cost_tnd": costs.get(
                    "net_present_life_cycle_cost_tnd"
                ),
                "undiscounted_life_cycle_cost_tnd": costs.get(
                    "undiscounted_life_cycle_cost_tnd"
                ),
            }
        else:
            item["life_cycle_cost"] = None
        if scenario.get("error"):
            item["error"] = scenario["error"]
        alternatives.append(item)

    payback = decision_result.get("payback_analysis") or {}
    sensitivity = decision_result.get("sensitivity_analysis")
    report = {
        "language": language,
        "title": "Pipe Diameter Technical Decision Report",
        "recommendation": dict(recommendation),
        "alternatives": alternatives,
        "payback_comparisons": list(payback.get("comparisons", [])),
        "velocity_limits_m_s": dict(recommendation.get("velocity_limits_m_s", {})),
        "sensitivity": None if sensitivity is None else {
            "case_count": sensitivity.get("case_count"),
            "successful_case_count": sensitivity.get("successful_case_count"),
            "recommendation_counts": dict(sensitivity.get("recommendation_counts", {})),
            "recommendation_is_stable": sensitivity.get("recommendation_is_stable"),
            "stable_recommended_diameter_m": sensitivity.get(
                "stable_recommended_diameter_m"
            ),
        },
        "decision_notes": list(decision_result.get("decision_notes", [])),
        "missing_or_unverified_inputs": list(
            decision_result.get("missing_or_unverified_inputs", [])
        ),
        "method": decision_result.get("method"),
    }

    lines = [
        "# تقرير فني لاختيار قطر أنبوب التغذية",
        "",
        "## التوصية",
        f"- الحالة: {report['recommendation'].get('status', 'غير محدد')}",
        f"- القطر المقترح: {_number(report['recommendation'].get('pipe_diameter_m'))} م",
        f"- صافي القيمة الحالية: {_number(report['recommendation'].get('net_present_life_cycle_cost_tnd'), 2)} دينار",
        "",
        "## حدود السرعة",
        (
            f"- الحد الأدنى: {_number(report["velocity_limits_m_s"].get("minimum"))} م/ث\\n"
            f"- الحد الأقصى: {_number(report["velocity_limits_m_s"].get("maximum"))} م/ث"
            if report["velocity_limits_m_s"] else
            "لم تُحدد حدود سرعة في بيانات التوصية."
        ),
        "",
        "## مقارنة البدائل",
        "| القطر (م) | الحالة الهيدروليكية | الضغط | السرعة (م/ث) | تقييم السرعة | التدفق (ل/ث) | HMT (م) | قدرة العمود (كW) | شراء الأنبوب (د.ت) | الطاقة (د.ت) | NPV (د.ت) |",
        "|---:|---|---|---:|---|---:|---:|---:|---:|---:|---:|",
    ]
    for item in alternatives:
        point = item.get("operating_point") or {}
        power = item.get("power") or {}
        economics = item.get("economics") or {}
        life = item.get("life_cycle_cost") or {}
        velocity = item.get("velocity_assessment") or {}
        pressure = item.get("pressure_assessment") or {}
        shaft_kw = power.get("shaft_power_w")
        lines.append(
            "| "
            + " | ".join([
                _number(item.get("pipe_diameter_m")),
                str(item.get("hydraulic_status") or "غير محدد"),
                str(pressure.get("status") or "غير متاح"),
                _number(velocity.get("velocity_m_s")),
                str(velocity.get("assessment") or "غير متاح"),
                _number(point.get("flow_l_s")),
                _number(point.get("head_m")),
                _number(shaft_kw / 1000 if shaft_kw is not None else None),
                _number(economics.get("pipe_purchase_cost_tnd"), 2),
                _number(economics.get("energy_cost_over_period_tnd"), 2),
                _number(life.get("net_present_life_cycle_cost_tnd"), 2),
            ])
            + " |"
        )

    lines.extend(["", "## فترة الاسترداد"])
    if report["payback_comparisons"]:
        lines.extend([
            "| القطر الأصغر (م) | القطر الأكبر (م) | فرق الشراء (د.ت) | الوفر السنوي (د.ت) | الاسترداد (سنة) | الحالة |",
            "|---:|---:|---:|---:|---:|---|",
        ])
        for item in report["payback_comparisons"]:
            lines.append(
                "| "
                + " | ".join([
                    _number(item.get("smaller_diameter_m")),
                    _number(item.get("larger_diameter_m")),
                    _number(item.get("extra_pipe_purchase_cost_tnd"), 2),
                    _number(item.get("annual_electricity_cost_savings_tnd"), 2),
                    _number(item.get("payback_period_years"), 2),
                    str(item.get("status")),
                ])
                + " |"
            )
    else:
        lines.append("لا تتوفر بدائل ناجحة كافية لحساب فترة الاسترداد.")

    lines.extend(["", "## تحليل الحساسية"])
    if report["sensitivity"] is None:
        lines.append("لم يُطلب تحليل الحساسية.")
    else:
        lines.append(
            f"- عدد الحالات: {report['sensitivity']['case_count']}"
        )
        lines.append(
            f"- ثبات التوصية: {report['sensitivity']['recommendation_is_stable']}"
        )
        lines.append(
            f"- القطر الثابت الموصى به: "
            f"{_number(report['sensitivity']['stable_recommended_diameter_m'])} م"
        )

    lines.extend(["", "## الافتراضات والقيود"])
    lines.extend(f"- {note}" for note in report["decision_notes"])
    if report["missing_or_unverified_inputs"]:
        lines.extend(["", "## بيانات تحتاج إلى تحقق"])
        lines.extend(
            f"- {entry}" for entry in report["missing_or_unverified_inputs"]
        )

    markdown = "\n".join(lines)
    if language != "ar":
        translations = {"fr":{"تقرير فني لاختيار قطر أنبوب التغذية":"Rapport technique de sélection du diamètre de la conduite d’alimentation","التوصية":"Recommandation","الحالة":"État","غير محدد":"Non spécifié","القطر المقترح":"Diamètre recommandé","صافي القيمة الحالية":"Valeur actuelle nette","دينار":"TND","حدود السرعة":"Limites de vitesse","الحد الأدنى":"Minimum","الحد الأقصى":"Maximum","لم تُحدد حدود سرعة في بيانات التوصية.":"Aucune limite de vitesse n’est définie dans les données de recommandation.","مقارنة البدائل":"Comparaison des options","القطر (م)":"Diamètre (m)","الحالة الهيدروليكية":"État hydraulique","الضغط":"Pression","السرعة (م/ث)":"Vitesse (m/s)","تقييم السرعة":"Évaluation de la vitesse","التدفق (ل/ث)":"Débit (L/s)","قدرة العمود (كW)":"Puissance à l’arbre (kW)","شراء الأنبوب (د.ت)":"Achat de la conduite (TND)","الطاقة (د.ت)":"Énergie (TND)","فترة الاسترداد":"Période de retour","القطر الأصغر (م)":"Petit diamètre (m)","القطر الأكبر (م)":"Grand diamètre (m)","فرق الشراء (د.ت)":"Surcoût d’achat (TND)","الوفر السنوي (د.ت)":"Économie annuelle (TND)","الاسترداد (سنة)":"Retour (années)","لا تتوفر بدائل ناجحة كافية لحساب فترة الاسترداد.":"Pas assez d’options valides pour calculer la période de retour.","تحليل الحساسية":"Analyse de sensibilité","لم يُطلب تحليل الحساسية.":"Analyse de sensibilité non demandée.","عدد الحالات":"Nombre de cas","ثبات التوصية":"Stabilité de la recommandation","القطر الثابت الموصى به":"Diamètre recommandé stable","الافتراضات والقيود":"Hypothèses et limites","بيانات تحتاج إلى تحقق":"Données à vérifier","غير متاح":"Non disponible","recommended":"recommandé","success":"réussi","failed":"échoué","calculated":"calculé"},"en":{"تقرير فني لاختيار قطر أنبوب التغذية":"Technical Report for Selecting the Supply Pipe Diameter","التوصية":"Recommendation","الحالة":"Status","غير محدد":"Unspecified","القطر المقترح":"Recommended diameter","صافي القيمة الحالية":"Net present value","دينار":"TND","حدود السرعة":"Velocity limits","الحد الأدنى":"Minimum","الحد الأقصى":"Maximum","لم تُحدد حدود سرعة في بيانات التوصية.":"No velocity limits were specified in the recommendation data.","مقارنة البدائل":"Alternative comparison","القطر (م)":"Diameter (m)","الحالة الهيدروليكية":"Hydraulic status","الضغط":"Pressure","السرعة (م/ث)":"Velocity (m/s)","تقييم السرعة":"Velocity assessment","التدفق (ل/ث)":"Flow (L/s)","قدرة العمود (كW)":"Shaft power (kW)","شراء الأنبوب (د.ت)":"Pipe purchase (TND)","الطاقة (د.ت)":"Energy (TND)","فترة الاسترداد":"Payback period","القطر الأصغر (م)":"Smaller diameter (m)","القطر الأكبر (م)":"Larger diameter (m)","فرق الشراء (د.ت)":"Additional purchase cost (TND)","الوفر السنوي (د.ت)":"Annual savings (TND)","الاسترداد (سنة)":"Payback (years)","لا تتوفر بدائل ناجحة كافية لحساب فترة الاسترداد.":"Not enough successful alternatives to calculate payback.","تحليل الحساسية":"Sensitivity analysis","لم يُطلب تحليل الحساسية.":"Sensitivity analysis not requested.","عدد الحالات":"Number of cases","ثبات التوصية":"Recommendation stability","القطر الثابت الموصى به":"Stable recommended diameter","الافتراضات والقيود":"Assumptions and limitations","بيانات تحتاج إلى تحقق":"Inputs requiring verification","غير متاح":"Not available","recommended":"recommended","success":"success","failed":"failed","calculated":"calculated"}}[language]
        for source in sorted(translations, key=len, reverse=True):
            markdown = markdown.replace(source, translations[source])
    report["title"] = {"ar": "تقرير فني لاختيار قطر أنبوب التغذية", "fr": "Rapport technique de sélection du diamètre de conduite", "en": "Pipe Diameter Technical Decision Report"}[language]
    report["markdown"] = markdown
    html_direction = "rtl" if language == "ar" else "ltr"
    html_title = escape(report["title"])
    report["html"] = (
        "<!doctype html>\\n"
        f"<html lang=\"{language}\" dir=\"{html_direction}\">\\n"
        "<head>\\n"
        "<meta charset=\"utf-8\">\\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\\n"
        f"<title>{html_title}</title>\\n"
        "<style>body{font-family:Arial,Tahoma,sans-serif;line-height:1.7;margin:2rem auto;padding:0 1.25rem;max-width:1100px;color:#17212b;background:#fff}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit}@media print{body{margin:0;max-width:none;padding:0 8mm}}</style>\\n"
        "</head>\\n<body>\\n<pre>" + escape(markdown) + "</pre>\\n</body>\\n</html>\\n"
    )
    report["json"] = json.dumps(
        {key: value for key, value in report.items() if key not in {"markdown", "json"}},
        ensure_ascii=False,
        indent=2,
        allow_nan=False,
    )
    return report
