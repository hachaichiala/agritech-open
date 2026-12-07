"""Optional Streamlit dashboard for AgriTech Open irrigation workflows.

Install with: python -m pip install -e ".[gui]"
Run with: streamlit run irrigation/gui.py
"""

import json
from pathlib import Path

from .__main__ import (
    _run_design,
    _run_complete_plan,
    _run_network,
    _run_network_pump,
    _run_crop_salinity_plan,
    _run_water_quality,
    _run_soil_water_plan,
    _run_pipe_decision,
)
from .calculations.complete_plan_report import build_complete_plan_report
from .calculations.pipe_diameter_report import build_pipe_diameter_report


_EXAMPLES = {
    "design": "drip_irrigation_design.json",
    "complete-plan": "complete_irrigation_plan.json",
    "network": "branched_network.json",
    "network-pump": "branched_network_pump.json",
    "crop-salinity-plan": "crop_salinity_plan.json",
    "water-quality": "irrigation_water_quality.json",
    "soil-water-plan": "soil_water_plan.json",
    "pipe-decision": "pipe_diameter_decision.json",
}
_RUNNERS = {
    "design": _run_design,
    "complete-plan": _run_complete_plan,
    "network": _run_network,
    "network-pump": _run_network_pump,
    "crop-salinity-plan": _run_crop_salinity_plan,
    "water-quality": _run_water_quality,
    "soil-water-plan": _run_soil_water_plan,
    "pipe-decision": _run_pipe_decision,
}
_EXAMPLE_DIRECTORY = Path(__file__).resolve().parent.parent / "examples"

_LABELS = {
    "ar": {
        "title": "AgriTech Open | تخطيط الري",
        "intro": "واجهة لتصميم القطاعات الهيدروليكية وتحليل الشبكات والمضخات وإعداد تقارير الري.",
        "language": "لغة التقرير",
        "workflow": "سير العمل",
        "workflows": {"design": "تصميم قطاع ري واحد", "complete-plan": "التصميم والجدولة المتكاملة", "network": "تحليل شبكة الأنابيب المتفرعة", "network-pump": "تحليل الشبكة ونقطة تشغيل المضخة", "crop-salinity-plan": "احتياجات الغسيل حسب المحصول", "water-quality": "تقييم جودة مياه الري", "soil-water-plan": "خطة مياه التربة والجدولة", "pipe-decision": "اختيار قطر الأنبوب والمقارنة الاقتصادية"},
        "input": "مدخلات التحليل بصيغة JSON",
        "run": "تنفيذ التحليل",
        "result": "نتائج التحليل",
        "report": "التقرير الفني",
        "html": "تحميل تقرير HTML",
        "json": "تحميل النتائج JSON",
        "markdown": "تحميل التقرير Markdown",
        "report_json": "تحميل التقرير JSON",
        "success": "اكتمل التحليل بنجاح.",
        "error": "تعذر تنفيذ التحليل",
        "example": "إعادة تحميل المثال",
        "status": "الحالة الهيدروليكية",
        "sectors": "عدد القطاعات",
        "warnings": "تنبيهات ومراجعات",
        "missing_gui": "ثبّت الواجهة الاختيارية بالأمر: pip install -e '.[gui]'",
    },
    "fr": {
        "title": "AgriTech Open | Planification de l’irrigation",
        "intro": "Interface de conception des secteurs, d’analyse des réseaux et pompes, et de génération des rapports.",
        "language": "Langue du rapport",
        "workflow": "Flux de travail",
        "workflows": {"design": "Conception d’un secteur", "complete-plan": "Conception et planification intégrées", "network": "Analyse du réseau ramifié", "network-pump": "Réseau et point de fonctionnement de la pompe", "crop-salinity-plan": "Besoins de lessivage par culture", "water-quality": "Qualité de l’eau d’irrigation", "soil-water-plan": "Plan hydrique du sol et calendrier", "pipe-decision": "Choix du diamètre et comparaison économique"},
        "input": "Données d’analyse au format JSON",
        "run": "Exécuter l’analyse",
        "result": "Résultats de l’analyse",
        "report": "Rapport technique",
        "html": "Télécharger le rapport HTML",
        "json": "Télécharger les résultats JSON",
        "markdown": "Télécharger le rapport Markdown",
        "report_json": "Télécharger le rapport JSON",
        "success": "Analyse terminée.",
        "error": "Échec de l’analyse",
        "example": "Recharger l’exemple",
        "status": "État hydraulique",
        "sectors": "Nombre de secteurs",
        "warnings": "Alertes et vérifications",
        "missing_gui": "Installez l’interface optionnelle avec : pip install -e '.[gui]'",
    },
    "en": {
        "title": "AgriTech Open | Irrigation planning",
        "intro": "Interface for hydraulic sector design, branched-network and pump analysis, and irrigation reporting.",
        "language": "Report language",
        "workflow": "Workflow",
        "workflows": {"design": "Single-sector irrigation design", "complete-plan": "Integrated design and scheduling", "network": "Branched pipe network analysis", "network-pump": "Network and pump operating point", "crop-salinity-plan": "Crop-specific leaching plan", "water-quality": "Irrigation water quality", "soil-water-plan": "Soil-water plan and schedule", "pipe-decision": "Pipe diameter and life-cycle cost comparison"},
        "input": "Analysis input (JSON)",
        "run": "Run analysis",
        "result": "Analysis results",
        "report": "Technical report",
        "html": "Download HTML report",
        "json": "Download JSON results",
        "markdown": "Download Markdown report",
        "report_json": "Download JSON report",
        "success": "Analysis completed.",
        "error": "Analysis failed",
        "example": "Reload example",
        "status": "Hydraulic status",
        "sectors": "Number of sectors",
        "warnings": "Warnings and review items",
        "missing_gui": "Install the optional interface with: pip install -e '.[gui]'",
    },
}


def load_example_payload(workflow="complete-plan"):
    """Load a maintained example for a supported dashboard workflow."""
    if workflow not in _EXAMPLES:
        raise ValueError(f"Unsupported dashboard workflow: {workflow}")
    path = _EXAMPLE_DIRECTORY / _EXAMPLES[workflow]
    return json.loads(path.read_text(encoding="utf-8"))


def run_workflow(payload, workflow="complete-plan", language="ar"):
    """Run an existing calculation workflow without duplicating its formulas."""
    if not isinstance(payload, dict):
        raise ValueError("Workflow input must be a JSON object.")
    if workflow not in _RUNNERS:
        raise ValueError(f"Unsupported dashboard workflow: {workflow}")
    result = _RUNNERS[workflow](payload)
    report = (
        build_complete_plan_report(result, language=language)
        if workflow == "complete-plan"
        else build_pipe_diameter_report(result, language=language)
        if workflow == "pipe-decision"
        else None
    )
    return {"result": result, "report": report, "workflow": workflow}


def run_complete_plan(payload, language="ar"):
    """Backward-compatible adapter for the integrated complete-plan workflow."""
    return run_workflow(payload, workflow="complete-plan", language=language)


def main():
    try:
        import streamlit as st
    except ImportError as exc:
        raise RuntimeError(_LABELS["ar"]["missing_gui"]) from exc

    st.set_page_config(page_title="AgriTech Open", page_icon="💧", layout="wide")
    language = st.sidebar.selectbox(
        "Language / اللغة / Langue",
        options=("ar", "fr", "en"),
        format_func=lambda value: {"ar": "العربية", "fr": "Français", "en": "English"}[value],
    )
    labels = _LABELS[language]
    st.title(labels["title"])
    st.write(labels["intro"])

    workflow = st.sidebar.selectbox(
        labels["workflow"],
        options=tuple(_RUNNERS),
        format_func=lambda value: labels["workflows"][value],
        key="selected_workflow",
    )
    if st.session_state.get("loaded_workflow") != workflow:
        st.session_state.workflow_input_json = json.dumps(
            load_example_payload(workflow), ensure_ascii=False, indent=2
        )
        st.session_state.loaded_workflow = workflow

    if st.button(labels["example"]):
        st.session_state.workflow_input_json = json.dumps(
            load_example_payload(workflow), ensure_ascii=False, indent=2
        )

    source = st.text_area(
        labels["input"],
        key="workflow_input_json",
        height=520,
    )

    if st.button(labels["run"], type="primary"):
        try:
            payload = json.loads(source)
            output = run_workflow(payload, workflow=workflow, language=language)
        except (json.JSONDecodeError, OSError, TypeError, ValueError) as exc:
            st.error(f"{labels['error']}: {exc}")
            return

        result = output["result"]
        report = output["report"]
        st.success(labels["success"])

        if report is not None:
            if workflow == "complete-plan":
                left, right = st.columns(2)
                left.metric(labels["status"], str(report["overall_hydraulic_status"] or "n/a"))
                right.metric(labels["sectors"], report["sector_count"])
                warnings = report.get("warnings") or []
                if warnings:
                    st.subheader(labels["warnings"])
                    for warning in warnings:
                        st.warning(warning)
            st.subheader(labels["report"])
            st.markdown(report["markdown"])
            st.download_button(
                labels["html"],
                data=report["html"],
                file_name=f"agritech-{workflow}-{language}.html",
                mime="text/html",
            )
            st.download_button(
                labels["report_json"],
                data=report["json"],
                file_name=f"agritech-{workflow}-{language}-report.json",
                mime="application/json",
            )
            st.download_button(
                labels["markdown"],
                data=report["markdown"],
                file_name=f"agritech-{workflow}-{language}.md",
                mime="text/markdown",
            )

        st.subheader(labels["result"])
        st.json(result, expanded=False)
        st.download_button(
            labels["json"],
            data=json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False),
            file_name=f"agritech-{workflow}-result.json",
            mime="application/json",
        )


if __name__ == "__main__":
    main()
