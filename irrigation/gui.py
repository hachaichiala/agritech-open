"""Optional Streamlit dashboard for AgriTech Open irrigation workflows.

Install with: python -m pip install -e ".[gui]"
Run with: streamlit run irrigation/gui.py
"""

import json
import math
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
        "wq_title": "تحليل جودة مياه الري",
        "cp_title": "إدخال الخطة المتكاملة", "cp_note": "عدّل القطاعات والتربة والأنابيب والجدولة. منحنى المضخة من المثال ويجب استبداله ببيانات المصنع.",
        "cp_sector": "القطاع", "cp_laterals": "عدد الخطوط الجانبية", "cp_emitters": "النقاطات لكل خط", "cp_emitter_flow": "تصريف النقاطة (لتر/ساعة)", "cp_lateral_length": "طول الخط الجانبي (م)", "cp_lateral_diameter": "قطر الخط الجانبي الداخلي (م)", "cp_manifold_length": "طول الموزع (م)", "cp_manifold_diameter": "قطر الموزع الداخلي (م)", "cp_inlet_pressure": "ضغط مدخل القطاع (bar)",
        "cp_fc": "السعة الحقلية (m³/m³)", "cp_wp": "نقطة الذبول (m³/m³)", "cp_root": "عمق الجذور (م)", "cp_depletion": "نسبة الاستنزاف", "cp_etc": "ETc (ملم/يوم)", "cp_area": "المساحة المروية (م²)", "cp_efficiency": "كفاءة التطبيق (%)", "cp_runtime": "ساعات التشغيل المتاحة يومياً", "cp_horizon": "أفق التخطيط (يوم)", "cp_elevation": "فرق الارتفاع (م)", "cp_upstream_length": "طول أنبوب التغذية (م)", "cp_upstream_diameter": "قطر أنبوب التغذية الداخلي (م)", "cp_hw": "معامل Hazen-Williams", "cp_local_loss": "معامل الفواقد الموضعية", "cp_motor_eff": "كفاءة المحرك (%)", "cp_ecw": "ملوحة ماء الري ECw (dS/m)", "cp_et0": "ET0 (ملم/يوم)", "cp_yield": "المردود المستهدف (%)", "cp_na": "الصوديوم (meq/L)", "cp_ca": "الكالسيوم (meq/L)", "cp_mg": "المغنيسيوم (meq/L)", "cp_apply": "تطبيق مدخلات الخطة المتكاملة", "cp_filter": "قياسات المرشح وصيانته", "cp_filter_trend_enable": "إدخال سجل فرق ضغط المرشح", "cp_filter_clean_enable": "تقييم التنظيف", "cp_filter_date": "التاريخ (YYYY-MM-DD)", "cp_filter_dp": "فرق الضغط (bar)", "cp_filter_flow": "التدفق (م³/ساعة)", "cp_filter_threshold": "عتبة التنظيف (bar)", "cp_filter_tolerance": "سماحية اختلاف التدفق (%)", "cp_filter_before": "فرق الضغط قبل التنظيف (bar)", "cp_filter_after": "فرق الضغط بعد التنظيف (bar)", "cp_filter_acceptable": "حد فرق الضغط المقبول بعد التنظيف (bar)", "cp_backwash_enable": "إدخال بيانات الغسيل العكسي", "cp_backwash_flow": "تدفق الغسيل لكل مرشح (لتر/ساعة)", "cp_backwash_duration": "مدة الغسيل لكل مرشح (دقيقة)", "cp_backwash_count": "عدد وحدات الترشيح", "cp_backwash_mode": "طريقة الغسيل", "cp_backwash_cycles": "دورات الغسيل يومياً", "cp_backwash_makeup": "تدفق تعويض المياه المتاح (لتر/ساعة)", "cp_fertigation": "التسميد مع مياه الري", "cp_fert_design_enable": "حساب جرعة التسميد", "cp_fert_target": "تركيز العنصر الغذائي المستهدف (ملغ/لتر)", "cp_fert_flow": "تدفق الري أثناء التسميد (م³/ساعة)", "cp_fert_fraction": "نسبة العنصر في السماد (كسر)", "cp_fert_stock": "تركيز المحلول المخزون (كغ/لتر)", "cp_fert_duration": "مدة الحقن (ساعة)", "cp_fert_calibration_enable": "معايرة الحاقن من قياس الخزان", "cp_fert_volume": "حجم المحلول المسحوب (لتر)", "cp_fert_measure_duration": "مدة القياس (دقيقة)", "cp_fert_nominal": "تدفق الحاقن الاسمي (لتر/ساعة)", "cp_fert_tolerance": "الانحراف المقبول (%)", "cp_fert_actual_enable": "حساب التركيز الفعلي من القياسات", "cp_fert_stock_nutrient": "تركيز العنصر في المحلول (ملغ/لتر)", "cp_fert_measured_flow": "تدفق الحاقن المقاس (لتر/ساعة)", "cp_fert_source": "تركيز العنصر في ماء المصدر (ملغ/لتر)", "cp_metered": "التحقق الحقلي من الري بالعداد", "cp_metered_enable": "إدخال قياسات حدث الري", "cp_metered_target": "حجم الري المستهدف (م³)", "cp_metered_start": "قراءة العداد قبل الري (م³)", "cp_metered_end": "قراءة العداد بعد الري (م³)", "cp_metered_duration": "مدة الري الفعلية (دقيقة)", "cp_metered_flow": "التدفق التصميمي للقطاع (م³/ساعة)", "cp_metered_tolerance": "الانحراف المقبول للحجم (%)", "cp_metered_depth_enable": "حساب عمق الري من الحجم المقاس", "cp_metered_area": "المساحة المروية (م²)", "cp_metered_net_depth": "عمق الري الصافي المستهدف (ملم)", "cp_metered_efficiency": "كفاءة التطبيق المقدرة (%)", "cp_field_application": "قياس تخزين ماء التربة بعد الري", "cp_field_application_enable": "إدخال قياسات رطوبة التربة قبل الري وبعده", "cp_field_area": "المساحة المروية (م²)", "cp_field_applied_volume": "حجم الماء المطبق (م³)", "cp_field_layer_depth": "سماكة طبقة التربة (م)", "cp_field_moisture_before": "الرطوبة الحجمية قبل الري (m³/m³)", "cp_field_moisture_after": "الرطوبة الحجمية بعد الري (m³/m³)", "cp_field_measurements": "القياسات الحقلية للنقاطات والمضخة", "cp_emitter_measure_enable": "إدخال عينات تصريف النقاطات", "cp_emitter_sector": "القطاع", "cp_emitter_volume": "حجم الماء المجمع (مل)", "cp_emitter_duration": "مدة الجمع (دقيقة)", "cp_emitter_position": "موضع النقاطة", "cp_emitter_lateral": "معرّف الخط الجانبي", "cp_pump_measure_enable": "إدخال قياسات أداء المضخة", "cp_pump_flow": "التدفق المقاس (م³/ساعة)", "cp_pump_head": "ارتفاع الضخ الكلي المقاس (م)", "cp_pump_power": "القدرة الكهربائية المقاسة (كيلوواط)", "cp_sensor_plan_enable": "استخدام قراءات حساسات رطوبة التربة لتعديل تقويم الري", "cp_sensor_note": "أدخل قراءة ممثلة لكل طبقة من عمق الجذور. لا تخلط قراءات قرب النقاطة وبين الأشجار في متوسط واحد. للقياسات المكانية أدخل أحجاماً ترابية مستقلة غير متداخلة، ويجب أن يساوي مجموعها حجم منطقة الجذور المبتلة. لا تستنتج الأحجام من تباعد الحساسات. أدخل تدفق القطاع الفعلي. اختلاف القراءات يوقف قرار الري حتى المراجعة.", "cp_sensor_vwc": "الرطوبة الحجمية المقاسة (m³/m³)", "cp_sensor_layer": "سماكة الطبقة التي تمثلها القراءة (م)", "cp_sensor_flow": "تدفق القطاع الفعلي (لتر/ساعة)", "cp_sensor_spatial_enable": "إضافة قراءات مكانية قرب النقاطة وبين الأشجار", "cp_sensor_spatial_position": "موضع القياس", "cp_sensor_spatial_volume": "حجم التربة الذي تمثله القراءة (م³)", "cp_sensor_effective_volume": "حجم منطقة الجذور المبتلة الفعال (م³)", "cp_meter_accuracy": "معايرة عداد المياه", "cp_meter_accuracy_enable": "إدخال اختبار دقة العداد", "cp_meter_accuracy_start": "قراءة البداية (م³)", "cp_meter_accuracy_end": "قراءة النهاية (م³)", "cp_meter_accuracy_reference": "الحجم المرجعي الموثوق (م³)", "cp_meter_accuracy_tolerance": "الخطأ المقبول (%)", "cp_hydraulic": "بيانات القطاعات والهيدروليك", "cp_soil": "بيانات التربة والجدولة", "cp_quality": "المياه والملوحة", "cp_pump_note": "منحنى المضخة وكفاءتها من المثال. استبدلهما ببيانات المصنع قبل اعتماد النتائج.",

        "wq_ec": "التوصيل الكهربائي ECw (dS/m)",
        "wq_na": "الصوديوم (meq/L)",
        "wq_ca": "الكالسيوم (meq/L)",
        "wq_mg": "المغنيسيوم (meq/L)",
        "wq_apply": "تطبيق تحليل المياه",
        "wq_note": "أدخل نتائج التحليل المخبري بوحداتها الصحيحة. لا تستبدل القيم غير المعروفة بصفر.",
        "net_title": "مدخلات الشبكة المتفرعة",
        "net_note": "عدّل بيانات العقد والأنابيب وفق المخطط الميداني.",
        "net_root_pressure": "ضغط المصدر (bar)",
        "net_hw": "معامل Hazen-Williams",
        "net_min_pressure": "أدنى ضغط عند العقد (bar)",
        "net_max_velocity": "أقصى سرعة مسموحة (م/ث)",
        "net_junction_elev": "ارتفاع نقطة التفرع (م)",
        "net_north_elev": "ارتفاع القطاع الشمالي (م)",
        "net_south_elev": "ارتفاع القطاع الجنوبي (م)",
        "net_north_demand": "طلب القطاع الشمالي (لتر/ساعة)",
        "net_south_demand": "طلب القطاع الجنوبي (لتر/ساعة)",
        "net_main_length": "طول الأنبوب الرئيسي (م)",
        "net_main_diameter": "قطر الأنبوب الرئيسي الداخلي (م)",
        "net_north_length": "طول الفرع الشمالي (م)",
        "net_north_diameter": "قطر الفرع الشمالي الداخلي (م)",
        "net_south_length": "طول الفرع الجنوبي (م)",
        "net_south_diameter": "قطر الفرع الجنوبي الداخلي (م)",
        "net_apply": "تطبيق مدخلات الشبكة",
        "np_title": "مدخلات الشبكة والمضخة",
        "np_note": "تبقى منحنيات المضخة مأخوذة من المثال. أدخل منحنى المصنع قبل اعتماد نقطة التشغيل.",
        "node_a_demand": "طلب القطاع A (لتر/ساعة)",
        "node_b_demand": "طلب القطاع B (لتر/ساعة)",
        "node_a_elevation": "ارتفاع العقدة A (م)",
        "node_b_elevation": "ارتفاع العقدة B (م)",
        "main_length": "طول الأنبوب الرئيسي (م)",
        "main_diameter": "قطر الأنبوب الرئيسي الداخلي (م)",
        "branch_a_length": "طول فرع A (م)",
        "branch_a_diameter": "قطر فرع A الداخلي (م)",
        "branch_b_length": "طول فرع B (م)",
        "branch_b_diameter": "قطر فرع B الداخلي (م)",
        "static_head": "فرق الارتفاع الساكن (م)",
        "upstream_length": "طول أنبوب التغذية (م)",
        "upstream_diameter": "قطر أنبوب التغذية الداخلي (م)",
        "flow_low": "أدنى تدفق منحنى النظام (م³/ث)",
        "flow_mid": "التدفق الأوسط (م³/ث)",
        "flow_high": "أعلى تدفق (م³/ث)",
        "pressure_a": "الضغط الأدنى المطلوب للقطاع A (bar)",
        "pressure_b": "الضغط الأدنى المطلوب للقطاع B (bar)",
        "apply_network_form": "تطبيق مدخلات الشبكة والمضخة",
        "design_form_title": "مدخلات تصميم القطاع",
        "laterals": "عدد الخطوط الجانبية",
        "emitters_per_lateral": "عدد النقاطات في كل خط",
        "emitter_flow": "تصريف النقاطة (لتر/ساعة)",
        "lateral_length": "طول الخط الجانبي (م)",
        "lateral_diameter": "القطر الداخلي للخط الجانبي (م)",
        "manifold_length": "طول الموزع (م)",
        "manifold_diameter": "القطر الداخلي للموزع (م)",
        "inlet_pressure": "ضغط مدخل القطاع (bar)",
        "static_elevation": "فرق الارتفاع (م)",
        "upstream_length": "طول أنبوب التغذية (م)",
        "upstream_diameter": "قطر أنبوب التغذية الداخلي (م)",
        "apply_form": "تطبيق المدخلات على JSON",
        "pump_curve_note": "يستعمل النموذج منحنيات المضخة الموجودة في المثال. استبدلها بمنحنى المصنع قبل اعتماد النتائج.",
        "sw_title": "مدخلات خطة مياه التربة متعددة القطاعات",
        "sw_note": "عدّل بيانات كل قطاع. السعة الحقلية ونقطة الذبول محتوى مائي حجمي m³/m³، وETc بالملم/يوم.",
        "sw_name": "اسم القطاع", "sw_flow": "التصريف (لتر/ساعة)",
        "sw_fc": "السعة الحقلية", "sw_wp": "نقطة الذبول", "sw_root": "عمق الجذور (م)",
        "sw_depletion": "نسبة الاستنزاف", "sw_etc": "ETc (ملم/يوم)",
        "sw_area": "المساحة المروية (م²)", "sw_eff": "كفاءة الري (%)",
        "sw_runtime": "ساعات التشغيل المتاحة يومياً", "sw_horizon": "أفق التخطيط (يوم)",
        "sw_apply": "تطبيق مدخلات خطة مياه التربة",
        "cs_title": "خطة الغسيل حسب المحصول",
        "cs_note": "أدخل ECw عند 25 درجة مئوية. اترك ECe فارغاً للمحاصيل المدعومة في جدول FAO. للمحاصيل غير المدرجة، أدخل قيمة موثقة.",
        "cs_ec": "ECw (dS/m)", "cs_yield": "مردود المحصول المستهدف (%)",
        "cs_name": "اسم المحصول", "cs_ece": "عتبة ECe (dS/m)",
        "cs_apply": "تطبيق مدخلات خطة الملوحة",
        "results_soil": "ملخص خطة مياه التربة",
        "results_crops": "نتائج المحاصيل والاحتياج للغسيل",
        "results_calendar": "تقويم الري اليومي",
        "metric_volume": "حجم الإضافة الإجمالي (لتر)",
        "metric_runtime": "زمن التشغيل الإجمالي (ساعة)",
        "metric_fit": "مطابقة سعة التشغيل اليومية",
        "metric_events": "عدد أحداث الري",
        "metric_interval": "فترة الري (يوم)",
        "metric_leaching": "نسبة الغسيل المطلوبة (%)",
        "metric_status": "حالة التقييم",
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
        "hydraulic_success": "اكتمل الحساب والتصميم مستوفٍ للفحوصات الهيدروليكية.",
        "hydraulic_failed_message": "اكتمل الحساب لكن التصميم أخفق في فحص هيدروليكي واحد أو أكثر.",
        "hydraulic_partial_message": "اكتمل الحساب لكن تقييم التصميم غير مكتمل. راجع الفحوصات غير المقيمة.",
        "hydraulic_unknown_message": "اكتمل الحساب لكن الحالة الهيدروليكية غير محددة.",
        "hydraulic_passed": "ناجح", "hydraulic_failed": "فاشل",
        "hydraulic_partially_assessed": "تقييم جزئي", "hydraulic_not_assessed": "غير مقيم",
        "error": "تعذر تنفيذ التحليل",
        "example": "إعادة تحميل المثال",
        "status": "الحالة الهيدروليكية",
        "sectors": "عدد القطاعات",
        "warnings": "تنبيهات ومراجعات",
        "missing_gui": "ثبّت الواجهة الاختيارية بالأمر: pip install -e '.[gui]'",
    },
    "fr": {
        "wq_title": "Analyse de la qualité de l’eau",
        "cp_title": "Saisie du plan intégré", "cp_note": "Modifiez les secteurs, le sol, les conduites et le calendrier. Remplacez la courbe de pompe par les données fabricant.",
        "cp_sector": "Secteur", "cp_laterals": "Nombre de rampes", "cp_emitters": "Goutteurs par rampe", "cp_emitter_flow": "Débit du goutteur (L/h)", "cp_lateral_length": "Longueur de rampe (m)", "cp_lateral_diameter": "Diamètre intérieur de rampe (m)", "cp_manifold_length": "Longueur du collecteur (m)", "cp_manifold_diameter": "Diamètre intérieur du collecteur (m)", "cp_inlet_pressure": "Pression d’entrée (bar)",
        "cp_fc": "Capacité au champ (m³/m³)", "cp_wp": "Point de flétrissement (m³/m³)", "cp_root": "Profondeur racinaire (m)", "cp_depletion": "Fraction d’épuisement", "cp_etc": "ETc (mm/jour)", "cp_area": "Surface irriguée (m²)", "cp_efficiency": "Efficacité (%)", "cp_runtime": "Heures disponibles par jour", "cp_horizon": "Horizon (jours)", "cp_elevation": "Dénivelé (m)", "cp_upstream_length": "Longueur conduite amont (m)", "cp_upstream_diameter": "Diamètre intérieur amont (m)", "cp_hw": "Coefficient Hazen-Williams", "cp_local_loss": "Coefficient de pertes singulières", "cp_motor_eff": "Rendement moteur (%)", "cp_ecw": "Salinité ECw (dS/m)", "cp_et0": "ET0 (mm/jour)", "cp_yield": "Rendement cible (%)", "cp_na": "Sodium (meq/L)", "cp_ca": "Calcium (meq/L)", "cp_mg": "Magnésium (meq/L)", "cp_apply": "Appliquer le plan intégré", "cp_filter": "Mesures et entretien du filtre", "cp_filter_trend_enable": "Saisir l’historique de perte de charge", "cp_filter_clean_enable": "Évaluer le nettoyage", "cp_filter_date": "Date (AAAA-MM-JJ)", "cp_filter_dp": "Perte de charge (bar)", "cp_filter_flow": "Débit (m³/h)", "cp_filter_threshold": "Seuil de nettoyage (bar)", "cp_filter_tolerance": "Tolérance de variation du débit (%)", "cp_filter_before": "Perte de charge avant nettoyage (bar)", "cp_filter_after": "Perte de charge après nettoyage (bar)", "cp_filter_acceptable": "Perte de charge acceptable après nettoyage (bar)", "cp_backwash_enable": "Saisir les données de contre-lavage", "cp_backwash_flow": "Débit par filtre (L/h)", "cp_backwash_duration": "Durée par filtre (min)", "cp_backwash_count": "Nombre de filtres", "cp_backwash_mode": "Mode de contre-lavage", "cp_backwash_cycles": "Cycles par jour", "cp_backwash_makeup": "Débit de réalimentation disponible (L/h)", "cp_fertigation": "Fertigation", "cp_fert_design_enable": "Calculer la dose d’engrais", "cp_fert_target": "Concentration nutritive cible (mg/L)", "cp_fert_flow": "Débit d’irrigation pendant l’injection (m³/h)", "cp_fert_fraction": "Fraction nutritive de l’engrais", "cp_fert_stock": "Concentration de la solution mère (kg/L)", "cp_fert_duration": "Durée d’injection (h)", "cp_fert_calibration_enable": "Étalonner l’injecteur par mesure du réservoir", "cp_fert_volume": "Volume de solution prélevé (L)", "cp_fert_measure_duration": "Durée de mesure (min)", "cp_fert_nominal": "Débit nominal de l’injecteur (L/h)", "cp_fert_tolerance": "Écart acceptable (%)", "cp_fert_actual_enable": "Calculer la concentration réelle mesurée", "cp_fert_stock_nutrient": "Concentration nutritive de la solution (mg/L)", "cp_fert_measured_flow": "Débit mesuré de l’injecteur (L/h)", "cp_fert_source": "Concentration nutritive de l’eau source (mg/L)", "cp_metered": "Vérification au champ par compteur", "cp_metered_enable": "Saisir les mesures de l’événement", "cp_metered_target": "Volume d’irrigation cible (m³)", "cp_metered_start": "Index du compteur avant irrigation (m³)", "cp_metered_end": "Index du compteur après irrigation (m³)", "cp_metered_duration": "Durée réelle d’irrigation (min)", "cp_metered_flow": "Débit de conception du secteur (m³/h)", "cp_metered_tolerance": "Écart de volume acceptable (%)", "cp_metered_depth_enable": "Calculer la lame à partir du volume mesuré", "cp_metered_area": "Surface irriguée (m²)", "cp_metered_net_depth": "Lame nette cible (mm)", "cp_metered_efficiency": "Efficacité d’application estimée (%)", "cp_field_application": "Mesure du stockage d’eau du sol après irrigation", "cp_field_application_enable": "Saisir l’humidité du sol avant et après irrigation", "cp_field_area": "Surface irriguée (m²)", "cp_field_applied_volume": "Volume d’eau appliqué (m³)", "cp_field_layer_depth": "Épaisseur de la couche de sol (m)", "cp_field_moisture_before": "Humidité volumique avant irrigation (m³/m³)", "cp_field_moisture_after": "Humidité volumique après irrigation (m³/m³)", "cp_field_measurements": "Mesures de terrain des goutteurs et de la pompe", "cp_emitter_measure_enable": "Saisir les échantillons de débit des goutteurs", "cp_emitter_sector": "Secteur", "cp_emitter_volume": "Volume recueilli (ml)", "cp_emitter_duration": "Durée de collecte (min)", "cp_emitter_position": "Position du goutteur", "cp_emitter_lateral": "Identifiant de rampe", "cp_pump_measure_enable": "Saisir les mesures de performance de la pompe", "cp_pump_flow": "Débit mesuré (m³/h)", "cp_pump_head": "HMT mesurée (m)", "cp_pump_power": "Puissance électrique mesurée (kW)", "cp_sensor_plan_enable": "Utiliser les mesures des capteurs du sol pour ajuster le calendrier", "cp_sensor_note": "Saisissez une mesure représentative pour chaque couche racinaire. Ne mélangez pas les mesures près des goutteurs et entre les arbres dans une seule moyenne. Pour les mesures spatiales, saisissez des volumes de sol indépendants et sans chevauchement dont la somme égale le volume racinaire humidifié. Ne déduisez pas ces volumes de l’espacement des capteurs. Saisissez le débit réel du secteur. Des mesures contradictoires suspendent la décision d’irrigation.", "cp_sensor_vwc": "Humidité volumique mesurée (m³/m³)", "cp_sensor_layer": "Épaisseur de la couche représentée (m)", "cp_sensor_flow": "Débit réel du secteur (L/h)", "cp_sensor_spatial_enable": "Ajouter des mesures spatiales près des goutteurs et entre les arbres", "cp_sensor_spatial_position": "Position de mesure", "cp_sensor_spatial_volume": "Volume de sol représenté (m³)", "cp_sensor_effective_volume": "Volume effectif de la zone racinaire humidifiée (m³)", "cp_meter_accuracy": "Étalonnage du compteur d’eau", "cp_meter_accuracy_enable": "Saisir un contrôle de précision du compteur", "cp_meter_accuracy_start": "Index initial (m³)", "cp_meter_accuracy_end": "Index final (m³)", "cp_meter_accuracy_reference": "Volume de référence traçable (m³)", "cp_meter_accuracy_tolerance": "Erreur acceptable (%)", "cp_hydraulic": "Secteurs et hydraulique", "cp_soil": "Sol et calendrier", "cp_quality": "Eau et salinité", "cp_pump_note": "La courbe et le rendement de pompe proviennent de l’exemple. Remplacez-les par les données fabricant.",

        "wq_ec": "Conductivité électrique ECw (dS/m)",
        "wq_na": "Sodium (meq/L)",
        "wq_ca": "Calcium (meq/L)",
        "wq_mg": "Magnésium (meq/L)",
        "wq_apply": "Appliquer l’analyse de l’eau",
        "wq_note": "Saisissez les résultats du laboratoire avec leurs unités. Ne remplacez pas les valeurs inconnues par zéro.",
        "net_title": "Paramètres du réseau ramifié",
        "net_note": "Modifiez les nœuds et les conduites selon le plan du terrain.",
        "net_root_pressure": "Pression à la source (bar)",
        "net_hw": "Coefficient Hazen-Williams",
        "net_min_pressure": "Pression minimale aux nœuds (bar)",
        "net_max_velocity": "Vitesse maximale admissible (m/s)",
        "net_junction_elev": "Altitude du raccord (m)",
        "net_north_elev": "Altitude du secteur nord (m)",
        "net_south_elev": "Altitude du secteur sud (m)",
        "net_north_demand": "Demande secteur nord (L/h)",
        "net_south_demand": "Demande secteur sud (L/h)",
        "net_main_length": "Longueur conduite principale (m)",
        "net_main_diameter": "Diamètre intérieur principal (m)",
        "net_north_length": "Longueur branche nord (m)",
        "net_north_diameter": "Diamètre intérieur branche nord (m)",
        "net_south_length": "Longueur branche sud (m)",
        "net_south_diameter": "Diamètre intérieur branche sud (m)",
        "net_apply": "Appliquer les paramètres du réseau",
        "np_title": "Paramètres du réseau et de la pompe",
        "np_note": "La courbe de pompe provient de l’exemple. Saisissez la courbe fabricant avant de valider le point de fonctionnement.",
        "node_a_demand": "Demande du secteur A (L/h)",
        "node_b_demand": "Demande du secteur B (L/h)",
        "node_a_elevation": "Altitude du nœud A (m)",
        "node_b_elevation": "Altitude du nœud B (m)",
        "main_length": "Longueur conduite principale (m)",
        "main_diameter": "Diamètre intérieur principal (m)",
        "branch_a_length": "Longueur branche A (m)",
        "branch_a_diameter": "Diamètre intérieur branche A (m)",
        "branch_b_length": "Longueur branche B (m)",
        "branch_b_diameter": "Diamètre intérieur branche B (m)",
        "static_head": "Dénivelé statique (m)",
        "upstream_length": "Longueur conduite amont (m)",
        "upstream_diameter": "Diamètre intérieur amont (m)",
        "flow_low": "Débit minimal (m³/s)",
        "flow_mid": "Débit intermédiaire (m³/s)",
        "flow_high": "Débit maximal (m³/s)",
        "pressure_a": "Pression minimale secteur A (bar)",
        "pressure_b": "Pression minimale secteur B (bar)",
        "apply_network_form": "Appliquer les paramètres du réseau et de la pompe",
        "design_form_title": "Paramètres du secteur",
        "laterals": "Nombre de rampes",
        "emitters_per_lateral": "Goutteurs par rampe",
        "emitter_flow": "Débit du goutteur (L/h)",
        "lateral_length": "Longueur de rampe (m)",
        "lateral_diameter": "Diamètre intérieur de rampe (m)",
        "manifold_length": "Longueur du collecteur (m)",
        "manifold_diameter": "Diamètre intérieur du collecteur (m)",
        "inlet_pressure": "Pression à l’entrée du secteur (bar)",
        "static_elevation": "Différence d’altitude (m)",
        "upstream_length": "Longueur de conduite amont (m)",
        "upstream_diameter": "Diamètre intérieur amont (m)",
        "apply_form": "Appliquer au JSON",
        "pump_curve_note": "Le formulaire conserve la courbe de pompe de l’exemple. Remplacez-la par la courbe fabricant avant validation.",
        "sw_title": "Paramètres du bilan hydrique par secteur",
        "sw_note": "Modifiez chaque secteur. FC et WP sont des teneurs volumiques m³/m³, ETc en mm/jour.",
        "sw_name": "Nom du secteur", "sw_flow": "Débit (L/h)",
        "sw_fc": "Capacité au champ", "sw_wp": "Point de flétrissement", "sw_root": "Profondeur racinaire (m)",
        "sw_depletion": "Fraction d'épuisement", "sw_etc": "ETc (mm/jour)",
        "sw_area": "Surface irriguée (m²)", "sw_eff": "Efficacité (%)",
        "sw_runtime": "Heures disponibles par jour", "sw_horizon": "Horizon (jours)",
        "sw_apply": "Appliquer le plan hydrique",
        "cs_title": "Plan de lessivage par culture",
        "cs_note": "Saisissez ECw à 25 °C. Laissez ECe vide pour les cultures du profil FAO. Pour les autres cultures, fournissez une valeur documentée.",
        "cs_ec": "ECw (dS/m)", "cs_yield": "Rendement cible (%)",
        "cs_name": "Nom de la culture", "cs_ece": "Seuil ECe (dS/m)",
        "cs_apply": "Appliquer le plan de salinité",
        "results_soil": "Résumé du bilan hydrique",
        "results_crops": "Résultats par culture et lessivage",
        "results_calendar": "Calendrier journalier d’irrigation",
        "metric_volume": "Volume brut de recharge (L)",
        "metric_runtime": "Durée totale (h)",
        "metric_fit": "Capacité journalière suffisante",
        "metric_events": "Événements d’irrigation",
        "metric_interval": "Intervalle (jours)",
        "metric_leaching": "Fraction de lessivage requise (%)",
        "metric_status": "État de l’évaluation",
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
        "hydraulic_success": "Calcul terminé et contrôles hydrauliques conformes.",
        "hydraulic_failed_message": "Calcul terminé, mais au moins un contrôle hydraulique a échoué.",
        "hydraulic_partial_message": "Calcul terminé, mais l’évaluation hydraulique est incomplète.",
        "hydraulic_unknown_message": "Calcul terminé, mais l’état hydraulique n’est pas défini.",
        "hydraulic_passed": "Conforme", "hydraulic_failed": "Échec",
        "hydraulic_partially_assessed": "Évaluation partielle", "hydraulic_not_assessed": "Non évalué",
        "error": "Échec de l’analyse",
        "example": "Recharger l’exemple",
        "status": "État hydraulique",
        "sectors": "Nombre de secteurs",
        "warnings": "Alertes et vérifications",
        "missing_gui": "Installez l’interface optionnelle avec : pip install -e '.[gui]'",
    },
    "en": {
        "wq_title": "Irrigation water quality analysis",
        "cp_title": "Integrated plan inputs", "cp_note": "Edit sectors, soil, pipes and scheduling. Replace the example pump curve with manufacturer data.",
        "cp_sector": "Sector", "cp_laterals": "Number of laterals", "cp_emitters": "Emitters per lateral", "cp_emitter_flow": "Emitter flow (L/h)", "cp_lateral_length": "Lateral length (m)", "cp_lateral_diameter": "Lateral internal diameter (m)", "cp_manifold_length": "Manifold length (m)", "cp_manifold_diameter": "Manifold internal diameter (m)", "cp_inlet_pressure": "Sector inlet pressure (bar)",
        "cp_fc": "Field capacity (m³/m³)", "cp_wp": "Wilting point (m³/m³)", "cp_root": "Root depth (m)", "cp_depletion": "Depletion fraction", "cp_etc": "ETc (mm/day)", "cp_area": "Irrigated area (m²)", "cp_efficiency": "Application efficiency (%)", "cp_runtime": "Available runtime per day (h)", "cp_horizon": "Planning horizon (days)", "cp_elevation": "Static elevation difference (m)", "cp_upstream_length": "Upstream pipe length (m)", "cp_upstream_diameter": "Upstream pipe internal diameter (m)", "cp_hw": "Hazen-Williams coefficient", "cp_local_loss": "Local loss coefficient", "cp_motor_eff": "Motor efficiency (%)", "cp_ecw": "Irrigation water ECw (dS/m)", "cp_et0": "ET0 (mm/day)", "cp_yield": "Target yield (%)", "cp_na": "Sodium (meq/L)", "cp_ca": "Calcium (meq/L)", "cp_mg": "Magnesium (meq/L)", "cp_apply": "Apply integrated plan inputs", "cp_filter": "Filter measurements and maintenance", "cp_filter_trend_enable": "Enter filter pressure-drop history", "cp_filter_clean_enable": "Assess filter cleaning", "cp_filter_date": "Date (YYYY-MM-DD)", "cp_filter_dp": "Differential pressure (bar)", "cp_filter_flow": "Flow (m³/h)", "cp_filter_threshold": "Cleaning threshold (bar)", "cp_filter_tolerance": "Flow variation tolerance (%)", "cp_filter_before": "Pressure drop before cleaning (bar)", "cp_filter_after": "Pressure drop after cleaning (bar)", "cp_filter_acceptable": "Acceptable post-cleaning pressure drop (bar)", "cp_backwash_enable": "Enter filter backwash data", "cp_backwash_flow": "Backwash flow per filter (L/h)", "cp_backwash_duration": "Backwash duration per filter (min)", "cp_backwash_count": "Number of filters", "cp_backwash_mode": "Backwash mode", "cp_backwash_cycles": "Backwash cycles per day", "cp_backwash_makeup": "Available makeup flow (L/h)", "cp_fertigation": "Fertigation", "cp_fert_design_enable": "Calculate fertilizer dose", "cp_fert_target": "Target nutrient concentration (mg/L)", "cp_fert_flow": "Irrigation flow during injection (m³/h)", "cp_fert_fraction": "Nutrient fraction in fertilizer", "cp_fert_stock": "Stock solution concentration (kg/L)", "cp_fert_duration": "Injection duration (h)", "cp_fert_calibration_enable": "Calibrate injector from tank drawdown", "cp_fert_volume": "Stock solution volume withdrawn (L)", "cp_fert_measure_duration": "Measurement duration (min)", "cp_fert_nominal": "Nominal injector flow (L/h)", "cp_fert_tolerance": "Acceptable deviation (%)", "cp_fert_actual_enable": "Calculate actual concentration from measurements", "cp_fert_stock_nutrient": "Stock nutrient concentration (mg/L)", "cp_fert_measured_flow": "Measured injector flow (L/h)", "cp_fert_source": "Source-water nutrient concentration (mg/L)", "cp_metered": "Field verification from water meter", "cp_metered_enable": "Enter irrigation event meter readings", "cp_metered_target": "Target irrigation volume (m³)", "cp_metered_start": "Meter reading before irrigation (m³)", "cp_metered_end": "Meter reading after irrigation (m³)", "cp_metered_duration": "Actual irrigation duration (min)", "cp_metered_flow": "Designed sector flow (m³/h)", "cp_metered_tolerance": "Acceptable volume deviation (%)", "cp_metered_depth_enable": "Calculate applied depth from measured volume", "cp_metered_area": "Irrigated area (m²)", "cp_metered_net_depth": "Target net irrigation depth (mm)", "cp_metered_efficiency": "Estimated application efficiency (%)", "cp_field_application": "Measure soil-water storage after irrigation", "cp_field_application_enable": "Enter soil moisture before and after irrigation", "cp_field_area": "Irrigated area (m²)", "cp_field_applied_volume": "Applied water volume (m³)", "cp_field_layer_depth": "Soil layer thickness (m)", "cp_field_moisture_before": "Volumetric moisture before irrigation (m³/m³)", "cp_field_moisture_after": "Volumetric moisture after irrigation (m³/m³)", "cp_field_measurements": "Field measurements for emitters and pump", "cp_emitter_measure_enable": "Enter emitter discharge samples", "cp_emitter_sector": "Sector", "cp_emitter_volume": "Collected volume (mL)", "cp_emitter_duration": "Collection duration (min)", "cp_emitter_position": "Emitter position", "cp_emitter_lateral": "Lateral ID", "cp_pump_measure_enable": "Enter measured pump performance", "cp_pump_flow": "Measured flow (m³/h)", "cp_pump_head": "Measured total dynamic head (m)", "cp_pump_power": "Measured electrical input power (kW)", "cp_sensor_plan_enable": "Use soil-moisture sensor readings to adjust the irrigation calendar", "cp_sensor_note": "Enter a representative reading for each root-zone layer. Do not combine readings near emitters and between trees into one average. For spatial readings, enter distinct non-overlapping soil volumes whose sum equals the effective wetted root-zone volume. Do not infer volumes from sensor spacing. Enter the actual sector flow. Conflicting readings suspend the irrigation decision pending review.", "cp_sensor_vwc": "Measured volumetric water content (m³/m³)", "cp_sensor_layer": "Thickness represented by the reading (m)", "cp_sensor_flow": "Actual sector flow (L/h)", "cp_sensor_spatial_enable": "Add spatial readings near emitters and between trees", "cp_sensor_spatial_position": "Measurement position", "cp_sensor_spatial_volume": "Soil volume represented by reading (m³)", "cp_sensor_effective_volume": "Effective wetted root-zone volume (m³)", "cp_meter_accuracy": "Water-meter calibration", "cp_meter_accuracy_enable": "Enter water-meter accuracy check", "cp_meter_accuracy_start": "Starting meter reading (m³)", "cp_meter_accuracy_end": "Ending meter reading (m³)", "cp_meter_accuracy_reference": "Traceable reference volume (m³)", "cp_meter_accuracy_tolerance": "Acceptable error (%)", "cp_hydraulic": "Sector and hydraulic data", "cp_soil": "Soil and scheduling data", "cp_quality": "Water quality and salinity", "cp_pump_note": "The pump curve and efficiency come from the example. Replace them with manufacturer data.",

        "wq_ec": "Electrical conductivity ECw (dS/m)",
        "wq_na": "Sodium (meq/L)",
        "wq_ca": "Calcium (meq/L)",
        "wq_mg": "Magnesium (meq/L)",
        "wq_apply": "Apply water analysis",
        "wq_note": "Enter laboratory results with the correct units. Do not replace unknown values with zero.",
        "net_title": "Branched network inputs",
        "net_note": "Edit node and pipe data to match the field layout.",
        "net_root_pressure": "Source pressure (bar)",
        "net_hw": "Hazen-Williams coefficient",
        "net_min_pressure": "Minimum node pressure (bar)",
        "net_max_velocity": "Maximum allowed velocity (m/s)",
        "net_junction_elev": "Junction elevation (m)",
        "net_north_elev": "North sector elevation (m)",
        "net_south_elev": "South sector elevation (m)",
        "net_north_demand": "North sector demand (L/h)",
        "net_south_demand": "South sector demand (L/h)",
        "net_main_length": "Main pipe length (m)",
        "net_main_diameter": "Main pipe internal diameter (m)",
        "net_north_length": "North branch length (m)",
        "net_north_diameter": "North branch internal diameter (m)",
        "net_south_length": "South branch length (m)",
        "net_south_diameter": "South branch internal diameter (m)",
        "net_apply": "Apply network inputs",
        "np_title": "Network and pump inputs",
        "np_note": "The example supplies the pump curve. Enter the manufacturer curve before relying on the operating point.",
        "node_a_demand": "Sector A demand (L/h)",
        "node_b_demand": "Sector B demand (L/h)",
        "node_a_elevation": "Node A elevation (m)",
        "node_b_elevation": "Node B elevation (m)",
        "main_length": "Main pipe length (m)",
        "main_diameter": "Main pipe internal diameter (m)",
        "branch_a_length": "Branch A length (m)",
        "branch_a_diameter": "Branch A internal diameter (m)",
        "branch_b_length": "Branch B length (m)",
        "branch_b_diameter": "Branch B internal diameter (m)",
        "static_head": "Static elevation difference (m)",
        "upstream_length": "Upstream pipe length (m)",
        "upstream_diameter": "Upstream pipe internal diameter (m)",
        "flow_low": "Lowest system-curve flow (m³/s)",
        "flow_mid": "Middle flow (m³/s)",
        "flow_high": "Highest flow (m³/s)",
        "pressure_a": "Minimum pressure for sector A (bar)",
        "pressure_b": "Minimum pressure for sector B (bar)",
        "apply_network_form": "Apply network and pump inputs",
        "design_form_title": "Sector design inputs",
        "laterals": "Number of laterals",
        "emitters_per_lateral": "Emitters per lateral",
        "emitter_flow": "Emitter flow (L/h)",
        "lateral_length": "Lateral length (m)",
        "lateral_diameter": "Lateral internal diameter (m)",
        "manifold_length": "Manifold length (m)",
        "manifold_diameter": "Manifold internal diameter (m)",
        "inlet_pressure": "Sector inlet pressure (bar)",
        "static_elevation": "Static elevation difference (m)",
        "upstream_length": "Upstream pipe length (m)",
        "upstream_diameter": "Upstream pipe internal diameter (m)",
        "apply_form": "Apply inputs to JSON",
        "pump_curve_note": "The form retains the example pump curve. Replace it with the manufacturer curve before relying on results.",
        "sw_title": "Multi-sector soil-water plan inputs",
        "sw_note": "Edit each sector. FC and WP are volumetric water contents m³/m³, ETc is mm/day.",
        "sw_name": "Sector name", "sw_flow": "Flow (L/h)",
        "sw_fc": "Field capacity", "sw_wp": "Wilting point", "sw_root": "Root depth (m)",
        "sw_depletion": "Depletion fraction", "sw_etc": "ETc (mm/day)",
        "sw_area": "Irrigated area (m²)", "sw_eff": "Application efficiency (%)",
        "sw_runtime": "Available runtime hours per day", "sw_horizon": "Planning horizon (days)",
        "sw_apply": "Apply soil-water plan inputs",
        "cs_title": "Crop-specific leaching plan",
        "cs_note": "Enter ECw at 25 °C. Leave ECe blank for crops in the FAO profile. For unlisted crops, enter a documented value.",
        "cs_ec": "ECw (dS/m)", "cs_yield": "Target yield (%)",
        "cs_name": "Crop name", "cs_ece": "Target ECe (dS/m)",
        "cs_apply": "Apply salinity plan inputs",
        "results_soil": "Soil-water plan summary",
        "results_crops": "Crop leaching results",
        "results_calendar": "Daily irrigation calendar",
        "metric_volume": "Gross refill volume (L)",
        "metric_runtime": "Total runtime (hours)",
        "metric_fit": "Daily runtime capacity fit",
        "metric_events": "Irrigation events",
        "metric_interval": "Irrigation interval (days)",
        "metric_leaching": "Required leaching (%)",
        "metric_status": "Assessment status",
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
        "hydraulic_success": "Calculation completed and hydraulic checks passed.",
        "hydraulic_failed_message": "Calculation completed, but one or more hydraulic checks failed.",
        "hydraulic_partial_message": "Calculation completed, but the hydraulic assessment is incomplete.",
        "hydraulic_unknown_message": "Calculation completed, but the hydraulic status is not defined.",
        "hydraulic_passed": "Passed", "hydraulic_failed": "Failed",
        "hydraulic_partially_assessed": "Partially assessed", "hydraulic_not_assessed": "Not assessed",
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



def complete_plan_status_presentation(status, labels):
    """Return the message severity and translated label for a hydraulic status."""
    presentations = {
        "passed": ("success", "hydraulic_success", "hydraulic_passed"),
        "failed": ("error", "hydraulic_failed_message", "hydraulic_failed"),
        "partially_assessed": (
            "warning", "hydraulic_partial_message", "hydraulic_partially_assessed"
        ),
    }
    level, message_key, status_key = presentations.get(
        status,
        ("info", "hydraulic_unknown_message", "hydraulic_not_assessed"),
    )
    return level, labels[message_key], labels[status_key]



def build_dashboard_result_tables(result, workflow):
    """Expose existing soil-water and crop-salinity results as display rows."""
    if not isinstance(result, dict):
        raise ValueError("Dashboard result must be an object.")
    if workflow == "soil-water-plan":
        plan = result["soil_water_plan"]
        calendar = result["irrigation_calendar"]
        sector_rows = []
        for sector in plan["sectors"]:
            irrigation = sector["soil_water_trigger"]["irrigation"]
            sector_rows.append({
                "name": sector["name"],
                "design_flow_lph": sector["design_flow_lph"],
                "interval_days": irrigation["estimated_interval_days"],
                "gross_refill_volume_l": irrigation["gross_application_volume_l"],
                "runtime_minutes": sector["estimated_runtime_minutes"],
            })
        calendar_rows = [{
            "day": day["day"],
            "sectors": ", ".join(item["name"] for item in day["sectors"]),
            "runtime_hours": day["total_runtime_hours"],
            "fits_available_runtime": day["fits_available_runtime"],
        } for day in calendar["calendar"]]
        return {
            "summary": plan["summary"],
            "calendar_summary": calendar["summary"],
            "sectors": sector_rows,
            "calendar": calendar_rows,
        }
    if workflow == "crop-salinity-plan":
        return {
            "crops": [{
                "name": crop["name"],
                "target_root_zone_ece_ds_m": crop["target_root_zone_ece_ds_m"],
                "required_leaching_percent": crop["required_leaching_percent"],
                "screening_status": crop["screening_status"],
                "profile_source": crop["profile_source"],
            } for crop in result["crops"]],
            "target_yield_potential_percent": result["target_yield_potential_percent"],
        }
    raise ValueError(f"No dashboard result tables for workflow: {workflow}")


def build_crop_salinity_payload(
    base_payload, *, ecw_ds_m, target_yield_percent, crop_rows,
):
    """Map editable crop rows to the existing crop-specific salinity schema."""
    if not isinstance(base_payload, dict):
        raise ValueError("Base crop-salinity input must be a JSON object.")
    if not isinstance(crop_rows, list) or not crop_rows:
        raise ValueError("At least one crop is required.")
    crops = []
    for row in crop_rows:
        if not isinstance(row, dict):
            raise ValueError("Each crop row must be an object.")
        name = row.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Every crop must have a non-empty name.")
        crop = {"name": name.strip()}
        target = row.get("target_ece_ds_m")
        if target is not None:
            try:
                if target != target:
                    target = None
            except TypeError:
                pass
        if target is not None:
            crop["target_ece_ds_m"] = float(target)
        crops.append(crop)
    return {
        "ecw_ds_m": ecw_ds_m,
        "target_yield_percent": target_yield_percent,
        "crops": crops,
    }


def build_soil_water_payload(
    base_payload, *, sector_rows, available_runtime_hours_per_day,
    planning_horizon_days,
):
    """Map editable sector rows onto the maintained soil-water CLI schema."""
    if not isinstance(base_payload, dict):
        raise ValueError("Base soil-water input must be a JSON object.")
    payload = json.loads(json.dumps(base_payload))
    design = payload.get("sector_design")
    if not isinstance(design, dict) or not isinstance(design.get("sectors"), list):
        raise ValueError("Base soil-water input must contain sector_design.sectors.")
    if not isinstance(sector_rows, list) or not sector_rows:
        raise ValueError("At least one soil-water sector is required.")
    existing = {item["name"]: item for item in design["sectors"]}
    soil = {}
    sectors = []
    required = {
        "name", "sector_design_flow_lph", "field_capacity_vwc",
        "wilting_point_vwc", "root_depth_m", "depletion_fraction",
        "crop_et_mm_day", "irrigated_area_m2",
        "application_efficiency_percent",
    }
    for row in sector_rows:
        if not isinstance(row, dict) or required - set(row):
            raise ValueError("Each sector row must contain all soil-water fields.")
        name = str(row["name"]).strip()
        if not name or name in soil:
            raise ValueError("Sector names must be non-empty and unique.")
        template = existing.get(name)
        if template is None:
            template = {"name": name, "analysis": {"design_duty": {}}}
        sector = json.loads(json.dumps(template))
        sector.setdefault("analysis", {}).setdefault("design_duty", {})[
            "sector_design_flow_lph"
        ] = row["sector_design_flow_lph"]
        sectors.append(sector)
        soil[name] = {
            key: row[key] for key in (
                "field_capacity_vwc", "wilting_point_vwc", "root_depth_m",
                "depletion_fraction", "crop_et_mm_day", "irrigated_area_m2",
                "application_efficiency_percent",
            )
        }
    design["sectors"] = sectors
    payload["soil_water_by_sector"] = soil
    payload["available_runtime_hours_per_day"] = available_runtime_hours_per_day
    payload["planning_horizon_days"] = planning_horizon_days
    return payload


def build_design_payload(
    base_payload,
    *,
    number_of_laterals,
    emitters_per_lateral,
    emitter_flow_lph,
    lateral_length_m,
    lateral_diameter_m,
    manifold_length_m,
    manifold_diameter_m,
    inlet_pressure_bar,
    static_elevation_difference_m,
    upstream_pipe_length_m,
    upstream_pipe_diameter_m,
):
    """Build a design input from form values while preserving pump data."""
    if not isinstance(base_payload, dict):
        raise ValueError("Base design input must be a JSON object.")
    payload = json.loads(json.dumps(base_payload))
    payload.setdefault("sector_parameters", {}).update({
        "number_of_laterals": number_of_laterals,
        "emitters_per_lateral": emitters_per_lateral,
        "emitter_flow_lph": emitter_flow_lph,
        "lateral_length_m": lateral_length_m,
        "lateral_diameter_m": lateral_diameter_m,
        "manifold_length_m": manifold_length_m,
        "manifold_diameter_m": manifold_diameter_m,
        "inlet_pressure_bar": inlet_pressure_bar,
    })
    payload.setdefault("upstream_system_parameters", {}).update({
        "static_elevation_difference_m": static_elevation_difference_m,
        "upstream_pipe_length_m": upstream_pipe_length_m,
        "upstream_pipe_diameter_m": upstream_pipe_diameter_m,
    })
    return payload



def build_network_pump_payload(base_payload, **values):
    """Update the example network geometry while preserving pump curves."""
    if not isinstance(base_payload, dict):
        raise ValueError("Base network-pump input must be a JSON object.")
    payload = json.loads(json.dumps(base_payload))
    network = payload["network_parameters"]
    nodes = {node["id"]: node for node in network["nodes"]}
    pipes = {pipe["id"]: pipe for pipe in network["pipes"]}
    requirements = {item["name"]: item for item in network["sector_pressure_requirements"]}
    nodes["sector_a"].update({"demand_lph": values["sector_a_demand_lph"], "elevation_m": values["sector_a_elevation_m"]})
    nodes["sector_b"].update({"demand_lph": values["sector_b_demand_lph"], "elevation_m": values["sector_b_elevation_m"]})
    for key in ("main", "branch_a", "branch_b"):
        pipes[key].update({"length_m": values[f"{key}_length_m"], "diameter_m": values[f"{key}_diameter_m"]})
    requirements["A"]["minimum_pressure_bar"] = values["sector_a_minimum_pressure_bar"]
    requirements["B"]["minimum_pressure_bar"] = values["sector_b_minimum_pressure_bar"]
    payload.update({
        "static_elevation_difference_m": values["static_elevation_difference_m"],
        "upstream_pipe_length_m": values["upstream_pipe_length_m"],
        "upstream_pipe_diameter_m": values["upstream_pipe_diameter_m"],
        "flow_rates_m3_s": list(values["flow_rates_m3_s"]),
    })
    return payload



def build_network_payload(base_payload, **values):
    """Update the maintained branched-network example without changing topology."""
    if not isinstance(base_payload, dict):
        raise ValueError("Base network input must be a JSON object.")
    payload = json.loads(json.dumps(base_payload))
    nodes = {node["id"]: node for node in payload["nodes"]}
    pipes = {pipe["id"]: pipe for pipe in payload["pipes"]}
    nodes["junction"]["elevation_m"] = values["junction_elevation_m"]
    nodes["north_sector"].update({"elevation_m": values["north_elevation_m"], "demand_lph": values["north_demand_lph"]})
    nodes["south_sector"].update({"elevation_m": values["south_elevation_m"], "demand_lph": values["south_demand_lph"]})
    for key in ("main", "north_branch", "south_branch"):
        pipes[key].update({"length_m": values[f"{key}_length_m"], "diameter_m": values[f"{key}_diameter_m"]})
    pipes["main"]["local_loss_coefficient"] = values["main_local_loss_coefficient"]
    payload.update({
        "root_pressure_bar": values["root_pressure_bar"],
        "hazen_williams_c": values["hazen_williams_c"],
        "minimum_node_pressure_bar": values["minimum_node_pressure_bar"],
        "maximum_pipe_velocity_m_s": values["maximum_pipe_velocity_m_s"],
    })
    return payload



def build_water_quality_payload(base_payload, *, ecw_ds_m, sodium_meq_l, calcium_meq_l, magnesium_meq_l):
    """Map laboratory water-analysis values to the existing engine schema."""
    if not isinstance(base_payload, dict):
        raise ValueError("Base water-quality input must be a JSON object.")
    payload = json.loads(json.dumps(base_payload))
    payload["ecw_ds_m"] = ecw_ds_m
    for key, value in {
        "sodium_meq_l": sodium_meq_l,
        "calcium_meq_l": calcium_meq_l,
        "magnesium_meq_l": magnesium_meq_l,
    }.items():
        if value is None:
            payload.pop(key, None)
        else:
            payload[key] = value
    return payload


def build_complete_plan_payload(
    base_payload, *, sector_rows, available_runtime_hours_per_day,
    planning_horizon_days, static_elevation_difference_m,
    upstream_pipe_length_m, upstream_pipe_diameter_m,
    hazen_williams_c, local_loss_coefficient, motor_efficiency_percent,
    ecw_ds_m, et0_mm_day, target_yield_percent,
    sodium_meq_l=None, calcium_meq_l=None, magnesium_meq_l=None,
    crop_rows=None, filter_pressure_trend_parameters=None,
    filter_cleaning_parameters=None, filter_backwash_parameters=None,
    fertigation_parameters=None, metered_irrigation_parameters=None,
    field_irrigation_application_parameters=None, water_meter_accuracy_parameters=None,
    emitter_flow_measurements_by_sector=None, measured_pump_parameters=None,
    soil_moisture_sensor_plans_by_sector=None,
):
    """Map editable integrated-plan rows onto the existing Complete Plan schema."""
    if not isinstance(base_payload, dict):
        raise ValueError("Base complete-plan input must be a JSON object.")
    if not isinstance(sector_rows, list) or not sector_rows:
        raise ValueError("At least one complete-plan sector is required.")
    payload = json.loads(json.dumps(base_payload))
    existing = {sector["name"]: sector for sector in payload.get("sectors", [])}
    sectors, soil_by_sector = [], {}
    required = {
        "name", "number_of_laterals", "emitters_per_lateral", "emitter_flow_lph",
        "lateral_length_m", "lateral_diameter_m", "manifold_length_m",
        "manifold_diameter_m", "inlet_pressure_bar", "field_capacity_vwc",
        "wilting_point_vwc", "root_depth_m", "depletion_fraction",
        "crop_et_mm_day", "irrigated_area_m2", "application_efficiency_percent",
    }
    for row in sector_rows:
        if not isinstance(row, dict) or required - set(row):
            raise ValueError("Each complete-plan sector row must contain all hydraulic and soil fields.")
        name = str(row["name"]).strip()
        if not name or name in soil_by_sector:
            raise ValueError("Sector names must be non-empty and unique.")
        sector = json.loads(json.dumps(existing.get(name, {})))
        sector["name"] = name
        params = dict(sector.get("sector_parameters", {}))
        for key in (
            "number_of_laterals", "emitters_per_lateral", "emitter_flow_lph",
            "lateral_length_m", "lateral_diameter_m", "manifold_length_m",
            "manifold_diameter_m", "inlet_pressure_bar",
        ):
            params[key] = row[key]
        sector["sector_parameters"] = params
        sectors.append(sector)
        soil_by_sector[name] = {
            key: row[key] for key in (
                "field_capacity_vwc", "wilting_point_vwc", "root_depth_m",
                "depletion_fraction", "crop_et_mm_day", "irrigated_area_m2",
                "application_efficiency_percent",
            )
        }
    payload["sectors"] = sectors
    payload["soil_water_by_sector"] = soil_by_sector
    payload["available_runtime_hours_per_day"] = available_runtime_hours_per_day
    payload["planning_horizon_days"] = int(planning_horizon_days)
    payload.setdefault("upstream_system_parameters", {}).update({
        "static_elevation_difference_m": static_elevation_difference_m,
        "upstream_pipe_length_m": upstream_pipe_length_m,
        "upstream_pipe_diameter_m": upstream_pipe_diameter_m,
        "hazen_williams_c": hazen_williams_c,
        "local_loss_coefficient": local_loss_coefficient,
    })
    payload["motor_efficiency_percent"] = motor_efficiency_percent
    salinity = payload.setdefault("salinity_parameters", {})
    salinity.update({
        "irrigation_water_ec_ds_m": ecw_ds_m,
        "et0_mm_day": et0_mm_day,
        "target_yield_percent": int(target_yield_percent),
    })
    old_crops = salinity.get("crops_by_sector", {})
    if crop_rows is None:
        salinity["crops_by_sector"] = {
            name: old_crops[name] for name in soil_by_sector if name in old_crops
        }
    else:
        if not isinstance(crop_rows, list):
            raise ValueError("Complete-plan crop rows must be a list.")
        crops_by_sector = {}
        for row in crop_rows:
            if not isinstance(row, dict):
                raise ValueError("Each complete-plan crop row must be an object.")
            sector_name = str(row.get("sector", "")).strip()
            crop_name = str(row.get("name", "")).strip()
            if sector_name not in soil_by_sector:
                raise ValueError("Each crop must reference a known sector.")
            if not crop_name:
                raise ValueError("Every crop must have a non-empty name.")
            try:
                kc = float(row["kc"])
                crop_area = float(row["area_m2"])
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError("Each crop requires numeric Kc and area values.") from exc
            if not math.isfinite(kc) or kc <= 0 or not math.isfinite(crop_area) or crop_area <= 0:
                raise ValueError("Crop Kc and area values must be finite and positive.")
            crop = {"name": crop_name, "kc": kc, "area_m2": crop_area}
            target_ece = row.get("target_ece_ds_m")
            if target_ece is not None:
                try:
                    target_ece = float(target_ece)
                except (TypeError, ValueError):
                    target_ece = None
                if target_ece is not None and math.isfinite(target_ece):
                    crop["target_ece_ds_m"] = target_ece
            crops_by_sector.setdefault(sector_name, []).append(crop)
        salinity["crops_by_sector"] = crops_by_sector
    quality = payload.setdefault("water_quality_parameters", {})
    quality["ecw_ds_m"] = ecw_ds_m
    for key, value in {
        "sodium_meq_l": sodium_meq_l,
        "calcium_meq_l": calcium_meq_l,
        "magnesium_meq_l": magnesium_meq_l,
    }.items():
        if value is None:
            quality.pop(key, None)
        else:
            quality[key] = value
    for key, parameters in (
        ("filter_pressure_trend_parameters", filter_pressure_trend_parameters),
        ("filter_cleaning_parameters", filter_cleaning_parameters),
        ("filter_backwash_parameters", filter_backwash_parameters),
    ):
        if parameters is None:
            payload.pop(key, None)
        elif not isinstance(parameters, dict):
            raise ValueError(f"{key} must be a JSON object.")
        else:
            payload[key] = json.loads(json.dumps(parameters))
    if fertigation_parameters is None:
        payload.pop("fertigation_parameters", None)
    elif not isinstance(fertigation_parameters, dict):
        raise ValueError("fertigation_parameters must be a JSON object.")
    else:
        payload["fertigation_parameters"] = json.loads(json.dumps(fertigation_parameters))
    if metered_irrigation_parameters is None:
        payload.pop("metered_irrigation_parameters", None)
    elif not isinstance(metered_irrigation_parameters, dict):
        raise ValueError("metered_irrigation_parameters must be a JSON object.")
    else:
        payload["metered_irrigation_parameters"] = json.loads(json.dumps(metered_irrigation_parameters))
    if field_irrigation_application_parameters is None:
        payload.pop("field_irrigation_application_parameters", None)
    elif not isinstance(field_irrigation_application_parameters, dict):
        raise ValueError("field_irrigation_application_parameters must be a JSON object.")
    else:
        payload["field_irrigation_application_parameters"] = json.loads(json.dumps(field_irrigation_application_parameters))
    if water_meter_accuracy_parameters is None:
        payload.pop("water_meter_accuracy_parameters", None)
    elif not isinstance(water_meter_accuracy_parameters, dict):
        raise ValueError("water_meter_accuracy_parameters must be a JSON object.")
    else:
        payload["water_meter_accuracy_parameters"] = json.loads(json.dumps(water_meter_accuracy_parameters))
    for key, parameters in (
        ("emitter_flow_measurements_by_sector", emitter_flow_measurements_by_sector),
        ("measured_pump_parameters", measured_pump_parameters),
        ("soil_moisture_sensor_plans_by_sector", soil_moisture_sensor_plans_by_sector),
    ):
        if parameters is None:
            payload.pop(key, None)
        elif not isinstance(parameters, dict):
            raise ValueError(f"{key} must be a JSON object.")
        else:
            payload[key] = json.loads(json.dumps(parameters))
    return payload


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

    if workflow == "complete-plan":
        import pandas as pd
        defaults = load_example_payload("complete-plan")
        st.subheader(labels["cp_title"])
        st.caption(labels["cp_note"])
        st.caption(labels["cp_pump_note"])
        sector_rows = []
        for sector in defaults["sectors"]:
            name = sector["name"]
            params = sector["sector_parameters"]
            sector_rows.append({
                "name": name,
                "number_of_laterals": params["number_of_laterals"],
                "emitters_per_lateral": params["emitters_per_lateral"],
                "emitter_flow_lph": params["emitter_flow_lph"],
                "lateral_length_m": params["lateral_length_m"],
                "lateral_diameter_m": params["lateral_diameter_m"],
                "manifold_length_m": params["manifold_length_m"],
                "manifold_diameter_m": params["manifold_diameter_m"],
                "inlet_pressure_bar": params["inlet_pressure_bar"],
                **defaults["soil_water_by_sector"][name],
            })
        upstream = defaults["upstream_system_parameters"]
        salinity = defaults.get("salinity_parameters", {})
        quality = defaults.get("water_quality_parameters", {})
        crop_rows = [
            {"sector": sector_name, **crop}
            for sector_name, crops in salinity.get("crops_by_sector", {}).items()
            for crop in crops
        ]
        with st.form("complete_plan_input_form"):
            st.markdown("#### " + labels["cp_hydraulic"])
            edited = st.data_editor(
                pd.DataFrame(sector_rows), num_rows="dynamic",
                use_container_width=True, key="complete_plan_sector_editor",
                column_config={
                    "name": st.column_config.TextColumn(labels["cp_sector"], required=True),
                    "number_of_laterals": st.column_config.NumberColumn(labels["cp_laterals"], min_value=1, step=1),
                    "emitters_per_lateral": st.column_config.NumberColumn(labels["cp_emitters"], min_value=1, step=1),
                    "emitter_flow_lph": st.column_config.NumberColumn(labels["cp_emitter_flow"], min_value=0.001),
                    "lateral_length_m": st.column_config.NumberColumn(labels["cp_lateral_length"], min_value=0.001),
                    "lateral_diameter_m": st.column_config.NumberColumn(labels["cp_lateral_diameter"], min_value=0.001, format="%.4f"),
                    "manifold_length_m": st.column_config.NumberColumn(labels["cp_manifold_length"], min_value=0.001),
                    "manifold_diameter_m": st.column_config.NumberColumn(labels["cp_manifold_diameter"], min_value=0.001, format="%.4f"),
                    "inlet_pressure_bar": st.column_config.NumberColumn(labels["cp_inlet_pressure"], min_value=0.001),
                    "field_capacity_vwc": st.column_config.NumberColumn(labels["cp_fc"], min_value=0.0, max_value=1.0, format="%.3f"),
                    "wilting_point_vwc": st.column_config.NumberColumn(labels["cp_wp"], min_value=0.0, max_value=1.0, format="%.3f"),
                    "root_depth_m": st.column_config.NumberColumn(labels["cp_root"], min_value=0.001),
                    "depletion_fraction": st.column_config.NumberColumn(labels["cp_depletion"], min_value=0.001, max_value=1.0),
                    "crop_et_mm_day": st.column_config.NumberColumn(labels["cp_etc"], min_value=0.0),
                    "irrigated_area_m2": st.column_config.NumberColumn(labels["cp_area"], min_value=0.001),
                    "application_efficiency_percent": st.column_config.NumberColumn(labels["cp_efficiency"], min_value=0.01, max_value=100.0),
                },
            )
            st.markdown("#### " + labels["cp_soil"])
            c1, c2 = st.columns(2)
            runtime = c1.number_input(labels["cp_runtime"], min_value=0.01, value=float(defaults["available_runtime_hours_per_day"]), step=0.5)
            horizon = c2.number_input(labels["cp_horizon"], min_value=1, value=int(defaults["planning_horizon_days"]), step=1)
            c1, c2, c3 = st.columns(3)
            elevation = c1.number_input(labels["cp_elevation"], value=float(upstream["static_elevation_difference_m"]), step=0.5)
            upstream_length = c2.number_input(labels["cp_upstream_length"], min_value=0.001, value=float(upstream["upstream_pipe_length_m"]), step=1.0)
            upstream_diameter = c3.number_input(labels["cp_upstream_diameter"], min_value=0.001, value=float(upstream["upstream_pipe_diameter_m"]), format="%.4f")
            c1, c2, c3 = st.columns(3)
            hw = c1.number_input(labels["cp_hw"], min_value=1.0, value=float(upstream["hazen_williams_c"]), step=1.0)
            local_loss = c2.number_input(labels["cp_local_loss"], min_value=0.0, value=float(upstream.get("local_loss_coefficient", 0.0)), step=0.5)
            motor_eff = c3.number_input(labels["cp_motor_eff"], min_value=0.01, max_value=100.0, value=float(defaults.get("motor_efficiency_percent", 80.0)), step=1.0)
            st.markdown("#### " + labels["cp_quality"])
            c1, c2, c3 = st.columns(3)
            ecw = c1.number_input(labels["cp_ecw"], min_value=0.0, value=float(salinity.get("irrigation_water_ec_ds_m", quality.get("ecw_ds_m", 0.0))), step=0.05, format="%.3f")
            et0 = c2.number_input(labels["cp_et0"], min_value=0.0, value=float(salinity.get("et0_mm_day", 0.0)), step=0.1)
            yields = (100, 90, 75, 50)
            target_yield = c3.selectbox(labels["cp_yield"], options=yields, index=yields.index(int(salinity.get("target_yield_percent", 90))))
            c1, c2, c3 = st.columns(3)
            sodium = c1.number_input(labels["cp_na"], min_value=0.0, value=quality.get("sodium_meq_l"), step=0.1)
            calcium = c2.number_input(labels["cp_ca"], min_value=0.0, value=quality.get("calcium_meq_l"), step=0.1)
            magnesium = c3.number_input(labels["cp_mg"], min_value=0.0, value=quality.get("magnesium_meq_l"), step=0.1)
            st.markdown("#### " + labels["cp_filter"])
            enable_filter_trend = st.checkbox(labels["cp_filter_trend_enable"], value=False)
            filter_trend_parameters = None
            if enable_filter_trend:
                filter_measurement_columns = ["date", "differential_pressure_bar", "flow_m3_h"]
                filter_measurements = st.data_editor(
                    pd.DataFrame(columns=filter_measurement_columns),
                    num_rows="dynamic", use_container_width=True,
                    key="complete_plan_filter_measurements",
                    column_config={
                        "date": st.column_config.TextColumn(labels["cp_filter_date"], required=True),
                        "differential_pressure_bar": st.column_config.NumberColumn(labels["cp_filter_dp"], min_value=0.0, required=True),
                        "flow_m3_h": st.column_config.NumberColumn(labels["cp_filter_flow"], min_value=0.001, required=True),
                    },
                )
                c1, c2 = st.columns(2)
                filter_threshold = c1.number_input(labels["cp_filter_threshold"], min_value=0.001, value=0.5, step=0.05)
                filter_tolerance = c2.number_input(labels["cp_filter_tolerance"], min_value=0.001, value=5.0, step=0.5)
                filter_trend_parameters = {
                    "measurements": filter_measurements.to_dict(orient="records"),
                    "cleaning_threshold_bar": filter_threshold,
                    "maximum_flow_variation_percent": filter_tolerance,
                }
            enable_filter_cleaning = st.checkbox(labels["cp_filter_clean_enable"], value=False)
            filter_cleaning_parameters = None
            if enable_filter_cleaning:
                c1, c2, c3 = st.columns(3)
                filter_before = c1.number_input(labels["cp_filter_before"], min_value=0.001, value=0.5, step=0.05)
                filter_after = c2.number_input(labels["cp_filter_after"], min_value=0.0, value=0.1, step=0.05)
                filter_acceptable = c3.number_input(labels["cp_filter_acceptable"], min_value=0.0, value=0.15, step=0.05)
                filter_cleaning_parameters = {
                    "pre_cleaning_pressure_drop_bar": filter_before,
                    "post_cleaning_pressure_drop_bar": filter_after,
                    "acceptable_post_cleaning_pressure_drop_bar": filter_acceptable,
                }
            enable_filter_backwash = st.checkbox(labels["cp_backwash_enable"], value=False)
            filter_backwash_parameters = None
            if enable_filter_backwash:
                c1, c2 = st.columns(2)
                backwash_flow = c1.number_input(labels["cp_backwash_flow"], min_value=0.001, value=1800.0, step=100.0)
                backwash_duration = c2.number_input(labels["cp_backwash_duration"], min_value=0.1, value=5.0, step=0.5)
                c1, c2, c3 = st.columns(3)
                backwash_count = c1.number_input(labels["cp_backwash_count"], min_value=1, value=1, step=1)
                backwash_mode = c2.selectbox(labels["cp_backwash_mode"], options=["sequential", "simultaneous"])
                backwash_cycles = c3.number_input(labels["cp_backwash_cycles"], min_value=0.1, value=1.0, step=0.5)
                makeup_flow = st.number_input(labels["cp_backwash_makeup"], min_value=0.0, value=0.0, step=100.0)
                filter_backwash_parameters = {
                    "backwash_flow_per_filter_lph": backwash_flow,
                    "backwash_duration_minutes": backwash_duration,
                    "number_of_filters": int(backwash_count),
                    "backwash_mode": backwash_mode,
                    "cycles_per_day": backwash_cycles,
                }
                if makeup_flow > 0:
                    filter_backwash_parameters["available_makeup_flow_lph"] = makeup_flow
            st.markdown("#### " + labels["cp_fertigation"])
            fertigation_parameters = {}
            if st.checkbox(labels["cp_fert_design_enable"], value=False):
                c1, c2, c3 = st.columns(3)
                fert_target = c1.number_input(labels["cp_fert_target"], min_value=0.0, value=0.0, step=5.0)
                fert_flow = c2.number_input(labels["cp_fert_flow"], min_value=0.001, value=1.0, step=0.1)
                fert_fraction = c3.number_input(labels["cp_fert_fraction"], min_value=0.001, max_value=1.0, value=0.46, step=0.01)
                c1, c2 = st.columns(2)
                fert_stock = c1.number_input(labels["cp_fert_stock"], min_value=0.001, value=0.1, step=0.01)
                fert_duration = c2.number_input(labels["cp_fert_duration"], min_value=0.001, value=1.0, step=0.25)
                fertigation_parameters["design"] = {
                    "target_nutrient_mg_l": fert_target,
                    "irrigation_flow_m3_h": fert_flow,
                    "fertilizer_nutrient_fraction": fert_fraction,
                    "stock_solution_concentration_kg_l": fert_stock,
                    "irrigation_duration_hours": fert_duration,
                }
            if st.checkbox(labels["cp_fert_calibration_enable"], value=False):
                c1, c2, c3 = st.columns(3)
                fert_volume = c1.number_input(labels["cp_fert_volume"], min_value=0.001, value=1.0, step=0.1)
                fert_measure_duration = c2.number_input(labels["cp_fert_measure_duration"], min_value=0.001, value=15.0, step=1.0)
                fert_nominal = c3.number_input(labels["cp_fert_nominal"], min_value=0.001, value=4.0, step=0.1)
                fert_tolerance = st.number_input(labels["cp_fert_tolerance"], min_value=0.0, value=10.0, step=1.0)
                fertigation_parameters["injector_calibration"] = {
                    "measured_stock_volume_l": fert_volume,
                    "measurement_duration_minutes": fert_measure_duration,
                    "nominal_injector_flow_lph": fert_nominal,
                    "acceptable_deviation_percent": fert_tolerance,
                }
            if st.checkbox(labels["cp_fert_actual_enable"], value=False):
                c1, c2 = st.columns(2)
                actual_stock_nutrient = c1.number_input(labels["cp_fert_stock_nutrient"], min_value=0.0, value=0.0, step=1000.0)
                actual_injector_flow = c2.number_input(labels["cp_fert_measured_flow"], min_value=0.001, value=1.0, step=0.1)
                c1, c2 = st.columns(2)
                actual_irrigation_flow = c1.number_input(labels["cp_fert_flow"], min_value=0.001, value=1.0, step=0.1, key="cp_actual_fert_irrigation_flow")
                actual_source_nutrient = c2.number_input(labels["cp_fert_source"], min_value=0.0, value=0.0, step=5.0)
                fertigation_parameters["actual_delivery"] = {
                    "stock_nutrient_concentration_mg_l": actual_stock_nutrient,
                    "measured_injector_flow_lph": actual_injector_flow,
                    "irrigation_flow_m3_h": actual_irrigation_flow,
                    "source_nutrient_concentration_mg_l": actual_source_nutrient,
                }
            if not fertigation_parameters:
                fertigation_parameters = None
            st.markdown("#### " + labels["cp_metered"])
            metered_irrigation_parameters = None
            if st.checkbox(labels["cp_metered_enable"], value=False):
                c1, c2, c3 = st.columns(3)
                metered_target = c1.number_input(labels["cp_metered_target"], min_value=0.001, value=1.0, step=0.1)
                meter_start = c2.number_input(labels["cp_metered_start"], min_value=0.0, value=0.0, step=0.1)
                meter_end = c3.number_input(labels["cp_metered_end"], min_value=0.001, value=1.0, step=0.1)
                c1, c2, c3 = st.columns(3)
                metered_duration = c1.number_input(labels["cp_metered_duration"], min_value=0.001, value=60.0, step=5.0)
                metered_planned_flow = c2.number_input(labels["cp_metered_flow"], min_value=0.0, value=0.0, step=0.1)
                metered_tolerance = c3.number_input(labels["cp_metered_tolerance"], min_value=0.0, value=10.0, step=1.0)
                event_parameters = {
                    "target_volume_m3": metered_target,
                    "meter_start_m3": meter_start,
                    "meter_end_m3": meter_end,
                    "duration_minutes": metered_duration,
                    "acceptable_deviation_percent": metered_tolerance,
                }
                if metered_planned_flow > 0:
                    event_parameters["planned_sector_flow_m3_h"] = metered_planned_flow
                metered_irrigation_parameters = {"event": event_parameters}
                if st.checkbox(labels["cp_metered_depth_enable"], value=False):
                    c1, c2, c3 = st.columns(3)
                    metered_area = c1.number_input(labels["cp_metered_area"], min_value=0.001, value=100.0, step=10.0)
                    metered_net_depth = c2.number_input(labels["cp_metered_net_depth"], min_value=0.001, value=8.0, step=0.5)
                    metered_efficiency = c3.number_input(labels["cp_metered_efficiency"], min_value=0.001, max_value=100.0, value=80.0, step=1.0)
                    metered_irrigation_parameters["depth"] = {
                        "irrigated_area_m2": metered_area,
                        "target_net_depth_mm": metered_net_depth,
                        "application_efficiency_percent": metered_efficiency,
                    }
            st.markdown("#### " + labels["cp_field_application"])
            field_irrigation_application_parameters = None
            if st.checkbox(labels["cp_field_application_enable"], value=False):
                c1, c2 = st.columns(2)
                field_area = c1.number_input(labels["cp_field_area"], min_value=0.001, value=100.0, step=10.0)
                has_meter_event = (
                    isinstance(metered_irrigation_parameters, dict)
                    and isinstance(metered_irrigation_parameters.get("event"), dict)
                )
                field_parameters = {"irrigated_area_m2": field_area}
                if not has_meter_event:
                    field_parameters["applied_volume_m3"] = c2.number_input(
                        labels["cp_field_applied_volume"], min_value=0.001, value=1.0, step=0.1
                    )
                soil_layer_columns = [
                    "depth_m", "moisture_before_m3_m3", "moisture_after_m3_m3"
                ]
                soil_layers = st.data_editor(
                    pd.DataFrame(columns=soil_layer_columns),
                    num_rows="dynamic",
                    use_container_width=True,
                    key="complete_plan_field_soil_layers",
                    column_config={
                        "depth_m": st.column_config.NumberColumn(labels["cp_field_layer_depth"], min_value=0.001, required=True),
                        "moisture_before_m3_m3": st.column_config.NumberColumn(labels["cp_field_moisture_before"], min_value=0.0, max_value=1.0, required=True),
                        "moisture_after_m3_m3": st.column_config.NumberColumn(labels["cp_field_moisture_after"], min_value=0.0, max_value=1.0, required=True),
                    },
                )
                field_parameters["soil_layers"] = soil_layers.to_dict(orient="records")
                field_irrigation_application_parameters = field_parameters
            st.markdown("#### " + labels["cp_meter_accuracy"])
            water_meter_accuracy_parameters = None
            if st.checkbox(labels["cp_meter_accuracy_enable"], value=False):
                c1, c2 = st.columns(2)
                meter_accuracy_start = c1.number_input(labels["cp_meter_accuracy_start"], min_value=0.0, value=0.0, step=0.1)
                meter_accuracy_end = c2.number_input(labels["cp_meter_accuracy_end"], min_value=0.001, value=1.02, step=0.1)
                c1, c2 = st.columns(2)
                meter_reference_volume = c1.number_input(labels["cp_meter_accuracy_reference"], min_value=0.001, value=1.0, step=0.1)
                meter_acceptable_error = c2.number_input(labels["cp_meter_accuracy_tolerance"], min_value=0.0, value=2.0, step=0.5)
                water_meter_accuracy_parameters = {
                    "meter_start_reading_m3": meter_accuracy_start,
                    "meter_end_reading_m3": meter_accuracy_end,
                    "reference_volume_m3": meter_reference_volume,
                    "acceptable_error_percent": meter_acceptable_error,
                }
            st.markdown("#### " + labels["cp_field_measurements"])
            emitter_flow_measurements_by_sector = None
            if st.checkbox(labels["cp_emitter_measure_enable"], value=False):
                emitter_columns = ["sector", "collected_volume_ml", "collection_duration_minutes", "position", "lateral_id"]
                emitter_rows = st.data_editor(
                    pd.DataFrame(columns=emitter_columns),
                    num_rows="dynamic", use_container_width=True,
                    key="complete_plan_emitter_measurements",
                    column_config={
                        "sector": st.column_config.TextColumn(labels["cp_emitter_sector"], required=True),
                        "collected_volume_ml": st.column_config.NumberColumn(labels["cp_emitter_volume"], min_value=0.001, required=True),
                        "collection_duration_minutes": st.column_config.NumberColumn(labels["cp_emitter_duration"], min_value=0.001, required=True),
                        "position": st.column_config.SelectboxColumn(labels["cp_emitter_position"], options=["head", "middle", "tail"], required=True),
                        "lateral_id": st.column_config.TextColumn(labels["cp_emitter_lateral"]),
                    },
                )
                emitter_flow_measurements_by_sector = {}
                for sample in emitter_rows.to_dict(orient="records"):
                    sector_name = str(sample.get("sector", "")).strip()
                    if not sector_name:
                        continue
                    entry = {
                        "collected_volume_ml": sample["collected_volume_ml"],
                        "collection_duration_minutes": sample["collection_duration_minutes"],
                        "position": sample["position"],
                    }
                    lateral_id = sample.get("lateral_id")
                    if lateral_id is not None and str(lateral_id).strip():
                        entry["lateral_id"] = str(lateral_id).strip()
                    emitter_flow_measurements_by_sector.setdefault(sector_name, []).append(entry)
                if not emitter_flow_measurements_by_sector:
                    emitter_flow_measurements_by_sector = None
            measured_pump_parameters = None
            if st.checkbox(labels["cp_pump_measure_enable"], value=False):
                c1, c2, c3 = st.columns(3)
                measured_pump_flow = c1.number_input(labels["cp_pump_flow"], min_value=0.001, value=1.0, step=0.1)
                measured_pump_head = c2.number_input(labels["cp_pump_head"], min_value=0.001, value=10.0, step=0.5)
                measured_pump_power = c3.number_input(labels["cp_pump_power"], min_value=0.001, value=0.5, step=0.05)
                measured_pump_parameters = {
                    "measured_flow_m3_h": measured_pump_flow,
                    "measured_total_dynamic_head_m": measured_pump_head,
                    "measured_electrical_input_power_kw": measured_pump_power,
                }
            st.markdown("#### " + labels["cp_sensor_plan_enable"])
            st.caption(labels["cp_sensor_note"])
            soil_moisture_sensor_plans_by_sector = None
            sensor_input_error = None
            if st.checkbox(labels["cp_sensor_plan_enable"], value=False):
                sensor_columns = [
                    "sector", "measured_vwc", "layer_thickness_m", "sector_flow_lph"
                ]
                sensor_rows = st.data_editor(
                    pd.DataFrame(columns=sensor_columns),
                    num_rows="dynamic", use_container_width=True,
                    key="complete_plan_root_zone_sensor_readings",
                    column_config={
                        "sector": st.column_config.TextColumn(labels["cp_sensor_sector"], required=True),
                        "measured_vwc": st.column_config.NumberColumn(labels["cp_sensor_vwc"], min_value=0.0, max_value=1.0, required=True),
                        "layer_thickness_m": st.column_config.NumberColumn(labels["cp_sensor_layer"], min_value=0.001, required=True),
                        "sector_flow_lph": st.column_config.NumberColumn(labels["cp_sensor_flow"], min_value=0.001, required=True),
                    },
                )
                sector_inputs = {
                    str(row["name"]).strip(): row
                    for row in edited.to_dict(orient="records")
                    if row.get("name") is not None and str(row["name"]).strip()
                }
                grouped_sensor_rows = {}
                for reading in sensor_rows.to_dict(orient="records"):
                    sector_name = str(reading.get("sector", "")).strip()
                    if not sector_name:
                        continue
                    grouped_sensor_rows.setdefault(sector_name, []).append(reading)
                soil_moisture_sensor_plans_by_sector = {}
                for sector_name, readings in grouped_sensor_rows.items():
                    if sector_name not in sector_inputs:
                        sensor_input_error = (
                            f"Sensor readings refer to unknown sector '{sector_name}'."
                        )
                        continue
                    sector_input = sector_inputs[sector_name]
                    measured_flows = {
                        float(reading["sector_flow_lph"])
                        for reading in readings
                        if reading.get("sector_flow_lph") is not None
                    }
                    if len(measured_flows) != 1 or any(
                        reading.get("sector_flow_lph") is None
                        for reading in readings
                    ):
                        sensor_input_error = (
                            f"Enter one consistent actual sector flow for all sensor layers in '{sector_name}'."
                        )
                        continue
                    soil_moisture_sensor_plans_by_sector[sector_name] = {
                        "sensor_readings": [
                            {
                                "measured_vwc": reading["measured_vwc"],
                                "layer_thickness_m": reading["layer_thickness_m"],
                            }
                            for reading in readings
                        ],
                        "field_capacity_vwc": sector_input["field_capacity_vwc"],
                        "wilting_point_vwc": sector_input["wilting_point_vwc"],
                        "root_depth_m": sector_input["root_depth_m"],
                        "depletion_fraction": sector_input["depletion_fraction"],
                        "irrigated_area_m2": sector_input["irrigated_area_m2"],
                        "application_efficiency_percent": sector_input["application_efficiency_percent"],
                        "sector_flow_lph": measured_flows.pop(),
                    }
                if st.checkbox(labels["cp_sensor_spatial_enable"], value=False):
                    spatial_columns = [
                        "sector", "position", "measured_vwc",
                        "represented_volume_m3", "effective_root_zone_volume_m3",
                    ]
                    spatial_rows = st.data_editor(
                        pd.DataFrame(columns=spatial_columns),
                        num_rows="dynamic", use_container_width=True,
                        key="complete_plan_spatial_sensor_readings",
                        column_config={
                            "sector": st.column_config.TextColumn(labels["cp_sensor_sector"], required=True),
                            "position": st.column_config.TextColumn(labels["cp_sensor_spatial_position"], required=True),
                            "measured_vwc": st.column_config.NumberColumn(labels["cp_sensor_vwc"], min_value=0.0, max_value=1.0, required=True),
                            "represented_volume_m3": st.column_config.NumberColumn(labels["cp_sensor_spatial_volume"], min_value=0.000001, required=True),
                            "effective_root_zone_volume_m3": st.column_config.NumberColumn(labels["cp_sensor_effective_volume"], min_value=0.000001, required=True),
                        },
                    )
                    grouped_spatial_rows = {}
                    for reading in spatial_rows.to_dict(orient="records"):
                        sector_name = str(reading.get("sector", "")).strip()
                        if not sector_name:
                            continue
                        grouped_spatial_rows.setdefault(sector_name, []).append(reading)
                    for sector_name, readings in grouped_spatial_rows.items():
                        if sector_name not in soil_moisture_sensor_plans_by_sector:
                            sensor_input_error = (
                                f"Spatial sensor readings require a root-zone layer profile for sector '{sector_name}'."
                            )
                            continue
                        effective_volumes = {
                            float(reading["effective_root_zone_volume_m3"])
                            for reading in readings
                            if reading.get("effective_root_zone_volume_m3") is not None
                        }
                        if len(effective_volumes) != 1 or any(
                            reading.get("effective_root_zone_volume_m3") is None
                            for reading in readings
                        ):
                            sensor_input_error = (
                                f"Enter one consistent effective root-zone volume for all spatial readings in '{sector_name}'."
                            )
                            continue
                        if any(
                            reading.get("represented_volume_m3") is None
                            or reading.get("position") is None
                            or not str(reading.get("position")).strip()
                            for reading in readings
                        ):
                            sensor_input_error = (
                                f"Each spatial reading in '{sector_name}' requires a position and represented volume."
                            )
                            continue
                        soil_moisture_sensor_plans_by_sector[sector_name][
                            "spatial_sensor_readings"
                        ] = [
                            {
                                "position": str(reading["position"]).strip(),
                                "measured_vwc": reading["measured_vwc"],
                                "represented_volume_m3": reading["represented_volume_m3"],
                            }
                            for reading in readings
                        ]
                        soil_moisture_sensor_plans_by_sector[sector_name][
                            "effective_root_zone_volume_m3"
                        ] = effective_volumes.pop()
                if not soil_moisture_sensor_plans_by_sector:
                    soil_moisture_sensor_plans_by_sector = None
            st.markdown("#### " + labels["cp_crops"])
            edited_crops = st.data_editor(
                pd.DataFrame(crop_rows),
                num_rows="dynamic",
                use_container_width=True,
                key="complete_plan_crop_editor",
                column_config={
                    "sector": st.column_config.TextColumn(labels["cp_sector"], required=True),
                    "name": st.column_config.TextColumn(labels["cp_crop_name"], required=True),
                    "kc": st.column_config.NumberColumn(labels["cp_crop_kc"], min_value=0.001),
                    "area_m2": st.column_config.NumberColumn(labels["cp_crop_area"], min_value=0.001),
                    "target_ece_ds_m": st.column_config.NumberColumn(labels["cp_crop_ece"], min_value=0.001, format="%.2f"),
                },
            )
            apply_complete_plan = st.form_submit_button(labels["cp_apply"])
        if apply_complete_plan:
            try:
                if sensor_input_error:
                    raise ValueError(sensor_input_error)
                payload = build_complete_plan_payload(
                    defaults, sector_rows=edited.to_dict(orient="records"),
                    available_runtime_hours_per_day=runtime,
                    planning_horizon_days=int(horizon),
                    static_elevation_difference_m=elevation,
                    upstream_pipe_length_m=upstream_length,
                    upstream_pipe_diameter_m=upstream_diameter,
                    hazen_williams_c=hw, local_loss_coefficient=local_loss,
                    motor_efficiency_percent=motor_eff, ecw_ds_m=ecw,
                    et0_mm_day=et0, target_yield_percent=int(target_yield),
                    sodium_meq_l=sodium, calcium_meq_l=calcium,
                    magnesium_meq_l=magnesium,
                    crop_rows=edited_crops.to_dict(orient="records"),
                    filter_pressure_trend_parameters=filter_trend_parameters,
                    filter_cleaning_parameters=filter_cleaning_parameters,
                    filter_backwash_parameters=filter_backwash_parameters,
                    fertigation_parameters=fertigation_parameters,
                    metered_irrigation_parameters=metered_irrigation_parameters,
                    field_irrigation_application_parameters=field_irrigation_application_parameters,
                    water_meter_accuracy_parameters=water_meter_accuracy_parameters,
                    emitter_flow_measurements_by_sector=emitter_flow_measurements_by_sector,
                    measured_pump_parameters=measured_pump_parameters,
                    soil_moisture_sensor_plans_by_sector=soil_moisture_sensor_plans_by_sector,
                )
                st.session_state.workflow_input_json = json.dumps(
                    payload, ensure_ascii=False, indent=2, allow_nan=False
                )
            except (KeyError, TypeError, ValueError) as exc:
                st.error(f"{labels['error']}: {exc}")

    if workflow == "design":
        st.subheader(labels["design_form_title"])
        st.caption(labels["pump_curve_note"])
        defaults = load_example_payload("design")
        sector = defaults["sector_parameters"]
        upstream = defaults["upstream_system_parameters"]
        with st.form("design_input_form"):
            c1, c2, c3 = st.columns(3)
            laterals = c1.number_input(labels["laterals"], min_value=1, value=int(sector["number_of_laterals"]), step=1)
            emitters = c2.number_input(labels["emitters_per_lateral"], min_value=1, value=int(sector["emitters_per_lateral"]), step=1)
            emitter_flow = c3.number_input(labels["emitter_flow"], min_value=0.01, value=float(sector["emitter_flow_lph"]), step=0.1)
            c1, c2, c3 = st.columns(3)
            lateral_length = c1.number_input(labels["lateral_length"], min_value=0.1, value=float(sector["lateral_length_m"]), step=1.0)
            lateral_diameter = c2.number_input(labels["lateral_diameter"], min_value=0.001, value=float(sector["lateral_diameter_m"]), format="%.4f")
            manifold_length = c3.number_input(labels["manifold_length"], min_value=0.1, value=float(sector["manifold_length_m"]), step=1.0)
            c1, c2, c3 = st.columns(3)
            manifold_diameter = c1.number_input(labels["manifold_diameter"], min_value=0.001, value=float(sector["manifold_diameter_m"]), format="%.4f")
            inlet_pressure = c2.number_input(labels["inlet_pressure"], min_value=0.01, value=float(sector["inlet_pressure_bar"]), step=0.1)
            elevation = c3.number_input(labels["static_elevation"], value=float(upstream["static_elevation_difference_m"]), step=0.5)
            c1, c2 = st.columns(2)
            upstream_length = c1.number_input(labels["upstream_length"], min_value=0.1, value=float(upstream["upstream_pipe_length_m"]), step=1.0)
            upstream_diameter = c2.number_input(labels["upstream_diameter"], min_value=0.001, value=float(upstream["upstream_pipe_diameter_m"]), format="%.4f")
            apply_form = st.form_submit_button(labels["apply_form"])
        if apply_form:
            payload = build_design_payload(
                defaults,
                number_of_laterals=int(laterals),
                emitters_per_lateral=int(emitters),
                emitter_flow_lph=emitter_flow,
                lateral_length_m=lateral_length,
                lateral_diameter_m=lateral_diameter,
                manifold_length_m=manifold_length,
                manifold_diameter_m=manifold_diameter,
                inlet_pressure_bar=inlet_pressure,
                static_elevation_difference_m=elevation,
                upstream_pipe_length_m=upstream_length,
                upstream_pipe_diameter_m=upstream_diameter,
            )
            st.session_state.workflow_input_json = json.dumps(payload, ensure_ascii=False, indent=2)


    if workflow == "network-pump":
        st.subheader(labels["np_title"])
        st.caption(labels["np_note"])
        defaults = load_example_payload("network-pump")
        network = defaults["network_parameters"]
        nodes = {node["id"]: node for node in network["nodes"]}
        pipes = {pipe["id"]: pipe for pipe in network["pipes"]}
        requirements = {item["name"]: item for item in network["sector_pressure_requirements"]}
        flows = defaults["flow_rates_m3_s"]
        with st.form("network_pump_input_form"):
            c1, c2 = st.columns(2)
            demand_a = c1.number_input(labels["node_a_demand"], min_value=0.0, value=float(nodes["sector_a"]["demand_lph"]), step=100.0)
            demand_b = c2.number_input(labels["node_b_demand"], min_value=0.0, value=float(nodes["sector_b"]["demand_lph"]), step=100.0)
            c1, c2 = st.columns(2)
            elevation_a = c1.number_input(labels["node_a_elevation"], value=float(nodes["sector_a"]["elevation_m"]), step=0.5)
            elevation_b = c2.number_input(labels["node_b_elevation"], value=float(nodes["sector_b"]["elevation_m"]), step=0.5)
            c1, c2 = st.columns(2)
            main_length = c1.number_input(labels["main_length"], min_value=0.1, value=float(pipes["main"]["length_m"]), step=1.0)
            main_diameter = c2.number_input(labels["main_diameter"], min_value=0.001, value=float(pipes["main"]["diameter_m"]), format="%.4f")
            c1, c2 = st.columns(2)
            branch_a_length = c1.number_input(labels["branch_a_length"], min_value=0.1, value=float(pipes["branch_a"]["length_m"]), step=1.0)
            branch_a_diameter = c2.number_input(labels["branch_a_diameter"], min_value=0.001, value=float(pipes["branch_a"]["diameter_m"]), format="%.4f")
            c1, c2 = st.columns(2)
            branch_b_length = c1.number_input(labels["branch_b_length"], min_value=0.1, value=float(pipes["branch_b"]["length_m"]), step=1.0)
            branch_b_diameter = c2.number_input(labels["branch_b_diameter"], min_value=0.001, value=float(pipes["branch_b"]["diameter_m"]), format="%.4f")
            c1, c2 = st.columns(2)
            static_head = c1.number_input(labels["static_head"], value=float(defaults["static_elevation_difference_m"]), step=0.5)
            upstream_length = c2.number_input(labels["upstream_length"], min_value=0.1, value=float(defaults["upstream_pipe_length_m"]), step=1.0)
            upstream_diameter = st.number_input(labels["upstream_diameter"], min_value=0.001, value=float(defaults["upstream_pipe_diameter_m"]), format="%.4f")
            c1, c2, c3 = st.columns(3)
            flow_low = c1.number_input(labels["flow_low"], min_value=0.000001, value=float(flows[0]), format="%.6f")
            flow_mid = c2.number_input(labels["flow_mid"], min_value=0.000001, value=float(flows[1]), format="%.6f")
            flow_high = c3.number_input(labels["flow_high"], min_value=0.000001, value=float(flows[2]), format="%.6f")
            c1, c2 = st.columns(2)
            pressure_a = c1.number_input(labels["pressure_a"], min_value=0.01, value=float(requirements["A"]["minimum_pressure_bar"]), step=0.1)
            pressure_b = c2.number_input(labels["pressure_b"], min_value=0.01, value=float(requirements["B"]["minimum_pressure_bar"]), step=0.1)
            apply_network = st.form_submit_button(labels["apply_network_form"])
        if apply_network:
            if not flow_low < flow_mid < flow_high:
                st.error("Flow rates must be strictly increasing.")
            else:
                payload = build_network_pump_payload(
                    defaults,
                    sector_a_demand_lph=demand_a, sector_b_demand_lph=demand_b,
                    sector_a_elevation_m=elevation_a, sector_b_elevation_m=elevation_b,
                    main_length_m=main_length, main_diameter_m=main_diameter,
                    branch_a_length_m=branch_a_length, branch_a_diameter_m=branch_a_diameter,
                    branch_b_length_m=branch_b_length, branch_b_diameter_m=branch_b_diameter,
                    static_elevation_difference_m=static_head,
                    upstream_pipe_length_m=upstream_length, upstream_pipe_diameter_m=upstream_diameter,
                    flow_rates_m3_s=(flow_low, flow_mid, flow_high),
                    sector_a_minimum_pressure_bar=pressure_a, sector_b_minimum_pressure_bar=pressure_b,
                )
                st.session_state.workflow_input_json = json.dumps(payload, ensure_ascii=False, indent=2)


    if workflow == "network":
        st.subheader(labels["net_title"])
        st.caption(labels["net_note"])
        defaults = load_example_payload("network")
        nodes = {node["id"]: node for node in defaults["nodes"]}
        pipes = {pipe["id"]: pipe for pipe in defaults["pipes"]}
        with st.form("network_input_form"):
            c1, c2 = st.columns(2)
            root_pressure = c1.number_input(labels["net_root_pressure"], min_value=0.01, value=float(defaults["root_pressure_bar"]), step=0.1)
            hw = c2.number_input(labels["net_hw"], min_value=1.0, value=float(defaults["hazen_williams_c"]), step=1.0)
            c1, c2 = st.columns(2)
            min_pressure = c1.number_input(labels["net_min_pressure"], min_value=0.01, value=float(defaults["minimum_node_pressure_bar"]), step=0.1)
            max_velocity = c2.number_input(labels["net_max_velocity"], min_value=0.01, value=float(defaults["maximum_pipe_velocity_m_s"]), step=0.1)
            c1, c2, c3 = st.columns(3)
            junction_elev = c1.number_input(labels["net_junction_elev"], value=float(nodes["junction"]["elevation_m"]), step=0.5)
            north_elev = c2.number_input(labels["net_north_elev"], value=float(nodes["north_sector"]["elevation_m"]), step=0.5)
            south_elev = c3.number_input(labels["net_south_elev"], value=float(nodes["south_sector"]["elevation_m"]), step=0.5)
            c1, c2 = st.columns(2)
            north_demand = c1.number_input(labels["net_north_demand"], min_value=0.0, value=float(nodes["north_sector"]["demand_lph"]), step=100.0)
            south_demand = c2.number_input(labels["net_south_demand"], min_value=0.0, value=float(nodes["south_sector"]["demand_lph"]), step=100.0)
            c1, c2 = st.columns(2)
            main_length = c1.number_input(labels["net_main_length"], min_value=0.1, value=float(pipes["main"]["length_m"]), step=1.0)
            main_diameter = c2.number_input(labels["net_main_diameter"], min_value=0.001, value=float(pipes["main"]["diameter_m"]), format="%.4f")
            c1, c2 = st.columns(2)
            north_length = c1.number_input(labels["net_north_length"], min_value=0.1, value=float(pipes["north_branch"]["length_m"]), step=1.0)
            north_diameter = c2.number_input(labels["net_north_diameter"], min_value=0.001, value=float(pipes["north_branch"]["diameter_m"]), format="%.4f")
            c1, c2 = st.columns(2)
            south_length = c1.number_input(labels["net_south_length"], min_value=0.1, value=float(pipes["south_branch"]["length_m"]), step=1.0)
            south_diameter = c2.number_input(labels["net_south_diameter"], min_value=0.001, value=float(pipes["south_branch"]["diameter_m"]), format="%.4f")
            apply_network = st.form_submit_button(labels["net_apply"])
        if apply_network:
            payload = build_network_payload(
                defaults, root_pressure_bar=root_pressure, hazen_williams_c=hw,
                minimum_node_pressure_bar=min_pressure, maximum_pipe_velocity_m_s=max_velocity,
                junction_elevation_m=junction_elev, north_elevation_m=north_elev,
                south_elevation_m=south_elev, north_demand_lph=north_demand,
                south_demand_lph=south_demand, main_length_m=main_length,
                main_diameter_m=main_diameter, north_branch_length_m=north_length,
                north_branch_diameter_m=north_diameter, south_branch_length_m=south_length,
                south_branch_diameter_m=south_diameter,
                main_local_loss_coefficient=float(pipes["main"].get("local_loss_coefficient", 0.0)),
            )
            st.session_state.workflow_input_json = json.dumps(payload, ensure_ascii=False, indent=2)


    if workflow == "water-quality":
        st.subheader(labels["wq_title"])
        st.caption(labels["wq_note"])
        defaults = load_example_payload("water-quality")
        with st.form("water_quality_input_form"):
            ecw = st.number_input(labels["wq_ec"], min_value=0.0, value=float(defaults["ecw_ds_m"]), step=0.01, format="%.3f")
            c1, c2, c3 = st.columns(3)
            sodium = c1.number_input(labels["wq_na"], min_value=0.0, value=float(defaults["sodium_meq_l"]), step=0.1)
            calcium = c2.number_input(labels["wq_ca"], min_value=0.0, value=float(defaults["calcium_meq_l"]), step=0.1)
            magnesium = c3.number_input(labels["wq_mg"], min_value=0.0, value=float(defaults["magnesium_meq_l"]), step=0.1)
            apply_water_quality = st.form_submit_button(labels["wq_apply"])
        if apply_water_quality:
            payload = build_water_quality_payload(
                defaults, ecw_ds_m=ecw, sodium_meq_l=sodium,
                calcium_meq_l=calcium, magnesium_meq_l=magnesium,
            )
            st.session_state.workflow_input_json = json.dumps(payload, ensure_ascii=False, indent=2)



    if workflow == "crop-salinity-plan":
        st.subheader(labels["cs_title"])
        import pandas as pd
        st.caption(labels["cs_note"])
        defaults = load_example_payload("crop-salinity-plan")
        with st.form("crop_salinity_input_form"):
            c1, c2 = st.columns(2)
            ecw = c1.number_input(
                labels["cs_ec"], min_value=0.0,
                value=float(defaults["ecw_ds_m"]), step=0.05, format="%.3f",
            )
            target_yield = c2.selectbox(
                labels["cs_yield"], options=(100, 90, 75, 50),
                index=(100, 90, 75, 50).index(
                    int(defaults.get("target_yield_percent", 90))
                ),
            )
            crop_rows = [
                {"name": crop["name"], "target_ece_ds_m": crop.get("target_ece_ds_m")}
                for crop in defaults["crops"]
            ]
            edited_crops = st.data_editor(
                pd.DataFrame(crop_rows),
                num_rows="dynamic",
                use_container_width=True,
                key="crop_salinity_editor",
                column_config={
                    "name": st.column_config.TextColumn(labels["cs_name"], required=True),
                    "target_ece_ds_m": st.column_config.NumberColumn(
                        labels["cs_ece"], min_value=0.001, format="%.2f",
                    ),
                },
            )
            apply_crop_salinity = st.form_submit_button(labels["cs_apply"])
        if apply_crop_salinity:
            try:
                payload = build_crop_salinity_payload(
                    defaults, ecw_ds_m=ecw,
                    target_yield_percent=int(target_yield),
                    crop_rows=edited_crops.to_dict(orient="records"),
                )
            except (KeyError, TypeError, ValueError) as exc:
                st.error(f"{labels['error']}: {exc}")
            else:
                st.session_state.workflow_input_json = json.dumps(
                    payload, ensure_ascii=False, indent=2, allow_nan=False
                )

    if workflow == "soil-water-plan":
        st.subheader(labels["sw_title"])
        st.caption(labels["sw_note"])
        defaults = load_example_payload("soil-water-plan")
        rows = []
        for sector in defaults["sector_design"]["sectors"]:
            name = sector["name"]
            soil = defaults["soil_water_by_sector"][name]
            rows.append({
                "name": name,
                "sector_design_flow_lph": sector["analysis"]["design_duty"]["sector_design_flow_lph"],
                **soil,
            })
        import pandas as pd
        with st.form("soil_water_input_form"):
            edited = st.data_editor(
                pd.DataFrame(rows),
                num_rows="dynamic",
                use_container_width=True,
                key="soil_water_sector_editor",
                column_config={
                    "name": st.column_config.TextColumn(labels["sw_name"], required=True),
                    "sector_design_flow_lph": st.column_config.NumberColumn(labels["sw_flow"], min_value=0.0),
                    "field_capacity_vwc": st.column_config.NumberColumn(labels["sw_fc"], min_value=0.0, max_value=1.0, format="%.3f"),
                    "wilting_point_vwc": st.column_config.NumberColumn(labels["sw_wp"], min_value=0.0, max_value=1.0, format="%.3f"),
                    "root_depth_m": st.column_config.NumberColumn(labels["sw_root"], min_value=0.001),
                    "depletion_fraction": st.column_config.NumberColumn(labels["sw_depletion"], min_value=0.0, max_value=1.0, format="%.2f"),
                    "crop_et_mm_day": st.column_config.NumberColumn(labels["sw_etc"], min_value=0.0),
                    "irrigated_area_m2": st.column_config.NumberColumn(labels["sw_area"], min_value=0.001),
                    "application_efficiency_percent": st.column_config.NumberColumn(labels["sw_eff"], min_value=0.01, max_value=100.0),
                },
            )
            c1, c2 = st.columns(2)
            runtime = c1.number_input(
                labels["sw_runtime"], min_value=0.01,
                value=float(defaults["available_runtime_hours_per_day"]), step=0.5,
            )
            horizon = c2.number_input(
                labels["sw_horizon"], min_value=1,
                value=int(defaults["planning_horizon_days"]), step=1,
            )
            apply_soil_water = st.form_submit_button(labels["sw_apply"])
        if apply_soil_water:
            try:
                payload = build_soil_water_payload(
                    defaults, sector_rows=edited.to_dict(orient="records"),
                    available_runtime_hours_per_day=runtime,
                    planning_horizon_days=int(horizon),
                )
            except (KeyError, TypeError, ValueError) as exc:
                st.error(f"{labels['error']}: {exc}")
            else:
                st.session_state.workflow_input_json = json.dumps(
                    payload, ensure_ascii=False, indent=2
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
        if workflow == "complete-plan" and isinstance(report, dict):
            level, message, status_label = complete_plan_status_presentation(
                report.get("overall_hydraulic_status"), labels
            )
            getattr(st, level)(message)
        else:
            st.success(labels["success"])

        if report is not None:
            if workflow == "complete-plan":
                left, right = st.columns(2)
                left.metric(labels["status"], status_label)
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


        if workflow in ("soil-water-plan", "crop-salinity-plan"):
            import pandas as pd
            tables = build_dashboard_result_tables(result, workflow)
            if workflow == "soil-water-plan":
                st.subheader(labels["results_soil"])
                summary = tables["summary"]
                c1, c2, c3 = st.columns(3)
                c1.metric(labels["metric_volume"], f"{summary['total_gross_refill_volume_l']:.1f}")
                c2.metric(labels["metric_runtime"], f"{summary['total_sequential_runtime_hours']:.2f}")
                c3.metric(labels["metric_fit"], "Yes" if summary["fits_available_runtime"] else "No")
                st.dataframe(pd.DataFrame(tables["sectors"]), use_container_width=True, hide_index=True)
                st.subheader(labels["results_calendar"])
                calendar_summary = tables["calendar_summary"]
                c1, c2 = st.columns(2)
                c1.metric(labels["metric_events"], calendar_summary["total_irrigation_events"])
                c2.metric(labels["metric_fit"], "Yes" if calendar_summary["all_days_fit_available_runtime"] else "No")
                st.dataframe(pd.DataFrame(tables["calendar"]), use_container_width=True, hide_index=True)
                if calendar_summary["overloaded_days"]:
                    st.warning("Overloaded irrigation days: " + ", ".join(map(str, calendar_summary["overloaded_days"])))
            else:
                st.subheader(labels["results_crops"])
                st.caption(f"{labels['metric_status']}: {tables['target_yield_potential_percent']}%")
                st.dataframe(pd.DataFrame(tables["crops"]), use_container_width=True, hide_index=True)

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
