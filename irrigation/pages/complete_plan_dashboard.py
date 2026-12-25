"""Interactive results dashboard for the integrated irrigation plan.

Run with: streamlit run irrigation/gui.py
This file is discovered as a Streamlit multipage entry.
"""

import json


from irrigation.gui import load_example_payload, run_workflow


_LABELS = {
    "ar": {
        "title": "لوحة نتائج الخطة المتكاملة",
        "intro": "تعرض النتائج المحسوبة من محرك Complete Plan دون إعادة حسابها داخل الواجهة.",
        "language": "لغة العرض",
        "run": "تحليل الخطة وعرض النتائج",
        "input": "مدخلات الخطة بصيغة JSON",
        "success": "اكتمل التحليل، والتصميم مستوفٍ للفحوصات الهيدروليكية.",
        "hydraulic_failed_message": "اكتمل الحساب، لكن التصميم أخفق في فحص هيدروليكي واحد أو أكثر.",
        "hydraulic_partial_message": "اكتمل الحساب، لكن تقييم التصميم غير مكتمل. راجع القطاعات غير المقيمة.",
        "hydraulic_unknown_message": "اكتمل الحساب، لكن الحالة الهيدروليكية غير محددة.",
        "hydraulic_passed": "ناجح", "hydraulic_failed": "فاشل",
        "hydraulic_partially_assessed": "تقييم جزئي", "hydraulic_not_assessed": "غير مقيم",
        "error": "تعذر تنفيذ التحليل",
        "hydraulic": "الحالة الهيدروليكية",
        "sector_count": "عدد القطاعات",
        "runtime_fit": "مطابقة زمن التشغيل",
        "irrigation_events": "أحداث الري",
        "sectors": "أداء القطاعات",
        "uniformity": "انتظام تصريف النقاطات",
        "uniformity_note": "القيم المحسوبة تقديرات هيدروليكية. يلزم اختبار تصريف ميداني عند بداية الخط ووسطه ونهايته للتحقق من الأداء الفعلي.",
        "uniformity_sector": "القطاع",
        "uniformity_status": "مصدر التقييم",
        "uniformity_modeled": "تقدير هيدروليكي",
        "uniformity_not_estimated": "غير مقدّر",
        "uniformity_du": "DU للربع الأدنى (%)",
        "uniformity_ratio": "نسبة الأدنى إلى الأعلى (%)",
        "uniformity_min_flow": "أدنى تصريف (لتر/ساعة)",
        "uniformity_max_flow": "أعلى تصريف (لتر/ساعة)",
        "uniformity_min_pressure": "أدنى ضغط (bar)",
        "uniformity_max_pressure": "أعلى ضغط (bar)",
        "uniformity_field": "التحقق الحقلي",
        "uniformity_field_required": "قياس ميداني مطلوب",
        "uniformity_field_completed": "قياسات ميدانية مدخلة",
        "uniformity_field_incomplete": "قياسات ميدانية غير مكتملة",
        "uniformity_field_du": "DU الحقلي (%)",
        "uniformity_field_cv": "معامل الاختلاف الحقلي (%)",
        "uniformity_sample_count": "عدد القياسات",
        "soil": "الاحتياجات المائية حسب القطاع",
        "calendar": "تقويم الري",
        "salinity": "الملوحة والغسيل",
        "water": "جودة مياه الري",
        "pump": "الشبكة والمضخة",
        "sector_pump_compatibility": "توافق المضخة مع القطاعات",
        "sector_name": "القطاع", "sector_status": "حالة التوافق",
        "sector_design_flow": "التدفق التصميمي (لتر/ساعة)",
        "sector_actual_flow": "التدفق المحسوب عند الضغط المتاح (لتر/ساعة)",
        "sector_operating_flow": "التدفق عند التشغيل (لتر/ساعة)",
        "sector_flow_difference": "فرق التدفق (%)",
        "sector_available_pressure": "ضغط المدخل المتاح (bar)", "sector_design_inlet_pressure": "ضغط المدخل التصميمي (bar)",
        "sector_required_pressure": "الحد الأدنى لضغط النقاطة (bar)", "sector_min_emitter_pressure": "أدنى ضغط فعلي للنقاطات (bar)",
        "sector_max_emitter_pressure": "أعلى ضغط فعلي للنقاطات (bar)",
        "sector_maximum_pressure": "الحد الأقصى لضغط النقاطة (bar)",
        "sector_pressure_margin": "هامش الضغط (bar)",
        "status_passed": "ناجح", "status_failed": "فاشل", "status_not_assessed": "غير مقيم",
        "measured_pump": "أداء المضخة من القياسات الحقلية",
        "filter_trend": "متابعة ضغط المرشح",
        "filter_cleaning": "فعالية تنظيف المرشح",
        "filter_backwash": "احتياجات مياه الغسيل العكسي",
        "fertigation_design": "تصميم التسميد",
        "fertigation_injector": "معايرة حاقن السماد",
        "actual_fertigation": "تركيز التسميد الفعلي",
        "metered_event": "التحقق من عداد الري",
        "metered_depth": "عمق الري الفعلي",
        "field_application": "موازنة ماء التربة بعد الري",
        "meter_accuracy": "معايرة دقة عداد المياه",
        "validation_summary": "ملخص التحقق الحقلي",
        "assessment_name": "التقييم",
        "data_status": "توفر البيانات",
        "evidence_basis": "أساس التقييم",
        "available": "متوفر",
        "not_supplied": "لم تُدخل بيانات",
        "field_measurement": "قياسات ميدانية",
        "derived_measurement": "نتيجة مشتقة من قياسات",
        "calculated_inputs": "حساب من المدخلات",
        "hydraulic_model": "تقدير هيدروليكي",
        "diagnostic": "تشخيص وصفي",
        "not_estimated": "غير مقدّر",
        "sector_uniformity": "انتظام تصريف النقاطات",
        "soil_water_plan": "خطة مياه التربة",
        "water_quality_assessment": "تقييم جودة المياه",
        "salt_load_assessment": "كتلة الأملاح المقاسة",
        "salt_balance_assessment": "موازنة الأملاح المقاسة",
        "leaching_requirement_assessment": "تقدير احتياج الغسل الملحي النظري",
        "crop_specific_leaching": "الغسل الملحي المحسوب حسب المحصول",
        "salinity_assessment": "تقييم الملوحة والغسيل",
        "network_pump_assessment": "تقييم الشبكة والمضخة",
        "npsh_adequacy": "كفاية ضغط السحب NPSH",
        "soil_salinity_reconciliation": "مطابقة موازنة التربة والملوحة",
        "wetted_root_zone": "تشخيص منطقة الجذور المبتلة",
        "depth_diagnostic": "التشخيص حسب عمق التربة",
        "sensor_plans": "خطط الري بقراءات حساسات منطقة الجذور", "sensor_note": "يُعلّق قرار ري القطاع عند تعارض الطبقات أو المواقع حول عتبة RAW، أو عند الحاجة إلى مراجعة المعايرة. تعرض اللوحة حالة المراجعة النهائية التي يعتمدها محرك الخطة.", "sensor_sector": "القطاع", "sensor_average": "متوسط الرطوبة الحجمية", "sensor_layers": "عدد الطبقات", "sensor_decision": "القرار", "sensor_status": "حالة خطة الري", "sensor_volume": "حجم الري المعتمد (لتر)", "sensor_runtime": "زمن التشغيل (ساعة)", "sensor_spatial_review": "تتطلب القراءات المكانية مراجعة",
        "sensor_raw_review": "اختلاف عتبة الري RAW", "sensor_calibration": "حالة معايرة الحساسات",
        "warnings": "التحذيرات والمراجعات",
        "calendar_summary": "ملخص تقويم الري",
        "reconciliation": "مطابقة موازنة التربة والملوحة",
        "root_zone": "تقييم منطقة الجذور المبتلة",
        "depth": "التشخيص حسب عمق التربة",
        "details": "تفاصيل النتائج الخام",
        "not_available": "غير متاح",
        "not_requested": "لم يُطلب هذا التقييم",
        "yes": "نعم",
        "no": "لا",
    },
    "fr": {
        "title": "Tableau de bord du plan intégré",
        "intro": "Résultats du moteur Complete Plan, sans recalcul dans l’interface.",
        "language": "Langue",
        "run": "Analyser et afficher les résultats",
        "input": "Entrée JSON du plan",
        "success": "Analyse terminée. Les vérifications hydrauliques sont conformes.",
        "hydraulic_failed_message": "Calcul terminé, mais au moins une vérification hydraulique a échoué.",
        "hydraulic_partial_message": "Calcul terminé, mais l’évaluation hydraulique est incomplète. Vérifiez les secteurs non évalués.",
        "hydraulic_unknown_message": "Calcul terminé, mais l’état hydraulique n’est pas déterminé.",
        "hydraulic_passed": "Conforme", "hydraulic_failed": "Échec",
        "hydraulic_partially_assessed": "Évaluation partielle", "hydraulic_not_assessed": "Non évalué",
        "error": "Échec de l’analyse",
        "hydraulic": "État hydraulique",
        "sector_count": "Nombre de secteurs",
        "runtime_fit": "Compatibilité du temps",
        "irrigation_events": "Événements d’irrigation",
        "sectors": "Performance des secteurs",
        "uniformity": "Uniformité du débit des goutteurs",
        "uniformity_note": "Les valeurs calculées sont des estimations hydrauliques. Des mesures au début, au milieu et à la fin des rampes sont nécessaires pour vérifier les performances réelles.",
        "uniformity_sector": "Secteur",
        "uniformity_status": "Source de l’évaluation",
        "uniformity_modeled": "Estimation hydraulique",
        "uniformity_not_estimated": "Non estimé",
        "uniformity_du": "DU du quart inférieur (%)",
        "uniformity_ratio": "Rapport min./max. (%)",
        "uniformity_min_flow": "Débit minimal (L/h)",
        "uniformity_max_flow": "Débit maximal (L/h)",
        "uniformity_min_pressure": "Pression minimale (bar)",
        "uniformity_max_pressure": "Pression maximale (bar)",
        "uniformity_field": "Validation au champ",
        "uniformity_field_required": "Mesure au champ requise",
        "uniformity_field_completed": "Mesures de terrain saisies",
        "uniformity_field_incomplete": "Mesures de terrain incomplètes",
        "uniformity_field_du": "DU mesurée au champ (%)",
        "uniformity_field_cv": "CV mesuré au champ (%)",
        "uniformity_sample_count": "Nombre de mesures",
        "soil": "Besoins hydriques par secteur",
        "calendar": "Calendrier d’irrigation",
        "salinity": "Salinité et lessivage",
        "water": "Qualité de l’eau",
        "pump": "Réseau et pompe",
        "sector_pump_compatibility": "Compatibilité de la pompe par secteur",
        "sector_name": "Secteur", "sector_status": "État",
        "sector_design_flow": "Débit de conception (L/h)",
        "sector_actual_flow": "Débit calculé à la pression disponible (L/h)",
        "sector_operating_flow": "Débit au fonctionnement (L/h)",
        "sector_flow_difference": "Écart de débit (%)",
        "sector_available_pressure": "Pression disponible à l’entrée (bar)", "sector_design_inlet_pressure": "Pression d’entrée de conception (bar)",
        "sector_required_pressure": "Pression minimale des goutteurs (bar)", "sector_min_emitter_pressure": "Pression minimale réelle des goutteurs (bar)",
        "sector_max_emitter_pressure": "Pression maximale réelle des goutteurs (bar)",
        "sector_maximum_pressure": "Pression maximale autorisée aux goutteurs (bar)",
        "sector_pressure_margin": "Marge de pression (bar)",
        "status_passed": "Conforme", "status_failed": "Échec", "status_not_assessed": "Non évalué",
        "measured_pump": "Performance de la pompe mesurée sur site",
        "filter_trend": "Suivi de la pression du filtre",
        "filter_cleaning": "Efficacité du nettoyage du filtre",
        "filter_backwash": "Besoins en eau de contre-lavage",
        "fertigation_design": "Conception de la fertigation",
        "fertigation_injector": "Étalonnage de l’injecteur",
        "actual_fertigation": "Concentration réelle de fertigation",
        "metered_event": "Vérification du compteur d’irrigation",
        "metered_depth": "Profondeur d’irrigation appliquée",
        "field_application": "Bilan hydrique du sol après irrigation",
        "meter_accuracy": "Étalonnage du compteur d’eau",
        "validation_summary": "Résumé des vérifications de terrain",
        "assessment_name": "Évaluation",
        "data_status": "Disponibilité des données",
        "evidence_basis": "Base de l’évaluation",
        "available": "Disponible",
        "not_supplied": "Données non fournies",
        "field_measurement": "Mesures de terrain",
        "derived_measurement": "Résultat dérivé de mesures",
        "calculated_inputs": "Calcul à partir des données saisies",
        "hydraulic_model": "Estimation hydraulique",
        "diagnostic": "Diagnostic descriptif",
        "not_estimated": "Non estimé",
        "sector_uniformity": "Uniformité du débit des goutteurs",
        "soil_water_plan": "Plan hydrique du sol",
        "water_quality_assessment": "Évaluation de la qualité de l’eau",
        "salt_load_assessment": "Charge saline mesurée",
        "salt_balance_assessment": "Bilan salin mesuré",
        "leaching_requirement_assessment": "Estimation théorique du besoin de lessivage",
        "crop_specific_leaching": "Lessivage calculé par culture",
        "salinity_assessment": "Évaluation de la salinité et du lessivage",
        "network_pump_assessment": "Évaluation du réseau et de la pompe",
        "npsh_adequacy": "Adéquation du NPSH à l’aspiration",
        "soil_salinity_reconciliation": "Cohérence du bilan hydrique et salin",
        "wetted_root_zone": "Diagnostic de la zone racinaire humidifiée",
        "depth_diagnostic": "Diagnostic par profondeur du sol",
        "sensor_plans": "Plans d’irrigation à partir des capteurs racinaires", "sensor_note": "La décision sectorielle est suspendue en cas de désaccord entre couches ou positions sur le seuil RAW, ou si l’étalonnage doit être vérifié. Le tableau affiche l’état final transmis par le moteur.", "sensor_sector": "Secteur", "sensor_average": "VWC moyenne", "sensor_layers": "Nombre de couches", "sensor_decision": "Décision", "sensor_status": "État du plan", "sensor_volume": "Volume programmé (L)", "sensor_runtime": "Durée (h)", "sensor_spatial_review": "Révision spatiale requise",
        "sensor_raw_review": "Désaccord sur le seuil RAW", "sensor_calibration": "État de l’étalonnage des capteurs",
        "warnings": "Alertes et vérifications",
        "calendar_summary": "Résumé du calendrier",
        "reconciliation": "Cohérence sol et salinité",
        "root_zone": "Zone racinaire humidifiée",
        "depth": "Diagnostic par profondeur",
        "details": "Détails bruts des résultats",
        "not_available": "Non disponible",
        "not_requested": "Évaluation non demandée",
        "yes": "Oui",
        "no": "Non",
    },
    "en": {
        "title": "Complete Plan Results Dashboard",
        "intro": "Displays results from the Complete Plan engine without recalculating them in the UI.",
        "language": "Display language",
        "run": "Run plan and display results",
        "input": "Plan input JSON",
        "success": "Analysis completed. Hydraulic checks passed.",
        "hydraulic_failed_message": "Calculation completed, but one or more hydraulic checks failed.",
        "hydraulic_partial_message": "Calculation completed, but the hydraulic assessment is incomplete. Review unassessed sectors.",
        "hydraulic_unknown_message": "Calculation completed, but hydraulic status is undetermined.",
        "hydraulic_passed": "Passed", "hydraulic_failed": "Failed",
        "hydraulic_partially_assessed": "Partially assessed", "hydraulic_not_assessed": "Not assessed",
        "error": "Analysis failed",
        "hydraulic": "Hydraulic status",
        "sector_count": "Number of sectors",
        "runtime_fit": "Runtime fit",
        "irrigation_events": "Irrigation events",
        "sectors": "Sector performance",
        "uniformity": "Emitter discharge uniformity",
        "uniformity_note": "Calculated values are hydraulic estimates. Field flow measurements at lateral head, middle, and tail are required to verify actual performance.",
        "uniformity_sector": "Sector",
        "uniformity_status": "Assessment source",
        "uniformity_modeled": "Hydraulic estimate",
        "uniformity_not_estimated": "Not estimated",
        "uniformity_du": "Low-quarter DU (%)",
        "uniformity_ratio": "Minimum/maximum ratio (%)",
        "uniformity_min_flow": "Minimum flow (L/h)",
        "uniformity_max_flow": "Maximum flow (L/h)",
        "uniformity_min_pressure": "Minimum pressure (bar)",
        "uniformity_max_pressure": "Maximum pressure (bar)",
        "uniformity_field": "Field validation",
        "uniformity_field_required": "Field measurement required",
        "uniformity_field_completed": "Field measurements supplied",
        "uniformity_field_incomplete": "Incomplete field measurements",
        "uniformity_field_du": "Field DU (%)",
        "uniformity_field_cv": "Field CV (%)",
        "uniformity_sample_count": "Sample count",
        "soil": "Water demand by sector",
        "calendar": "Irrigation calendar",
        "salinity": "Salinity and leaching",
        "water": "Irrigation water quality",
        "pump": "Network and pump",
        "sector_pump_compatibility": "Pump compatibility by sector",
        "sector_name": "Sector", "sector_status": "Status",
        "sector_design_flow": "Design flow (L/h)",
        "sector_actual_flow": "Calculated flow at available pressure (L/h)",
        "sector_operating_flow": "Operating flow (L/h)",
        "sector_flow_difference": "Flow difference (%)",
        "sector_available_pressure": "Available inlet pressure (bar)", "sector_design_inlet_pressure": "Design inlet pressure (bar)",
        "sector_required_pressure": "Minimum emitter pressure (bar)", "sector_min_emitter_pressure": "Actual minimum emitter pressure (bar)",
        "sector_max_emitter_pressure": "Actual maximum emitter pressure (bar)",
        "sector_maximum_pressure": "Maximum allowed emitter pressure (bar)",
        "sector_pressure_margin": "Pressure margin (bar)",
        "status_passed": "Passed", "status_failed": "Failed", "status_not_assessed": "Not assessed",
        "measured_pump": "Pump performance from field measurements",
        "filter_trend": "Filter pressure monitoring",
        "filter_cleaning": "Filter cleaning effectiveness",
        "filter_backwash": "Filter backwash water demand",
        "fertigation_design": "Fertigation design",
        "fertigation_injector": "Fertilizer injector calibration",
        "actual_fertigation": "Actual fertigation concentration",
        "metered_event": "Irrigation meter verification",
        "metered_depth": "Applied irrigation depth",
        "field_application": "Soil-water balance after irrigation",
        "meter_accuracy": "Water-meter accuracy calibration",
        "validation_summary": "Field validation summary",
        "assessment_name": "Assessment",
        "data_status": "Data availability",
        "evidence_basis": "Evidence basis",
        "available": "Available",
        "not_supplied": "Data not supplied",
        "field_measurement": "Field measurements",
        "derived_measurement": "Derived from measurements",
        "calculated_inputs": "Calculated from supplied inputs",
        "hydraulic_model": "Hydraulic model estimate",
        "diagnostic": "Descriptive diagnostic",
        "not_estimated": "Not estimated",
        "sector_uniformity": "Emitter discharge uniformity",
        "soil_water_plan": "Soil-water plan",
        "water_quality_assessment": "Water-quality assessment",
        "salt_load_assessment": "Measured irrigation salt load",
        "salt_balance_assessment": "Measured irrigation and drainage salt balance",
        "leaching_requirement_assessment": "Theoretical drip leaching requirement",
        "crop_specific_leaching": "Calculated crop-specific leaching",
        "salinity_assessment": "Salinity and leaching assessment",
        "network_pump_assessment": "Network and pump assessment",
        "npsh_adequacy": "Suction NPSH adequacy",
        "soil_salinity_reconciliation": "Soil-water and salinity reconciliation",
        "wetted_root_zone": "Wetted root-zone diagnostic",
        "depth_diagnostic": "Soil-depth diagnostic",
        "sensor_plans": "Root-zone sensor irrigation plans", "sensor_note": "Sector irrigation is suspended when layers or positions disagree on the RAW trigger, or when calibration requires review. The dashboard displays the final review state returned by the planning engine.", "sensor_sector": "Sector", "sensor_average": "Average VWC", "sensor_layers": "Layer count", "sensor_decision": "Decision", "sensor_status": "Irrigation plan status", "sensor_volume": "Scheduled volume (L)", "sensor_runtime": "Runtime (h)", "sensor_spatial_review": "Spatial review required",
        "sensor_raw_review": "RAW threshold disagreement", "sensor_calibration": "Sensor calibration status",
        "warnings": "Warnings and review items",
        "calendar_summary": "Irrigation calendar summary",
        "reconciliation": "Soil-water and salinity reconciliation",
        "root_zone": "Drip wetted root-zone assessment",
        "depth": "Depth-resolved diagnostic",
        "details": "Raw result details",
        "not_available": "Not available",
        "not_requested": "Assessment not requested",
        "yes": "Yes",
        "no": "No",
    },
}


def build_complete_plan_dashboard_data(result, report, language="ar"):
    """Build display-only tables from the engine result and report summary."""
    labels = _LABELS.get(language, _LABELS["ar"])
    if not isinstance(result, dict) or not isinstance(report, dict):
        raise ValueError("Complete-plan result and report must be objects.")

    calendar_block = result.get("irrigation_calendar")
    calendar_block = calendar_block if isinstance(calendar_block, dict) else {}
    calendar_rows = calendar_block.get("calendar", [])
    if not isinstance(calendar_rows, list):
        calendar_rows = []

    validation_definitions = [
        ("measured_pump_performance", "measured_pump", "field_measurement"),
        ("filter_pressure_trend", "filter_trend", "field_measurement"),
        ("filter_cleaning_assessment", "filter_cleaning", "field_measurement"),
        ("filter_backwash_demand", "filter_backwash", "calculated_inputs"),
        ("fertigation_design", "fertigation_design", "calculated_inputs"),
        ("fertigation_injector_assessment", "fertigation_injector", "field_measurement"),
        ("actual_fertigation_assessment", "actual_fertigation", "derived_measurement"),
        ("metered_irrigation_event", "metered_event", "field_measurement"),
        ("metered_irrigation_depth", "metered_depth", "derived_measurement"),
        ("field_irrigation_application", "field_application", "field_measurement"),
        ("water_meter_accuracy_assessment", "meter_accuracy", "field_measurement"),
        ("soil_water_summary", "soil_water_plan", "calculated_inputs"),
        ("water_quality_assessment", "water_quality_assessment", "calculated_inputs"),
        ("salt_load_assessment", "salt_load_assessment", "field_measurement"),
        ("salt_balance_assessment", "salt_balance_assessment", "field_measurement"),
        ("leaching_requirement_assessment", "leaching_requirement_assessment", "calculated_inputs"),
        ("crop_specific_leaching_by_sector", "crop_specific_leaching", "calculated_inputs"),
        ("salinity_assessment", "salinity_assessment", "calculated_inputs"),
        ("network_pump_assessment", "network_pump_assessment", "calculated_inputs"),
        ("npsh_analysis", "npsh_adequacy", "hydraulic_model"),
        ("soil_water_salinity_reconciliation", "soil_salinity_reconciliation", "diagnostic"),
        ("drip_wetted_root_zone_assessment", "wetted_root_zone", "diagnostic"),
        ("depth_resolved_wetted_root_zone_assessment", "depth_diagnostic", "diagnostic"),
        ("soil_moisture_sensor_plans_by_sector", "sensor_plans", "calculated_inputs"),
    ]
    validation_summary = [
        {
            "assessment": labels[name],
            "data_status": labels["available"] if isinstance(report.get(key), dict) and bool(report.get(key)) else labels["not_supplied"],
            "evidence_basis": labels[basis],
        }
        for key, name, basis in validation_definitions
    ]
    for sector in report.get("sectors") or []:
        if not isinstance(sector, dict):
            continue
        uniformity = sector.get("emitter_flow_uniformity")
        uniformity = uniformity if isinstance(uniformity, dict) else {}
        field_measurement = uniformity.get("field_measurement")
        has_field_measurement = (
            isinstance(field_measurement, dict)
            and isinstance(field_measurement.get("uniformity"), dict)
            and bool(field_measurement.get("uniformity"))
        )
        if uniformity.get("field_validation") == "completed" and has_field_measurement:
            basis = "field_measurement"
            status = labels["available"]
        elif uniformity.get("field_validation") == "incomplete":
            basis = "not_estimated"
            status = labels["uniformity_field_incomplete"]
        elif uniformity.get("status") == "modeled":
            basis = "hydraulic_model"
            status = labels["available"]
        else:
            basis = "not_estimated"
            status = labels["not_estimated"]
        validation_summary.append({
            "assessment": f'{labels["sector_uniformity"]}: {sector.get("name", "")}',
            "data_status": status,
            "evidence_basis": labels[basis],
        })

    sensor_plans = report.get("soil_moisture_sensor_plans_by_sector")
    sensor_plans = sensor_plans if isinstance(sensor_plans, dict) else {}
    sensor_rows = []
    for sector_name, sensor_plan in sensor_plans.items():
        if not isinstance(sensor_plan, dict):
            continue
        aggregation = sensor_plan.get("sensor_aggregation")
        aggregation = aggregation if isinstance(aggregation, dict) else {}
        spatial = aggregation.get("spatial_sensor_assessment")
        spatial = spatial if isinstance(spatial, dict) else {}
        decision = sensor_plan.get("decision")
        decision = decision if isinstance(decision, dict) else {}
        irrigation = sensor_plan.get("irrigation_plan")
        irrigation = irrigation if isinstance(irrigation, dict) else {}
        sensor_rows.append({
            labels["sensor_sector"]: sector_name,
            labels["sensor_average"]: aggregation.get("measured_root_zone_average_vwc"),
            labels["sensor_layers"]: len(aggregation.get("sensor_layers") or []),
            labels["sensor_decision"]: decision.get("status"),
            labels["sensor_status"]: irrigation.get("status"),
            labels["sensor_volume"]: irrigation.get("gross_application_volume_l"),
            labels["sensor_runtime"]: irrigation.get("estimated_runtime_hours"),
            labels["sensor_spatial_review"]: aggregation.get(
                "spatial_review_required",
                spatial.get("spatial_review_required"),
            ),
            labels["sensor_raw_review"]: aggregation.get("raw_trigger_review_required", False),
            labels["sensor_calibration"]: (
                sensor_plan.get("sensor_calibration_assessment", {}).get("status")
                if isinstance(sensor_plan.get("sensor_calibration_assessment"), dict)
                else "not_supplied"
            ),
        })

    return {
        "field_validation_summary": validation_summary,
        "root_zone_sensor_plans": sensor_plans or None,
        "root_zone_sensor_rows": sensor_rows,
        "sectors": list(report.get("sectors") or []),
        "emitter_uniformity": [
            {"name": sector.get("name"), **dict(sector.get("emitter_flow_uniformity") or {})}
            for sector in (report.get("sectors") or [])
            if isinstance(sector, dict)
        ],
        "soil_sectors": list(report.get("soil_water_sectors") or []),
        "salinity_sectors": list(report.get("salinity_sector_schedule") or []),
        "calendar": [
            {
                "day": row.get("day"),
                "sectors": ", ".join(
                    str(item.get("name", "")) for item in row.get("sectors", [])
                    if isinstance(item, dict)
                ),
                "runtime_hours": row.get("total_runtime_hours"),
                "fits_available_runtime": row.get("fits_available_runtime"),
            }
            for row in calendar_rows if isinstance(row, dict)
        ],
        "calendar_summary": dict(report.get("irrigation_calendar_summary") or {}),
        "soil_summary": dict(report.get("soil_water_summary") or {}),
        "salinity": report.get("salinity_assessment"),
        "water_quality": report.get("water_quality_assessment"),
        "salt_load_assessment": report.get("salt_load_assessment"),
        "salt_balance_assessment": report.get("salt_balance_assessment"),
        "leaching_requirement_assessment": report.get("leaching_requirement_assessment"),
        "crop_specific_leaching_by_sector": report.get("crop_specific_leaching_by_sector"),
        "network_pump": report.get("network_pump_assessment"),
        "sector_pump_compatibility_rows": build_sector_pump_compatibility_display_rows(
            report.get("network_pump_assessment"), labels
        ),
        "pump_operating_point": report.get("pump_operating_point"),
        "pump_operating_assessment": (
            dict(
                (report.get("network_pump_analysis") or {}).get(
                    "operating_point_assessment"
                ) or {}
            )
            if isinstance(report.get("network_pump_analysis"), dict)
            else None
        ),
        "pump_power": report.get("pump_power"),
        "network_pump_hydraulics": (
            dict(
                (report.get("network_pump_analysis") or {}).get(
                    "operating_point_hydraulics"
                ) or {}
            )
            if isinstance(report.get("network_pump_analysis"), dict)
            else None
        ),
        "npsh_analysis": report.get("npsh_analysis"),
        "measured_pump_performance": report.get("measured_pump_performance"),
        "filter_pressure_trend": report.get("filter_pressure_trend"),
        "filter_cleaning_assessment": report.get("filter_cleaning_assessment"),
        "filter_backwash_demand": report.get("filter_backwash_demand"),
        "fertigation_design": report.get("fertigation_design"),
        "fertigation_injector_assessment": report.get("fertigation_injector_assessment"),
        "actual_fertigation_assessment": report.get("actual_fertigation_assessment"),
        "metered_irrigation_event": report.get("metered_irrigation_event"),
        "metered_irrigation_depth": report.get("metered_irrigation_depth"),
        "field_irrigation_application": report.get("field_irrigation_application"),
        "water_meter_accuracy_assessment": report.get("water_meter_accuracy_assessment"),
        "reconciliation": report.get("soil_water_salinity_reconciliation"),
        "wetted_root_zone": report.get("drip_wetted_root_zone_assessment"),
        "depth_resolved": report.get("depth_resolved_wetted_root_zone_assessment"),
        "warnings": list(report.get("warnings") or []),
    }



def localize_hydraulic_status(status, labels):
    """Translate the overall hydraulic decision without treating execution as design approval."""
    label_key = {
        "passed": "hydraulic_passed",
        "failed": "hydraulic_failed",
        "partially_assessed": "hydraulic_partially_assessed",
    }.get(status, "hydraulic_not_assessed")
    return labels[label_key]


def hydraulic_status_notice(status, labels):
    """Return the correct UI severity and message for a hydraulic decision."""
    if status == "passed":
        return "success", labels["success"]
    if status == "failed":
        return "error", labels["hydraulic_failed_message"]
    if status == "partially_assessed":
        return "warning", labels["hydraulic_partial_message"]
    return "info", labels["hydraulic_unknown_message"]


def build_sector_pump_compatibility_display_rows(assessment, labels):
    """Build localized sector-level pump duty rows without recalculating hydraulics."""
    if not isinstance(assessment, dict):
        return []
    checks = assessment.get("checks")
    checks = checks if isinstance(checks, dict) else {}
    duty_check = checks.get("sector_design_duties")
    duty_check = duty_check if isinstance(duty_check, dict) else {}
    rows = []
    for item in duty_check.get("sectors", []):
        if not isinstance(item, dict):
            continue
        status_key = "status_" + str(item.get("status", "not_assessed"))
        rows.append({
            labels["sector_name"]: item.get("sector_name"),
            labels["sector_status"]: labels.get(
                status_key, labels["status_not_assessed"]
            ),
            labels["sector_design_flow"]: item.get("design_flow_lph"),
            labels["sector_actual_flow"]: item.get("actual_sector_flow_lph"),
            labels["sector_operating_flow"]: item.get("operating_flow_lph"),
            labels["sector_flow_difference"]: item.get("flow_difference_percent"),
            labels["sector_available_pressure"]: item.get("available_pressure_bar"),
            labels["sector_design_inlet_pressure"]: item.get("design_inlet_pressure_bar"),
            labels["sector_required_pressure"]: item.get("minimum_required_pressure_bar"),
            labels["sector_min_emitter_pressure"]: item.get("minimum_emitter_pressure_bar"),
            labels["sector_max_emitter_pressure"]: item.get("maximum_emitter_pressure_bar"),
            labels["sector_maximum_pressure"]: item.get("maximum_allowed_pressure_bar"),
            labels["sector_pressure_margin"]: item.get("pressure_margin_bar"),
        })
    return rows


def build_emitter_uniformity_display_rows(sectors, labels):
    """Translate modeled uniformity values for a readable dashboard table."""
    rows = []
    for sector in sectors:
        if not isinstance(sector, dict):
            continue
        uniformity = sector.get("emitter_flow_uniformity")
        if not isinstance(uniformity, dict):
            continue
        status = uniformity.get("status")
        rows.append({
            labels["uniformity_sector"]: sector.get("name"),
            labels["uniformity_status"]: (
                labels["uniformity_modeled"]
                if status == "modeled"
                else labels["uniformity_not_estimated"]
            ),
            labels["uniformity_du"]: uniformity.get("low_quarter_distribution_uniformity_percent"),
            labels["uniformity_ratio"]: uniformity.get("minimum_to_maximum_flow_ratio_percent"),
            labels["uniformity_min_flow"]: uniformity.get("minimum_emitter_flow_lph"),
            labels["uniformity_max_flow"]: uniformity.get("maximum_emitter_flow_lph"),
            labels["uniformity_min_pressure"]: uniformity.get("minimum_emitter_pressure_bar"),
            labels["uniformity_max_pressure"]: uniformity.get("maximum_emitter_pressure_bar"),
            labels["uniformity_field"]: (
                labels["uniformity_field_completed"]
                if uniformity.get("field_validation") == "completed"
                else labels["uniformity_field_incomplete"]
                if uniformity.get("field_validation") == "incomplete"
                or bool(
                    uniformity.get("field_measurement", {}).get("uniformity")
                    if isinstance(uniformity.get("field_measurement"), dict)
                    else False
                )
                else labels["uniformity_field_required"]
            ),
            labels["uniformity_field_du"]: (
                uniformity.get("field_measurement", {}).get("uniformity", {}).get(
                    "low_quarter_discharge_uniformity_percent"
                ) if uniformity.get("field_validation") == "completed" else None
            ),
            labels["uniformity_field_cv"]: (
                uniformity.get("field_measurement", {}).get("uniformity", {}).get(
                    "flow_coefficient_of_variation_percent"
                ) if uniformity.get("field_validation") == "completed" else None
            ),
            labels["uniformity_sample_count"]: (
                uniformity.get("field_measurement", {}).get("sample", {}).get(
                    "emitter_count"
                ) if isinstance(uniformity.get("field_measurement"), dict) else None
            ),
        })
    return rows
def main():
    import pandas as pd
    import streamlit as st

    st.set_page_config(page_title="AgriTech Open | Complete Plan", page_icon="💧", layout="wide")
    language = st.sidebar.selectbox(
        "العربية / Français / English",
        options=("ar", "fr", "en"),
        format_func=lambda value: {"ar": "العربية", "fr": "Français", "en": "English"}[value],
    )
    labels = _LABELS[language]
    st.title(labels["title"])
    st.caption(labels["intro"])

    try:
        default_json = json.dumps(
            load_example_payload("complete-plan"),
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
        )
    except (OSError, ValueError, TypeError) as exc:
        st.error(f"{labels['error']}: {exc}")
        return

    source = st.text_area(labels["input"], value=default_json, height=420)
    if not st.button(labels["run"], type="primary"):
        return

    try:
        payload = json.loads(source)
        output = run_workflow(payload, workflow="complete-plan", language=language)
        result, report = output["result"], output["report"]
        data = build_complete_plan_dashboard_data(result, report, language=language)
    except (json.JSONDecodeError, KeyError, OSError, TypeError, ValueError) as exc:
        st.error(f"{labels['error']}: {exc}")
        return

    overall_hydraulic_status = report.get("overall_hydraulic_status")
    notice_level, notice_message = hydraulic_status_notice(
        overall_hydraulic_status, labels
    )
    getattr(st, notice_level)(notice_message)
    soil_summary = data["soil_summary"]
    calendar_summary = data["calendar_summary"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(
        labels["hydraulic"],
        localize_hydraulic_status(overall_hydraulic_status, labels),
    )
    c2.metric(labels["sector_count"], report.get("sector_count", 0))
    runtime_fit = soil_summary.get("fits_available_runtime")
    c3.metric(labels["runtime_fit"], labels["yes"] if runtime_fit is True else labels["no"] if runtime_fit is False else labels["not_available"])
    c4.metric(labels["irrigation_events"], calendar_summary.get("total_irrigation_events", labels["not_available"]))

    st.subheader(labels["validation_summary"])
    st.dataframe(pd.DataFrame(data["field_validation_summary"]), use_container_width=True, hide_index=True)

    st.subheader(labels["sectors"])
    st.dataframe(pd.DataFrame(data["sectors"]), use_container_width=True, hide_index=True)
    st.subheader(labels["uniformity"])
    st.caption(labels["uniformity_note"])
    uniformity_rows = build_emitter_uniformity_display_rows(data["sectors"], labels)
    if uniformity_rows:
        st.dataframe(pd.DataFrame(uniformity_rows), use_container_width=True, hide_index=True)
    st.subheader(labels["soil"])
    st.dataframe(pd.DataFrame(data["soil_sectors"]), use_container_width=True, hide_index=True)

    if data["root_zone_sensor_plans"] is not None:
        st.subheader(labels["sensor_plans"])
        st.caption(labels["sensor_note"])
        st.dataframe(pd.DataFrame(data["root_zone_sensor_rows"]), use_container_width=True, hide_index=True)
        with st.expander(labels["details"]):
            st.json(data["root_zone_sensor_plans"])

    st.subheader(labels["calendar"])
    if data["calendar"]:
        st.dataframe(pd.DataFrame(data["calendar"]), use_container_width=True, hide_index=True)
    st.json(calendar_summary)

    if data["salinity"] is not None or data["salinity_sectors"]:
        st.subheader(labels["salinity"])
        if data["salinity_sectors"]:
            st.dataframe(pd.DataFrame(data["salinity_sectors"]), use_container_width=True, hide_index=True)
        with st.expander(labels["details"]):
            st.json(data["salinity"])
    else:
        st.caption(labels["salinity"] + ": " + labels["not_requested"])

    st.subheader(labels["water"])
    if data["water_quality"] is None:
        st.caption(labels["not_requested"])
    else:
        st.json(data["water_quality"])

    for key, label in (("reconciliation", "reconciliation"), ("wetted_root_zone", "root_zone"), ("depth_resolved", "depth")):
        st.subheader(labels[label])
        assessment = data[key]
        if assessment is None:
            st.caption(labels["not_requested"])
        else:
            st.json(assessment)

    st.subheader(labels["measured_pump"])
    if data["measured_pump_performance"] is None:
        st.caption(labels["not_requested"])
    else:
        st.json(data["measured_pump_performance"])

    st.subheader(labels["filter_trend"])
    if data["filter_pressure_trend"] is None:
        st.caption(labels["not_requested"])
    else:
        st.json(data["filter_pressure_trend"])

    st.subheader(labels["filter_cleaning"])
    if data["filter_cleaning_assessment"] is None:
        st.caption(labels["not_requested"])
    else:
        st.json(data["filter_cleaning_assessment"])

    st.subheader(labels["filter_backwash"])
    if data["filter_backwash_demand"] is None:
        st.caption(labels["not_requested"])
    else:
        st.json(data["filter_backwash_demand"])

    for key, label in (("fertigation_design", "fertigation_design"), ("fertigation_injector_assessment", "fertigation_injector"), ("actual_fertigation_assessment", "actual_fertigation")):
        st.subheader(labels[label])
        if data[key] is None:
            st.caption(labels["not_requested"])
        else:
            st.json(data[key])

    for key, label in (("metered_irrigation_event", "metered_event"), ("metered_irrigation_depth", "metered_depth")):
        st.subheader(labels[label])
        if data[key] is None:
            st.caption(labels["not_requested"])
        else:
            st.json(data[key])

    st.subheader(labels["field_application"])
    if data["field_irrigation_application"] is None:
        st.caption(labels["not_requested"])
    else:
        st.json(data["field_irrigation_application"])

    st.subheader(labels["meter_accuracy"])
    if data["water_meter_accuracy_assessment"] is None:
        st.caption(labels["not_requested"])
    else:
        st.json(data["water_meter_accuracy_assessment"])

    st.subheader(labels["pump"])
    if data["network_pump"] is None:
        st.caption(labels["not_requested"])
    else:
        st.json(data["network_pump"])
        if data["sector_pump_compatibility_rows"]:
            st.subheader(labels["sector_pump_compatibility"])
            st.dataframe(
                pd.DataFrame(data["sector_pump_compatibility_rows"]),
                use_container_width=True,
                hide_index=True,
            )

    if data["warnings"]:
        st.subheader(labels["warnings"])
        for warning in data["warnings"]:
            st.warning(warning)

    with st.expander(labels["details"]):
        st.json(result, expanded=False)
    st.download_button(
        "JSON",
        data=json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False),
        file_name=f"agritech-complete-plan-{language}.json",
        mime="application/json",
    )
    st.download_button(
        "HTML",
        data=report["html"],
        file_name=f"agritech-complete-plan-{language}.html",
        mime="text/html",
    )


if __name__ == "__main__":
    main()
