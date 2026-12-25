AgriTech Open


Open-source agricultural tools for water management and irrigation design.


العربية | Français | English



العربية


من نحن؟


AgriTech Open مشروع مفتوح المصدر يهدف إلى تطوير أدوات تقنية وعلمية تخدم الفلاحين والمهندسين والفنيين في المجال الزراعي.


نركز على إدارة المياه وتصميم أنظمة الري، مع مراعاة ظروف المناطق الجافة وشبه الجافة.


الأداة الأولى: تصميم شبكات الري بالتنقيط


نعمل على تطوير محرك حساب هيدروليكي يساعد على:




حساب التدفق المائي المطلوب.


تحديد أقطار الأنابيب المناسبة.


حساب فواقد الضغط.


تقسيم شبكة الري إلى قطاعات.


تقدير ضغط التشغيل وارتفاع الضخ الإجمالي (HMT).


تقييم أداء شبكة الري.




مبادئ المشروع




مصادر مفتوحة وشفافة.


حسابات علمية قابلة للتحقق.


توثيق واضح ومتعدد اللغات.


أدوات عملية مستقلة عن الشركات المصنعة للمعدات.




المساهمة


نرحب بمساهمات المطورين والمهندسين والفلاحين والباحثين.



### تشخيص مساحة البلل وحجم منطقة الجذور

تربط الدالة `assess_drip_wetted_root_zone` نسبة البلل المقاسة ميدانياً بمساحة الأرض الممثلة، ثم تقارن حجم منطقة الجذور المبتلة الذي يحدده المستخدم بصورة مستقلة مع أحجام التربة التي تمثلها الحساسات. تعرض الدالة العمق المتوسط الضمني الناتج عن قسمة الحجم على مساحة البلل كمؤشر لمراجعة اتساق الهندسة، وليس كعمق جبهة بلل مقاس. يجب أن تغطي أحجام الحساسات الحجم الفعال المحدد دون تداخل أو فجوات، مع إثبات ذلك ميدانياً. هذا المسار تشخيصي فقط. لا يضرب ETc أو TAW في نسبة البلل ولا يصدر قرار ري أو زمن تشغيل.


Français


À propos


AgriTech Open est un projet open source dédié au développement d'outils techniques et scientifiques pour les agriculteurs, les ingénieurs et les techniciens agricoles.


Le projet se concentre sur la gestion de l'eau et la conception des systèmes d'irrigation, notamment dans les régions arides et semi-arides.


Premier outil : conception des réseaux goutte-à-goutte


Nous développons un moteur de calcul hydraulique permettant de :




Calculer les débits nécessaires.


Déterminer les diamètres des conduites.


Calculer les pertes de charge.


Organiser le réseau en secteurs d'irrigation.


Estimer la pression de fonctionnement et la hauteur manométrique totale (HMT).


Évaluer les performances du réseau.




Nos principes




Code source ouvert et transparent.


Calculs scientifiques vérifiables.


Documentation multilingue.


Outils indépendants des fabricants de matériel.




Contribution


Les contributions des développeurs, ingénieurs, agriculteurs et chercheurs sont les bienvenues.



English


About


AgriTech Open is an open-source project focused on developing practical and scientific tools for farmers, agricultural engineers, and irrigation technicians.


The project focuses on water management and irrigation system design, especially in arid and semi-arid regions.


First tool: Drip Irrigation Design


We are developing a hydraulic calculation engine to support:




Water flow calculations.


Pipe diameter selection.


Hydraulic head loss calculations.


Irrigation sector planning.


Operating pressure and Total Dynamic Head (TDH) estimation.


Irrigation network performance evaluation.




Project principles




Open and transparent source code.


Verifiable scientific calculations.


Multilingual documentation.


Tools independent of equipment manufacturers.




Contributing


Contributions from developers, engineers, farmers, and researchers are welcome.



License


This project is licensed under the MIT License. See the LICENSE file for details.


Project status


Active development of the irrigation calculation engine.

## Current Features

- Flow and emitter discharge calculations.
- Hazen-Williams pipe and dripline head losses.
- Emitter pressure analysis for compensating and non-compensating emitters.
- Manifold and irrigation-sector hydraulic analysis.
- Pipe sizing, velocity, pressure rating, and economic comparisons.
- Pump curves, operating point, system curve, HMT, and power.
- Integrated sector-to-pump workflow.
- JSON command-line interface.
- Daily crop-water demand and sequential sector runtime planning from ET₀, Kc, planted area, and application efficiency.
- FAO-56 soil-water storage, irrigation trigger interval, refill volume, and sector runtime estimates.
- Day-by-day irrigation calendar with daily runtime capacity checks.
- Integrated JSON command for soil-water planning and calendar generation.
- High-frequency drip leaching requirement estimates from irrigation-water EC and crop salinity tolerance.
- Arabic and French crop-name aliases for supported FAO salinity profiles, with explicit thresholds for unlisted crops.
- Optional crop-specific salinity, runtime, and irrigation-water quality assessment in the integrated `complete-plan` workflow.
- Parallel filtration-unit count estimates from design flow and manufacturer-rated filter capacity.

## Hydraulic Methodology

See [HYDRAULIC_METHODS.md](HYDRAULIC_METHODS.md) for equations, assumptions, reference sources, and model limitations.

## Quick Start

Install the package and development tools:

```bash
python -m pip install -e ".[dev]"
```

Run the example design:

```bash
agritech-irrigation design examples/drip_irrigation_design.json --output report.json
```

The example uses illustrative values only. Replace pump curves, emitter pressure limits, pipe dimensions, and site data with verified project information.

See [QUICKSTART_AR.md](QUICKSTART_AR.md) for the complete Arabic guide.

## Testing

Run the suite:

```bash
python -m pytest irrigation/tests -v
```

GitHub Actions installs the package and runs the test suite on pushes to `main` and pull requests targeting `main`.

## Development Status

The irrigation calculation package and command-line workflow are implemented for the documented scope. Further engineering validation and additional network configurations remain under active development. Review model assumptions and manufacturer data before field deployment.

Version: 0.1.0


## Measured Soil-Moisture Irrigation Planning

The `soil-moisture` command assesses a root-zone VWC reading against the FAO-56 RAW trigger. The `soil-moisture-plan` command adds a refill and runtime estimate when the trigger is reached.

Example input:

```json
{
  "measured_vwc": 0.20,
  "field_capacity_vwc": 0.30,
  "wilting_point_vwc": 0.15,
  "root_depth_m": 0.60,
  "depletion_fraction": 0.50,
  "irrigated_area_m2": 100.0,
  "application_efficiency_percent": 90.0,
  "sector_flow_lph": 1000.0,
  "leaching_fraction": 0.0
}
```

Run:

```bash
agritech-irrigation soil-moisture-plan soil_moisture_plan.json
```

The refill depth restores the measured root-zone deficit to field capacity. The leaching fraction is the intentional share of infiltrated water draining below the root zone. Application efficiency must exclude intentional leaching losses. The VWC reading must represent a calibrated root-zone average.


## Multi-depth Soil-Moisture Readings

The `calculate_root_zone_average_vwc` calculation combines layer-representative sensor readings using layer-thickness weighting. Supply each layer's measured VWC and represented thickness in metres. The layer thicknesses must cover the effective root depth within 1 mm.

Example:

```python
from irrigation.calculations import calculate_root_zone_average_vwc

result = calculate_root_zone_average_vwc(
    sensor_readings=[
        {"measured_vwc": 0.30, "layer_thickness_m": 0.20},
        {"measured_vwc": 0.20, "layer_thickness_m": 0.40},
    ],
    root_depth_m=0.60,
)
```

Use the returned `measured_root_zone_average_vwc` as the measured VWC input to the soil-moisture assessment or irrigation plan. Each reading must represent its assigned soil layer. Do not treat raw sensor spacing as layer thickness without a defensible layer assignment.


### Integrated Sensor-to-Irrigation Plan

Use `plan_irrigation_from_sensor_layers` to calculate a layer-thickness-weighted root-zone VWC average and pass it directly into the FAO-56 trigger and irrigation-volume calculation. The helper returns both the sensor aggregation details and the irrigation assessment. Sensor layer assignments still require field knowledge and calibration. The aggregation output also reports each layer's moisture condition and sets `spatial_review_required` when any layer is above field capacity or at/below wilting point. A normal root-zone average does not remove the need to inspect these local differences.

### Spatial Sensor Assessment in a Localized Wetted Root Zone

Use `assess_spatial_root_zone_sensor_distribution` to compare each sensor control volume with field capacity (FC) and wilting point (WP). The function reports local wet and dry zones, their volume-weighted mean, and whether spatial review is required. This is diagnostic only and returns `irrigation_decision: not_assessed`. Do not use a wetted-zone average in a field-area ET schedule without a separately validated relationship between wetted fraction, root uptake, and the field-area water balance. Define non-overlapping control volumes from field observations. Sensor spacing alone does not establish represented volume.



## Sensor-informed Irrigation Calendar

Pass `sensor_based_sector_decisions` to `build_irrigation_calendar` as a mapping from sector name to `"irrigate"`, `"monitor"`, `"verify_sensor"`, or `"hold"`. The `soil-water-plan` and `complete-plan` JSON commands accept the same optional mapping. Alternatively, provide `soil_moisture_assessments_by_sector` with the full assessment object for each sector. The CLI maps above-field-capacity readings to `hold`, below-wilting-point readings to `verify_sensor`, and uses the assessment decision status for other conditions. Supply one input format only. Use the status from the sector's current root-zone moisture assessment. A `"monitor"` decision skips the first pending event only. Later events keep the original interval phase, so one skipped irrigation does not restart or delay the sector cycle. A new sensor assessment is required before making the next real-time decision. The default remains unchanged when the mapping is omitted.

Example JSON fragment for either command:

```json
{
  "sensor_based_sector_decisions": {
    "north_orchard": "irrigate",
    "young_trees": "monitor",
    "south_block": "verify_sensor",
    "low_area": "hold"
  }
}
```

The mapping is optional and must use the exact sector names from the generated sector design. Accepted values are:

- `irrigate`: schedule the sector according to its soil-water interval.
- `monitor`: skip the first pending event, then retain the original interval phase.
- `verify_sensor`: withhold the sector for the full planning horizon until a new assessment is available.
- `hold`: withhold the sector for the full planning horizon, for example when measured VWC is above field capacity.

These decisions are supplied explicitly by the operator. The CLI does not infer them from ECw, crop names, or incomplete sensor readings. The `complete-plan` decision summary also reports each sector's `sensor_decision`, whether irrigation is withheld, counts of sectors on hold or under monitoring, and the number of first events skipped. Its warnings identify sectors awaiting sensor verification, held for drainage review, or skipping a due event for monitoring.


### Isolated Point-Emitter Wetted Bulbs

Use `calculate_isolated_emitter_bulb_wetted_fraction` when individual emitter bulbs remain separate at the selected active-root depth. Supply measured bulb width across the row, measured bulb length along the row, emitter spacing, and crop-row spacing. The function estimates elliptical bulb area divided by the ground area represented by one emitter. It rejects dimensions exceeding the emitter grid spacing, because overlapping bulbs require a measured combined wetted area rather than a sum of isolated ellipses. Use `calculate_drip_wetted_fraction` for continuous wetted strips. Both methods require field measurements at a representative root depth.


### Drip Wetted Area and Root-Zone Volume Diagnostic

Use `assess_drip_wetted_root_zone` to relate a measured wetted fraction to represented field area and compare an independently assessed wetted root-zone volume with sensor control volumes. The function reports an implied mean depth for geometry review, not a measured wetting-front depth. Sensor control volumes must cover the supplied effective volume without overlap or gaps, as established through field assessment. This is a diagnostic only. It does not scale field-area ETc or TAW by wetted fraction and does not issue an irrigation decision or runtime.



### Optional Complete-Plan Wetted Root-Zone Diagnostic

The `complete-plan` JSON workflow accepts an optional `drip_wetted_root_zone_parameters` object. Supply represented field area, measured wetted fraction, independently assessed effective wetted root-zone volume, sensor readings with their represented soil volumes, and FC/WP. The report exposes `drip_wetted_root_zone_assessment` plus a compact entry in `decision_summary`. This diagnostic does not alter the soil-water plan or irrigation calendar, does not scale ETc or TAW by wetted fraction, and does not issue an irrigation decision. Sensor represented volumes must sum to the supplied effective root-zone volume.


### تشخيص رطوبة منطقة الجذور حسب العمق

تتيح الدالة `assess_depth_resolved_wetted_root_zone` تصنيف رطوبة التربة المقاسة في طبقات عمقية محددة، مع المقارنة بين مواضع مثل قرب النقاطة وحافة منطقة البلل. يجب إدخال حدود أعلى وأسفل كل طبقة، وقراءة VWC، والحجم الترابي الذي يمثله كل حساس بعد تقييمه ميدانياً. يجب اعتماد الطبقات العمقية نفسها في جميع المواضع، ومنع تداخلها، وأن يساوي مجموع الأحجام الحجم الفعال المحدد لمنطقة الجذور المبتلة. تعرض النتيجة المتوسط الحجمي وحالة الرطوبة لكل طبقة وموضع. لا تستنتج الدالة عمق جبهة البلل من تباعد الحساسات، ولا تصدر توصية ري.

### Depth-resolved root-zone moisture diagnostics

The `assess_depth_resolved_wetted_root_zone` function classifies measured soil moisture across explicit depth bands and sensor positions. Supply independently assessed non-overlapping control volumes. The diagnostic reports layer-level and position-level moisture conditions without estimating a wetting-front depth or issuing an irrigation decision.



### Optional Complete-Plan Depth-Resolved Wetted Root-Zone Diagnostic

The `complete-plan` workflow accepts an optional `depth_resolved_wetted_root_zone_parameters` object with `sensor_readings`, `effective_wetted_root_zone_volume_m3`, `field_capacity_vwc`, and `wilting_point_vwc`. Each reading supplies a named position, explicit top and bottom depths, measured VWC, and independently assessed represented soil volume. Every position must use the same non-overlapping depth bands. The represented volumes must sum to the effective wetted root-zone volume.

The report exposes `depth_resolved_wetted_root_zone_assessment` and a compact entry in `decision_summary`. This diagnostic does not alter the soil-water plan or irrigation calendar, estimate a wetting-front depth, or issue an irrigation decision.


### دمج التشخيص العمقي في complete-plan

يقبل مسار `complete-plan` اختيارياً الحقل `depth_resolved_wetted_root_zone_parameters`. يتطلب قراءات الحساسات، والحجم الفعال لمنطقة الجذور المبتلة، والسعة الحقلية، ونقطة الذبول. يجب أن تتضمن كل قراءة الموضع وحدّي العمق وVWC والحجم الترابي الممثل الذي جرى تقديره ميدانياً. يجب توحيد الطبقات بين المواضع ومنع تداخلها، ومطابقة مجموع الأحجام للحجم الفعال.

يعرض التقرير `depth_resolved_wetted_root_zone_assessment` وملخصاً داخل `decision_summary`. لا يغيّر هذا التشخيص خطة الماء أو تقويم الري، ولا يقدّر جبهة البلل، ولا يصدر قراراً بالري.



### Integrated complete-plan technical report

Run `complete-plan` to generate the integrated JSON result, then pass that result to `complete-plan-report` to create an Arabic Markdown summary alongside structured JSON. The optional HTML output is right-to-left, self-contained, and print-friendly. The report consolidates sector design, soil-water planning, irrigation-calendar fit, salinity and water-quality assessments, and available sensor diagnostics. It summarizes existing results and does not recalculate or change them.

### Pump compatibility by sector

When `network_pump_parameters` is supplied, Complete Plan compares each mapped sector's design flow with its branch flow at the pump operating point. It reports available pressure, the sector design inlet-pressure requirement, pressure margin, and sector status. Complete Plan recalculates each sector at its available network inlet pressure, compares the recalculated sector flow with the network branch flow, and checks actual emitter pressures against the specified minimum and maximum limits. The report retains both the design inlet pressure and available inlet pressure. Map every designed sector by name and terminal node to assess the full simultaneous network. If `sector_name` selects one sector in a multi-sector plan, all other sectors remain `not_assessed` and the overall plan is not marked fully passed. Any failed sector makes the network-pump assessment fail. Missing sector data prevents an overall passed status. See [the integrated Complete Plan pump-network example](examples/complete_plan_network_pump.json) for a complete single-sector input.

### Compatibilité de la pompe par secteur

Lorsque `network_pump_parameters` est fourni, Complete Plan compare le débit de conception de chaque secteur avec le débit de sa branche au point de fonctionnement de la pompe. Le rapport indique la pression disponible, la pression d'entrée exigée par la conception du secteur, la marge de pression et l'état du secteur. Complete Plan recalcule chaque secteur à la pression d'entrée disponible dans le réseau, compare le débit recalculé au débit de la branche et vérifie les pressions réelles des goutteurs par rapport aux limites minimale et maximale. Le rapport conserve la pression d'entrée de conception et la pression disponible. Associez chaque secteur à son nom et à son nœud terminal pour évaluer le réseau simultané complet. Si `sector_name` sélectionne un seul secteur dans un plan multi-secteurs, les autres secteurs restent `not_assessed` et le plan ne reçoit pas un statut global de réussite. Un seul secteur non conforme fait échouer l'évaluation réseau-pompe. Consultez [l'exemple Complete Plan avec réseau et pompe](examples/complete_plan_network_pump.json) pour un jeu d'entrées complet.

### توافق المضخة مع القطاعات

عند إدخال `network_pump_parameters`، يقارن Complete Plan التدفق التصميمي لكل قطاع بتدفق فرعه عند نقطة تشغيل المضخة. يعرض الضغط المتاح وضغط المدخل المطلوب في تصميم القطاع وهامش الضغط وحالة القطاع. يعيد Complete Plan حساب القطاع عند ضغط المدخل المتاح في الشبكة، ويقارن تدفقه المحسوب بتدفق الفرع، ويفحص ضغوط النقاطات الفعلية مقابل الحدين الأدنى والأقصى. يعرض التقرير ضغط المدخل التصميمي والضغط المتاح. اربط جميع القطاعات بأسمائها وعقد نهايات فروعها لتقييم الشبكة المتزامنة كاملة. عند تحديد `sector_name` لقطاع واحد في خطة متعددة القطاعات، تظهر القطاعات الأخرى `not_assessed` ولا تحصل الخطة على نجاح إجمالي. فشل قطاع واحد يجعل تقييم الشبكة والمضخة فاشلاً. راجع مثال [Complete Plan مع شبكة المضخة](examples/complete_plan_network_pump.json) للاطلاع على مدخلات متكاملة.

```bash
agritech-irrigation complete-plan examples/complete_irrigation_plan.json --output complete-result.json
agritech-irrigation complete-plan-report complete-result.json --output complete-technical-report.json --html-output complete-technical-report.html
```


### Multilingual complete-plan reports

The complete-plan-report command supports Arabic, French, and English. Arabic remains the default. HTML output uses right-to-left direction for Arabic and left-to-right direction for French and English.

```bash
agritech-irrigation complete-plan-report complete-result.json --language fr --output rapport.json --html-output rapport.html
agritech-irrigation complete-plan-report complete-result.json --language en --output report.json --html-output report.html
```

### التقارير متعددة اللغات

يدعم الأمر complete-plan-report العربية والفرنسية والإنجليزية. تبقى العربية اللغة الافتراضية، ويتغير اتجاه صفحة HTML تلقائياً حسب اللغة.


### Multilingual complete-plan reports

The complete-plan-report command supports Arabic, French, and English. Arabic remains the default. HTML output uses right-to-left direction for Arabic and left-to-right direction for French and English.

```bash
agritech-irrigation complete-plan-report complete-result.json --language fr --output rapport.json --html-output rapport.html
agritech-irrigation complete-plan-report complete-result.json --language en --output report.json --html-output report.html
```

### التقارير متعددة اللغات

يدعم الأمر complete-plan-report العربية والفرنسية والإنجليزية. تبقى العربية اللغة الافتراضية، ويتغير اتجاه صفحة HTML تلقائياً حسب اللغة.


### Multilingual pipe diameter reports

The pipe-report command supports Arabic, French, and English. Arabic remains the default.

```bash
agritech-irrigation pipe-report decision.json --language fr --output rapport.json
agritech-irrigation pipe-report decision.json --language en --output report.json
```


Pipe diameter reports also support self-contained, print-friendly HTML output. Use `--html-output` with `pipe-report`; the generated page follows the selected report language and text direction.

```bash
agritech-irrigation pipe-report decision.json --language fr --output rapport.json --html-output rapport.html
```


## Optional graphical interface

The Streamlit dashboard provides a graphical entry point for the integrated hydraulic sector design, soil-water plan, irrigation calendar, and technical report. The calculation engine has no new mandatory dependencies. Install the optional interface and launch it from the repository root:

```bash
python -m pip install -e ".[gui]"
streamlit run irrigation/gui.py
```

The dashboard supports `design`, `complete-plan`, `network`, `network-pump`, `crop-salinity-plan`, `water-quality`, `soil-water-plan`, and `pipe-decision`. It loads the matching maintained example JSON for each workflow. The single-sector design workflow also provides a guided form for lateral and manifold geometry, emitter discharge, inlet pressure, and upstream pipe dimensions. The water-quality workflow provides a guided laboratory-input form for ECw, sodium, calcium, and magnesium. Unknown ion values are omitted rather than silently entered as zero. The branched-network workflow provides editable node elevations and sector demands, pipe lengths and diameters, source pressure, Hazen-Williams coefficient, pressure limits, and velocity limit. The network-pump workflow provides editable node demands and elevations, pipe lengths and diameters, required sector pressures, upstream conditions, and system-curve flow samples. Both forms write values into the existing JSON schemas and preserve the pump curve from the selected example. The complete-plan workflow now includes a guided multi-sector form for lateral/manifold geometry, emitter data, inlet pressure, soil-water properties, runtime, planning horizon, upstream pipe conditions, water ECw, ET0, target yield, and editable crop-by-sector rows. Laboratory ion fields stay blank when no result exists and are omitted from the submitted payload. The form maps values to the established Complete Plan schema and preserves pump curves from the example. The JSON editor remains available for advanced fields such as manufacturer pump curves, suction/NPSH, and detailed water-quality ions. The complete-plan and pipe-decision workflows display technical reports and export HTML, Markdown, and report JSON, alongside the calculation result JSON. Pipe-decision compares candidate diameters through the existing pump-system, velocity, pressure-rating, energy, payback, sensitivity, and life-cycle cost calculations. Manufacturer pipe dimensions and pressure ratings remain unverified unless supplied. The example explicitly enables the legacy unverified-specification mode for demonstration only. Report language options are Arabic, French, and English. The dashboard calls the existing calculation and reporting functions. It does not implement separate hydraulic formulas.

### واجهة الاستخدام الرسومية الاختيارية

لتثبيت الواجهة وتشغيلها:

```bash
python -m pip install -e ".[gui]"
streamlit run irrigation/gui.py
```

يتضمن مسار Complete Plan نموذجاً مرئياً متعدد القطاعات لتعديل هندسة الخطوط والموزعات والنقاطات وضغط المدخل، وخصائص التربة، وساعات التشغيل وأفق التخطيط، وأنبوب التغذية، وECw وET0 والمردود المستهدف والمحاصيل حسب القطاع. تبقى خانات الأيونات المخبرية فارغة عند غياب نتائج التحليل، وتحذف من المدخلات بدلاً من افتراض الصفر. يحافظ النموذج على منحنيات المضخة الموجودة في المثال، ويظل محرر JSON متاحاً للمدخلات المتقدمة مثل منحنيات المصنع وبيانات السحب وNPSH. تتضمن الواجهة نموذجاً لإدخال نتائج تحليل مياه الري، يشمل ECw والصوديوم والكالسيوم والمغنيسيوم، مع إبقاء الأيونات مجهولة القيمة خارج الحساب بدلاً من افتراض الصفر. كما تتضمن الواجهة نموذج إدخال مرئياً لتصميم القطاع المنفرد، كما توفر نموذجاً للشبكة المتفرعة لتعديل ارتفاعات العقد وطلبات القطاعات وأطوال الأنابيب وأقطارها وضغط المصدر ومعامل Hazen-Williams وحدود الضغط والسرعة. وتوفر نموذجاً للشبكة مع المضخة لتعديل طلب العقد وارتفاعاتها وأطوال الأنابيب وأقطارها والضغوط المطلوبة وظروف التغذية ونقاط منحنى النظام، مع الحفاظ على منحنى المضخة الأصلي إلى حين إدخال منحنى المصنع.  يشمل عدد الخطوط الجانبية والنقاطات وتصريف النقاطة وأبعاد الخطوط والموزع وضغط المدخل وأنبوب التغذية، ثم يحول القيم إلى صيغة JSON المعتمدة. كما تدعم الواجهة تصميم قطاع ري منفرد، والتصميم والجدولة المتكاملة، وتحليل الشبكات المتفرعة والمضخات، وتقييم جودة المياه، واحتياجات الغسيل حسب المحصول، وخطة مياه التربة، واختيار أقطار الأنابيب والمقارنة الاقتصادية. يعرض مسار اختيار الأقطار مقارنة هيدروليكية واقتصادية وتحليل تكلفة دورة الحياة وفترة الاسترداد، ويصدر تقرير HTML وMarkdown وJSON. يجب إدخال أبعاد الأنابيب وتصنيفات الضغط من بيانات المصنع للتحقق من ملاءمتها. المثال المرفق توضيحي ويصرح بوضع السماح بالبيانات غير المتحققة. تبقى Streamlit اعتماداً اختيارياً ولا تدخل ضمن متطلبات المحرك الأساسية.

### Interface graphique facultative

Installez et lancez le tableau de bord avec les commandes suivantes :

```bash
python -m pip install -e ".[gui]"
streamlit run irrigation/gui.py
```

Le flux Complete Plan dispose désormais d’un formulaire multi-secteurs pour la géométrie hydraulique, les goutteurs, les propriétés du sol, la durée de fonctionnement, l’horizon, la conduite amont, ECw, ET0, le rendement cible et les cultures par secteur. Les ions de laboratoire restent vides et sont omis si aucune mesure n’est disponible. L’éditeur JSON reste disponible pour les courbes fabricant, l’aspiration et le NPSH. Le tableau de bord prend en charge la conception d’un secteur, le plan intégré, les réseaux ramifiés, le couplage réseau-pompe, la qualité de l’eau, le lessivage par culture et le bilan hydrique du sol. Il réutilise le moteur existant et exporte les résultats JSON, ainsi que les rapports HTML et Markdown du plan intégré. L’état hydraulique est affiché séparément de l’exécution du calcul. Le message de réussite apparaît uniquement si les contrôles hydrauliques sont conformes. Un échec s’affiche en erreur et une évaluation partielle en avertissement.


## Guided soil-water dashboard form

The optional Streamlit dashboard provides an editable multi-sector form for the
`soil-water-plan` workflow. Each row maps to the existing sector flow and soil
water schema: field capacity, wilting point, root depth, depletion fraction,
crop ETc, irrigated area, and application efficiency. The form also sets daily
runtime availability and the planning horizon. Add or remove sector rows in the
table. The calculation engine and irrigation-calendar logic remain the source
of all calculated results.


## Guided crop-specific salinity form

The Streamlit dashboard includes an editable crop table for the
`crop-salinity-plan` workflow. Enter irrigation-water ECw and select the
target yield level (100, 90, 75, or 50 percent). Keep the crop ECe override
blank when using a built-in FAO crop profile. For an unlisted crop, enter a
crop-specific ECe threshold from a documented source. The calculation engine
validates crop names, duplicates, yield levels, and custom thresholds.


## Dashboard result tables

The dashboard presents sector-level refill volume, estimated interval, and
runtime for soil-water planning, followed by the daily calendar and overload
flags. Crop-salinity results appear in a crop table with target root-zone ECe,
required leaching percentage, screening status, and profile source. These
tables display values returned by the calculation engine without recomputing
agronomic or hydraulic results.


## Complete Plan results dashboard

The integrated plan has a dedicated Streamlit results page, discovered
automatically when launching `streamlit run irrigation/gui.py`. Select
"Complete Plan Dashboard" in the page navigation to review hydraulic
sector performance, soil-water demand, the irrigation calendar, salinity,
water-quality assessment, network and pump checks, and warnings. The page
displays values returned by the existing Complete Plan engine and report
builder. It does not run parallel formulas or replace missing laboratory and
manufacturer data with assumed values.


### Complete Plan dashboard consistency checks

The results page also exposes the report builder's irrigation-calendar summary,
soil-water/salinity reconciliation, drip wetted-root-zone assessment, and
depth-resolved diagnostics. Missing optional assessments are shown as
not requested. Explicit false values, zero counts, and diagnostic-only statuses
are preserved rather than treated as missing data. The overall hydraulic
decision is displayed independently from calculation execution: green success
appears only for a passed hydraulic assessment, failed assessments use an error
state, and partially assessed plans use a warning state. The dashboard remains
a read-only presentation layer over the existing calculation and report outputs.
