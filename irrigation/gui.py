"""Optional Streamlit dashboard for integrated drip-irrigation planning.

Install with: python -m pip install -e ".[gui]"
Run with: streamlit run irrigation/gui.py
"""

import json
from pathlib import Path

from .__main__ import _run_complete_plan
from .calculations.complete_plan_report import build_complete_plan_report


_EXAMPLE_PATH = Path(__file__).resolve().parent.parent / "examples" / "complete_irrigation_plan.json"

_LABELS = {
    "ar": {
        "title": "AgriTech Open | تخطيط الري",
        "intro": "واجهة أولية لتصميم القطاعات الهيدروليكية وجدولة الري وإعداد التقرير الفني.",
        "language": "لغة التقرير",
        "input": "مدخلات خطة الري بصيغة JSON",
        "run": "تنفيذ التحليل",
        "result": "نتائج التحليل",
        "report": "التقرير الفني",
        "html": "تحميل تقرير HTML",
        "json": "تحميل النتائج JSON",
        "markdown": "تحميل التقرير Markdown",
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
        "intro": "Interface initiale pour concevoir les secteurs hydrauliques, planifier l’irrigation et produire un rapport.",
        "language": "Langue du rapport",
        "input": "Données du plan d’irrigation au format JSON",
        "run": "Exécuter l’analyse",
        "result": "Résultats de l’analyse",
        "report": "Rapport technique",
        "html": "Télécharger le rapport HTML",
        "json": "Télécharger les résultats JSON",
        "markdown": "Télécharger le rapport Markdown",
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
        "intro": "Initial interface for hydraulic sector design, irrigation scheduling, and technical reporting.",
        "language": "Report language",
        "input": "Irrigation plan input (JSON)",
        "run": "Run analysis",
        "result": "Analysis results",
        "report": "Technical report",
        "html": "Download HTML report",
        "json": "Download JSON results",
        "markdown": "Download Markdown report",
        "success": "Analysis completed.",
        "error": "Analysis failed",
        "example": "Reload example",
        "status": "Hydraulic status",
        "sectors": "Number of sectors",
        "warnings": "Warnings and review items",
        "missing_gui": "Install the optional interface with: pip install -e '.[gui]'",
    },
}


def load_example_payload():
    """Load the repository's maintained complete-plan example."""
    return json.loads(_EXAMPLE_PATH.read_text(encoding="utf-8"))


def run_complete_plan(payload, language="ar"):
    """Run the existing calculation workflow and summarize its unchanged results."""
    if not isinstance(payload, dict):
        raise ValueError("Complete-plan input must be a JSON object.")
    result = _run_complete_plan(payload)
    report = build_complete_plan_report(result, language=language)
    return {"result": result, "report": report}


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

    if "complete_plan_json" not in st.session_state:
        st.session_state.complete_plan_json = json.dumps(
            load_example_payload(), ensure_ascii=False, indent=2
        )

    if st.button(labels["example"]):
        st.session_state.complete_plan_json = json.dumps(
            load_example_payload(), ensure_ascii=False, indent=2
        )

    source = st.text_area(
        labels["input"],
        key="complete_plan_json",
        height=520,
    )

    if st.button(labels["run"], type="primary"):
        try:
            payload = json.loads(source)
            output = run_complete_plan(payload, language=language)
        except (json.JSONDecodeError, OSError, TypeError, ValueError) as exc:
            st.error(f"{labels['error']}: {exc}")
            return

        result = output["result"]
        report = output["report"]
        st.success(labels["success"])
        left, right = st.columns(2)
        left.metric(labels["status"], str(report["overall_hydraulic_status"] or "n/a"))
        right.metric(labels["sectors"], report["sector_count"])

        warnings = report.get("warnings") or []
        if warnings:
            st.subheader(labels["warnings"])
            for warning in warnings:
                st.warning(warning)

        st.subheader(labels["result"])
        st.json(result, expanded=False)
        st.subheader(labels["report"])
        st.markdown(report["markdown"])

        st.download_button(
            labels["html"],
            data=report["html"],
            file_name=f"agritech-complete-plan-{language}.html",
            mime="text/html",
        )
        st.download_button(
            labels["markdown"],
            data=report["markdown"],
            file_name=f"agritech-complete-plan-{language}.md",
            mime="text/markdown",
        )
        st.download_button(
            labels["json"],
            data=json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False),
            file_name="agritech-complete-plan-result.json",
            mime="application/json",
        )


if __name__ == "__main__":
    main()
