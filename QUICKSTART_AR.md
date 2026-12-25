# دليل التشغيل السريع بالعربية

## الهدف

توفّر الدالة `design_drip_irrigation_system` مساراً موحداً لتحليل قطاع ري بالتنقيط، وبناء منحنى النظام، ثم تحديد نقطة تقاطع منحنى المضخة مع منحنى النظام وحساب القدرة. وتوفّر `design_irrigation_sectors` تحليلاً مستقلاً لعدة قطاعات تعمل بالتتابع.

الدالة تنسّق الحسابات الموجودة. لا تضيف معادلات هيدروليكية جديدة.

## المتطلبات

- Python 3.10 أو أحدث.
- بيانات هندسية فعلية للأنابيب والقطاعات.
- منحنى المضخة من ورقة الشركة المصنّعة.
- مجال ضغط النقاطات من ورقة الشركة المصنّعة.

## مثال الاستخدام

```python
from irrigation.calculations import (
    EmitterPressureRange,
    design_drip_irrigation_system,
)

result = design_drip_irrigation_system(
    sector_parameters={
        "number_of_laterals": 10,
        "emitters_per_lateral": 20,
        "emitter_flow_lph": 4.0,
        "lateral_length_m": 40.0,
        "lateral_diameter_m": 0.016,
        "manifold_length_m": 20.0,
        "manifold_diameter_m": 0.040,
        "inlet_pressure_bar": 1.5,
        "hazen_williams_c": 150,
        # Optional elevations in meters, relative to the manifold inlet.
        # Positive values indicate uphill takeoffs.
        "lateral_takeoff_elevations_m": [0.0] * 10,
        # Optional emitter elevations in meters, relative to each lateral inlet.
        "emitter_elevations_m": [0.0] * 20,
    },
    pressure_range=EmitterPressureRange(
        minimum_bar=1.0,
        maximum_bar=4.0,
    ),
    upstream_system_parameters={
        "static_elevation_difference_m": 3.0,
        "upstream_pipe_length_m": 30.0,
        "upstream_pipe_diameter_m": 0.040,
        "hazen_williams_c": 150,
        "local_loss_coefficient": 2.0,
        "flow_rates_m3_s": [
            0.0002,
            0.0005,
            0.0010,
            0.0015,
        ],
    },
    pump_data={
        "manufacturer": "Example manufacturer",
        "model": "Example pump",
        "pump_curve": [
            (0.0001, 25.0),
            (0.0005, 19.0),
            (0.0010, 12.0),
            (0.0015, 5.0),
        ],
        "efficiency_curve": [
            (0.0001, 30.0),
            (0.0005, 45.0),
            (0.0010, 40.0),
            (0.0015, 25.0),
        ],
        "npsh_curve": [
            (0.0001, 1.0),
            (0.0005, 1.8),
            (0.0010, 3.0),
            (0.0015, 4.5),
        ],
    },
    motor_efficiency_percent=80.0,
    suction_parameters={
        "atmospheric_pressure_bar": 1.0,
        "vapor_pressure_bar": 0.03,
        "static_suction_head_m": 2.0,
        "suction_losses_m": 0.5,
    },
)

print(result["sector_analysis"]["total_flow_lph"])
print(result["design_duty"])
print(result["pump_system_analysis"]["pump_analysis"])
```

القيم أعلاه للتوضيح البرمجي فقط. لا تمثل توصية لاختيار مضخة أو أنبوب.

## تحليل عدة قطاعات بالتتابع

```python
from irrigation.calculations import design_irrigation_sectors

result = design_irrigation_sectors(
    sectors=[
        {"name": "قطاع الأشجار", "sector_parameters": tree_sector_parameters},
        {"name": "قطاع الخضروات", "sector_parameters": vegetable_sector_parameters},
    ],
    upstream_system_parameters=upstream_parameters,
    pump_data=pump_data,
    pressure_range=pressure_range,
    motor_efficiency_percent=80.0,
)

for sector in result["sectors"]:
    print(sector["name"], sector["analysis"]["design_duty"])
```

يعيد هذا المسار نتيجة مستقلة لكل قطاع باستخدام بيانات المضخة والأنبوب الرئيسي المشتركة. يفترض التشغيل بالتتابع، ولا يحسب تشغيل عدة قطاعات في الوقت نفسه أو التدفق المشترك في رأس توزيع واحد.

## حساب ET₀ اليومي من بيانات الطقس

```python
from irrigation.calculations import calculate_fao56_et0

weather = calculate_fao56_et0(
    tmin_c=18.0,
    tmax_c=31.0,
    wind_speed_2m_m_s=2.0,
    solar_radiation_mj_m2_day=20.0,
    elevation_m=10.0,
    latitude_degrees=33.78,
    day_of_year=180,
    relative_humidity_min_percent=35.0,
    relative_humidity_max_percent=85.0,
)

et0 = weather["et0_mm_day"]
```

تحسب الدالة ET₀ اليومية بمعادلة FAO-56 Penman-Monteith. أدخل قياسات اليوم للموقع. سرعة الرياح يجب أن تكون على ارتفاع مترين. أدخل ضغط البخار الفعلي مباشرة بدلاً من الرطوبة النسبية، أو أدخل الرطوبة الدنيا والعليا معاً. خط العرض موجب شمالاً وسالب جنوباً. رقم اليوم من 1 إلى 366. يفترض الحساب أن تدفق حرارة التربة اليومي يساوي صفراً.

## حساب الاحتياجات المائية للمحاصيل

```python
from irrigation.calculations import calculate_crop_water_requirements

water = calculate_crop_water_requirements(
    crops=[
        {"name": "أشجار", "kc": 0.8, "area_m2": 100.0},
        {"name": "خضروات", "kc": 1.2, "area_m2": 50.0},
    ],
    et0_mm_day=5.0,
    application_efficiency_percent=80.0,
)

daily_volume_l = water["summary"]["gross_irrigation_requirement_l_day"]
daily_volume_m3 = water["summary"]["gross_irrigation_requirement_m3_day"]
```

تعتمد المعادلة على:

- الاحتياج الصافي (لتر/يوم) = ET₀ (مم/يوم) × Kc × المساحة (م²).
- الاحتياج الإجمالي (لتر/يوم) = الاحتياج الصافي ÷ (كفاءة التطبيق ÷ 100).
- كل 1 مم من الماء فوق 1 م² يساوي 1 لتر.

أدخل ET₀ اليومي للموقع، واختر Kc حسب المحصول ومرحلة نموه. كفاءة التطبيق تقدير يعكس حالة شبكة الري. لا تحسب الوحدة ET₀ من بيانات الطقس، ولا تخصم المطر أو تضيف احتياجات الغسيل ومعالجة الملوحة. يمكن تمرير الحجم الإجمالي لكل قطاع إلى `schedule_irrigation_sectors` لحساب مدة تشغيله.


## ربط احتياجات المحاصيل بجدولة القطاعات

بعد إنشاء تصميم القطاعات عبر `design_irrigation_sectors`، استخدم الدالة التالية لحساب الاحتياج اليومي لكل قطاع ثم مدة تشغيله:

```python
from irrigation.calculations import plan_daily_irrigation_from_crops

plan = plan_daily_irrigation_from_crops(
    sector_design=sector_design,
    crops_by_sector={
        "قطاع الأشجار": [
            {"name": "أشجار مثمرة", "kc": 0.8, "area_m2": 500.0},
        ],
        "قطاع الخضروات": [
            {"name": "خضروات", "kc": 1.1, "area_m2": 300.0},
        ],
    },
    et0_mm_day=5.0,
    application_efficiency_percent=90.0,
    available_runtime_hours_per_day=8.0,
)

print(plan["daily_irrigation_requirements_l"])
print(plan["schedule"]["sectors"])
print(plan["schedule"]["summary"]["fits_available_runtime"])
```

يجب أن تطابق أسماء المفاتيح في `crops_by_sector` أسماء القطاعات في التصميم. أدخل Kc والمساحة وفق المحاصيل ومراحل نموها الفعلية. تعرض النتيجة حجم الري الإجمالي اليومي لكل قطاع وزمن تشغيله، ثم توضح ما إذا كان مجموع الأزمنة يتناسب مع ساعات التشغيل المتاحة. لا تخصم الدالة المطر ولا تضيف احتياجات الغسيل أو تعديلات الملوحة.


## تقدير فاصل الري من خصائص التربة

استخدم `calculate_irrigation_trigger` لتقدير عدد الأيام بين الريات وكمية إعادة الملء وزمن التشغيل:

```python
from irrigation.calculations import calculate_irrigation_trigger

trigger = calculate_irrigation_trigger(
    field_capacity_vwc=0.30,
    wilting_point_vwc=0.15,
    root_depth_m=0.60,
    depletion_fraction=0.50,
    crop_et_mm_day=5.0,
    irrigated_area_m2=100.0,
    application_efficiency_percent=90.0,
    sector_flow_lph=1000.0,
)

print(trigger["soil_water"]["total_available_water_mm"])
print(trigger["soil_water"]["readily_available_water_mm"])
print(trigger["irrigation"]["estimated_interval_days"])
print(trigger["irrigation"]["gross_application_volume_l"])
print(trigger["irrigation"]["estimated_runtime_hours"])
```

في هذا المثال، TAW يساوي 90 مم، وRAW يساوي 45 مم، وفاصل الري التقديري 9 أيام. حجم إعادة الملء الإجمالي 5000 لتر، وزمن التشغيل 5 ساعات عند تدفق 1000 لتر/ساعة.

أدخل FC وWP ككسور حجمية، مثل 0.30 لا 30. استخدم عمق الجذور الفعال وقيمة p الملائمة للمحصول ومرحلة النمو. هذا تقدير تخطيطي يفترض تجانس التربة وإعادة الملء عند استنزاف RAW. لا يأخذ في الحسبان المطر أو الجزء المبتل تحت النقاطات أو الملوحة. راقب رطوبة التربة لتعديل موعد الري وكمية الماء.


## تحليل شبكة أنابيب متفرعة

تتوفر الدالة `analyze_branched_pipe_network` لتحليل شبكة شجرية ذات تفرعات متعددة، مع اختلاف أطوال الأنابيب وأقطارها ومناسيب العقد. أدخل الطلب المائي عند كل عقدة باللتر/ساعة. يحسب البرنامج التدفق في كل أنبوب بجمع طلبات جميع العقد الواقعة بعده، ثم يحسب فواقد Hazen-Williams والفواقد الموضعية وضغط كل عقدة.

```python
from irrigation.calculations import analyze_branched_pipe_network

network = analyze_branched_pipe_network(
    root_node_id="source",
    root_pressure_bar=2.5,
    nodes=[
        {"id": "source", "elevation_m": 0.0},
        {"id": "junction", "elevation_m": 1.0},
        {"id": "north", "elevation_m": 2.0, "demand_lph": 600.0},
        {"id": "south", "elevation_m": 0.0, "demand_lph": 400.0},
    ],
    pipes=[
        {
            "id": "main", "from_node": "source", "to_node": "junction",
            "length_m": 40.0, "diameter_m": 0.040,
            "local_loss_coefficient": 1.0,
        },
        {
            "id": "north_branch", "from_node": "junction", "to_node": "north",
            "length_m": 25.0, "diameter_m": 0.025,
        },
        {
            "id": "south_branch", "from_node": "junction", "to_node": "south",
            "length_m": 35.0, "diameter_m": 0.032,
        },
    ],
)

print(network["total_network_demand_lph"])
print(network["pipes"])
print(network["nodes"])
```

يجب أن تمثل الأنابيب شجرة متصلة تبدأ من عقدة المصدر. لكل عقدة، باستثناء المصدر، أنبوب تغذية واحد. يحدد اتجاه كل أنبوب اتجاه التدفق من العقدة الأم إلى العقدة التابعة. أدخل القطر الداخلي بالمتر، والمنسوب بالمتر، والطلب المحلي باللتر/ساعة. معامل الفقد الموضعي اختياري ويخص الأنبوب المحدد.

هذا الإصدار نموذج تدفق ثابت بطلبات معلومة. لا يحل الحلقات المغلقة أو التدفق المعتمد على ضغط النقاطات، ولا يحسب صمامات التحكم أو نقطة تشغيل المضخة. لا تستعمله بديلاً عن تحليل القطاعات أو منحنى المضخة. ستأتي لاحقاً مرحلة ربط شبكة الأنابيب المتفرعة بحساب المضخة والقطاعات ورأس التوزيع المشترك.

## الوحدات

- التدفق في بيانات المضخة ومنحنى النظام: متر مكعب في الثانية.
- التدفق داخل القطاع: لتر في الساعة.
- الضغط: bar.
- الارتفاع والفواقد: متر من عمود الماء.
- أقطار الأنابيب: متر، ويجب إدخال القطر الداخلي الفعلي.

## قراءة النتائج

- `sector_analysis`: التدفق الكلي، ضغوط مداخل الخطوط والنقاطات، ونسبة النقاطات ضمن مجال الضغط.
- `pump_system_analysis.system`: نقاط منحنى النظام وفواقد الأنبوب.
- `pump_system_analysis.pump_analysis.operating_point`: التدفق والارتفاع عند نقطة تشغيل المضخة.
- `pump_system_analysis.pump_analysis.power`: القدرة الهيدروليكية وقدرة عمود المضخة، والقدرة الكهربائية عند إدخال كفاءة المحرك.
- `npsh_analysis`: تقييم NPSHa وهامش السحب عند تمرير `suction_parameters`. عند إدخال `npsh_curve` ضمن بيانات المضخة، يستوفي البرنامج NPSHr عند تدفق التشغيل.
- `design_duty.operating_flow_matches_sector_design`: مقارنة تدفق نقطة التشغيل بتدفق القطاع التصميمي ضمن هامش تحدده أنت.

## حدود النموذج

1. يدعم تحليل القطاع أطوالاً مختلفة للخطوط الجانبية عبر `lateral_lengths_m`. لكنه يفترض بقاء عدد النقاطات والتدفق الاسمي وقطر الخطوط وتباعد مخارج المجمع متساوية. يدعم إدخال مناسيب مخارج المجمع ومناسيب النقاطات اختيارياً.
2. يمثل منحنى النظام الحالي أنبوب تغذية رئيسياً واحداً بقطر ثابت ومعامل فاقد موضعي إجمالي. لا يحلل بعد شبكة متعددة الفروع بأقطار وتدفقات مستقلة، ولا يحسب تفاعل الضغوط والتدفقات داخل رأس توزيع مشترك أو تشغيل قطاعات متزامنة.
3. أدخل منحنى المضخة وكفاءة المضخة من بيانات الشركة المصنّعة.
4. أدخل مجال ضغط النقاطة من بيانات المنتج. المجال الافتراضي 1 إلى 4 bar ليس مواصفة عامة.
5. أدخل مناسيب مخارج المجمع في `lateral_takeoff_elevations_m` ومناسيب النقاطات في `emitter_elevations_m`. القيم موجبة عند الصعود، وتقاس كل مجموعة نسبةً إلى مدخلها. أدخل فرق المنسوب بين مصدر الماء ومدخل القطاع ضمن `static_elevation_difference_m`. أضف فواقد المرشح والصمامات والعدادات وخط السحب أيضاً.
6. لا تعتمد النتائج للتنفيذ قبل مراجعة الموقع وبيانات المعدات والتحقق الميداني.
7. لا يمثل اختلاف أطوال الخطوط دعماً كاملاً لشبكة غير منتظمة. لا يزال النموذج يفترض تساوي عدد النقاطات والتدفق الاسمي وقطر الخطوط الجانبية.
8. تطوير تحليل الشبكات المتفرعة ورؤوس التوزيع المشتركة خطوة لاحقة، ويجب أن يعتمد على موازنة التدفق وفواقد كل مقطع ومنسوب كل عقدة، لا على جمع فواقد الأنابيب بصورة مستقلة.

## تشغيل الاختبارات

```bash
python -m pytest irrigation/tests -v
```

## التشغيل من سطر الأوامر

يوفر المشروع واجهة JSON لتشغيل التحليل دون كتابة برنامج Python:

```bash
python -m irrigation design examples/drip_irrigation_design.json --output report.json
```

يمكن تمرير البيانات عبر الإدخال القياسي أيضاً:

```bash
cat examples/drip_irrigation_design.json | python -m irrigation design -
```

الملف الموجود في `examples/drip_irrigation_design.json` مثال تعليمي ببيانات افتراضية، ويتضمن منحنى NPSHr ومعطيات السحب لتشغيل تقييم NPSH من الواجهة. مرّر `npsh_curve` داخل `pump_data` و`suction_parameters` في ملف JSON عند توفر بيانات الشركة المصنعة وقياسات الموقع. استبدل جميع القيم الافتراضية ببيانات المعدات والموقع قبل أي استخدام هندسي.


## تقدير الغسيل للحد من تراكم الأملاح في الري بالتنقيط

```python
from irrigation.calculations import calculate_drip_leaching_requirement

leaching = calculate_drip_leaching_requirement(
    irrigation_water_ec_ds_m=1.2,
    crop_max_soil_ec_ds_m=3.0,
    net_irrigation_depth_mm=5.0,
    irrigated_area_m2=100.0,
    application_efficiency_percent=90.0,
    sector_flow_lph=1000.0,
)

print(leaching["leaching"]["required_leaching_percent"])
print(leaching["leaching"]["additional_net_leaching_depth_mm"])
print(leaching["application"]["gross_application_volume_l"])
print(leaching["application"]["estimated_runtime_hours"])
```

تستخدم الدالة معادلة الري بالتنقيط عالي التواتر: LR = ECw ÷ (2 × ECe_max). في المثال، ECw يساوي 1.2 dS/m وECe_max يساوي 3 dS/m، فتكون نسبة الغسيل التقديرية 20%. يرتفع عمق الاحتياج الصافي من 5 إلى 6.25 مم قبل تصحيح كفاءة التطبيق. أدخل ملوحة الماء من تحليل مخبري، واختر ECe_max وفق المحصول ومستوى الإنتاج المقبول.

هذا تقدير أولي. يشترط صرف فعال لإخراج الأملاح من منطقة الجذور. لا تضف ماء الغسيل إلى برنامج الري دون فحص الصرف وملوحة التربة وماء الري. لا تستخدم هذه المعادلة المخصصة للري بالتنقيط لحساب الغسيل بالري السطحي.


## حساب احتياجات غسل خطوط التنقيط

```python
from irrigation.calculations import calculate_dripline_flushing_requirement

flushing = calculate_dripline_flushing_requirement(
    internal_diameter_m=0.016,
    lateral_length_m=50.0,
    flushing_velocity_m_s=0.3,
    number_of_laterals=10,
    pipe_volume_exchanges=2.0,
)

print(flushing["per_lateral"])
print(flushing["all_laterals"])
```

أدخل القطر الداخلي الفعلي للخط، وطوله، وسرعة الغسل التي تحددها وفق تعليمات الشركة المصنعة. يحدد `pipe_volume_exchanges` عدد مرات تبديل حجم الماء الداخلي للأنبوب. تعرض النتيجة التدفق والحجم والزمن لكل خط، والحجم والتدفق اللازمين لغسل جميع الخطوط بالتزامن، أو زمن غسلها بالتتابع. القيم في المثال توضيحية وليست توصية تشغيلية. لا يشمل الحساب غسل المجمع أو المرشح أو الأنبوب الرئيسي، ولا يحسب ضغط المصدر أو قدرة الشبكة على توفير التدفق المطلوب.


### فحص قدرة مصدر الماء على غسل الخطوط

أضف التدفق المتاح المقاس أو المؤكد من المصدر إلى استدعاء الدالة:

```python
flushing = calculate_dripline_flushing_requirement(
    internal_diameter_m=0.016,
    lateral_length_m=50.0,
    flushing_velocity_m_s=0.3,
    number_of_laterals=10,
    pipe_volume_exchanges=2.0,
    available_flow_lph=3000.0,
)

print(flushing["source_capacity_assessment"])
```

تعرض النتيجة عدد الخطوط التي يمكن غسلها بالتزامن وعدد الدفعات والزمن التقديري. هذا فحص للتدفق فقط. تحقق ميدانياً من الضغط عند الخطوط النشطة ومن تعليمات الشركة المصنعة.


## تقدير عدد وحدات الترشيح

```python
from irrigation.calculations import calculate_filter_capacity_requirement

filters = calculate_filter_capacity_requirement(
    design_flow_lph=2500.0,
    rated_filter_flow_lph=1000.0,
    safety_factor=1.2,
)

print(filters["recommended_number_of_filters"])
print(filters["flow_per_filter_lph"])
print(filters["total_rated_capacity_lph"])
```

في المثال، السعة التصميمية المطلوبة 3000 لتر/ساعة. لذلك يقترح الحساب ثلاث وحدات متطابقة بالتوازي، بسعة اسمية إجمالية 3000 لتر/ساعة. يجب أن تكون سعة 1000 لتر/ساعة مأخوذة من ورقة الشركة المصنعة عند درجة الترشيح المطلوبة ونوعية المياه المعنية. معامل الأمان 1.2 مثال إدخال وليس توصية عامة. لا يحسب هذا التقدير فقد الضغط أو متطلبات الغسيل العكسي.

## حساب فقد الضغط في سلسلة الترشيح

```python
from irrigation.calculations import calculate_filtration_train_head_loss

losses = calculate_filtration_train_head_loss(
    flow_lph=2500.0,
    components=[
        {
            "name": "مرشح رملي",
            "rated_flow_lph": 3000.0,
            "reference_head_loss_m": 2.0,
            "exponent": 2.0,
        },
        {
            "name": "مرشح شبكي",
            "rated_flow_lph": 3000.0,
            "reference_head_loss_m": 1.0,
            "exponent": 2.0,
        },
    ],
)

print(losses["total_head_loss_m"])
print(losses["total_pressure_loss_bar"])
```

القيم في المثال توضيحية فقط. استبدل التدفق المرجعي وفقد الضغط والأس ببيانات الشركة المصنعة لكل وحدة. تجمع الدالة فواقد المعدات المتصلة على التوالي، ولا تحسب فواقد الغسيل العكسي أو حالة الانسداد.



## حساب NPSH المتاح للمضخة

```python
from irrigation.calculations import calculate_npsh_available

npsh = calculate_npsh_available(
    atmospheric_pressure_bar=1.01325,
    vapor_pressure_bar=0.02339,
    static_suction_head_m=1.5,
    suction_losses_m=0.8,
    required_npsh_m=3.0,
)

print(npsh["available_npsh_m"])
print(npsh["npsh_margin_m"])
print(npsh["meets_npsh_requirement"])
```

الضغوط في المثال مطلقة وبوحدة bar. القيم توضيحية وليست بيانات موقع. استخدم الضغط الجوي المحلي، وضغط بخار الماء عند درجة حرارة التشغيل، وفواقد خط السحب المحسوبة. تكون قيمة الارتفاع الساكن موجبة عندما يقع سطح الماء أعلى محور المضخة، وسالبة عندما تسحب المضخة من مستوى أدنى. أدخل NPSHr من منحنى الشركة المصنعة عند تدفق التشغيل. لا تعتمد هامشاً عاماً ثابتاً.

## إدراج فحص NPSH ضمن تصميم القطاعات

تدعم الدالتان `design_drip_irrigation_system` و`design_irrigation_sectors` إدخال `suction_parameters` اختيارياً. عند تمرير هذه البيانات، تضيف النتيجة `npsh_analysis` التي تعرض NPSHa وهامش NPSH ونتيجة المقارنة مع NPSHr:

```python
suction_parameters = {
    "atmospheric_pressure_bar": 1.01325,
    "vapor_pressure_bar": 0.02339,
    "static_suction_head_m": -1.5,
    "suction_losses_m": 0.8,
    "required_npsh_m": 2.5,
}

result = design_drip_irrigation_system(
    sector_parameters=sector_parameters,
    upstream_system_parameters=upstream_parameters,
    pump_data=pump_data,
    pressure_range=pressure_range,
    motor_efficiency_percent=80.0,
    suction_parameters=suction_parameters,
)

print(result["npsh_analysis"]["available_npsh_m"])
print(result["npsh_analysis"]["npsh_margin_m"])
print(result["npsh_analysis"]["meets_npsh_requirement"])
```

أدخل الضغط الجوي وضغط البخار كضغطين مطلقين. قيمة NPSHr يجب أن تأتي من منحنى الشركة المصنعة عند تدفق نقطة تشغيل المضخة. في تحليل القطاعات المتعددة، يطبق البرنامج بيانات السحب نفسها على تحليل كل قطاع. لا يستنتج البرنامج NPSHr من منحنى المضخة ولا يحسب تغير فواقد السحب مع التدفق، لذا أدخل فواقد مناسبة لكل حالة تشغيل أو نفّذ تحليلاً منفصلاً عند اختلاف ظروف السحب.


## تشغيل تقدير غسل الخطوط من CLI

أنشئ ملف JSON مثل:

```json
{
  "internal_diameter_m": 0.016,
  "lateral_length_m": 50,
  "flushing_velocity_m_s": 0.3,
  "number_of_laterals": 10,
  "pipe_volume_exchanges": 2,
  "available_flow_lph": 3000
}
```

ثم شغّل:

```bash
python -m irrigation flush flushing.json --output flushing-report.json
```

الحقول والوحدات هي نفسها المستخدمة في الدالة البرمجية. التدفق المتاح اختياري. سرعة الغسل وعدد مرات تبديل حجم الأنبوب يحددهما المصمم وفق بيانات الشركة المصنعة.


## تشغيل حساب الاحتياجات المائية للمحاصيل من CLI

أنشئ ملفاً باسم `crops.json`:

```json
{
  "crops": [
    {"name": "أشجار", "kc": 0.8, "area_m2": 100.0},
    {"name": "خضروات", "kc": 1.2, "area_m2": 50.0}
  ],
  "et0_mm_day": 5.0,
  "application_efficiency_percent": 80.0
}
```

شغّل الحساب:

```bash
python -m irrigation crop-water crops.json --output crop-water-report.json
```

أو مرّر البيانات عبر الإدخال القياسي:

```bash
cat crops.json | python -m irrigation crop-water -
```

يعرض التقرير الاحتياج الصافي والإجمالي اليومي لكل محصول ومجموع المياه بالمتر المكعب واللتر. أدخل قيمة ET₀ للموقع وKc الموافق لمرحلة نمو كل محصول. لا يخصم الحساب المطر ولا يضيف الغسيل أو تصحيحات الملوحة.


## حساب فقد الضغط في سلسلة الترشيح من CLI

أنشئ ملف JSON باسم `filter-train.json`:

```json
{
  "flow_lph": 2000,
  "components": [
    {
      "name": "مرشح شبكي",
      "rated_flow_lph": 3000,
      "reference_head_loss_m": 1.5,
      "exponent": 2.0
    },
    {
      "name": "مرشح رملي",
      "rated_flow_lph": 3000,
      "reference_head_loss_m": 2.0,
      "exponent": 2.0
    }
  ]
}
```

شغّل الأمر:

```bash
python -m irrigation filter-loss filter-train.json --output filter-loss-report.json
```

تحسب النتيجة فقد الضغط لكل مكوّن ومجموع الفواقد بوحدة متر عمود ماء وbar. يفترض الحساب مرور التدفق نفسه عبر جميع المكونات المتصلة على التوالي. أدخل التدفق المرجعي وفقد الضغط المرجعي والأس من منحنيات الشركات المصنعة. لا تجمع الفواقد مرة ثانية إذا كانت مدرجة مسبقاً ضمن فواقد خط التغذية.


## إنشاء برنامج الري اليومي حسب المحاصيل والقطاعات من CLI

يتطلب الأمر تقرير تصميم قطاعات ناتجاً عن `design_irrigation_sectors`، ثم يربط كل قطاع بمحاصيله ومساحاتها ومعاملات Kc.

أنشئ ملف JSON باسم `crop-plan.json`:

```json
{
  "sector_design": {
    "sectors": [
      {
        "name": "trees",
        "analysis": {
          "design_duty": {
            "sector_design_flow_lph": 1200
          }
        }
      }
    ]
  },
  "crops_by_sector": {
    "trees": [
      {"name": "fruit trees", "kc": 0.8, "area_m2": 100.0}
    ]
  },
  "et0_mm_day": 5.0,
  "application_efficiency_percent": 80.0,
  "available_runtime_hours_per_day": 8.0
}
```

شغّل الأمر:

```bash
python -m irrigation crop-plan crop-plan.json --output daily-plan.json
```

يحسب الأمر الاحتياج المائي الإجمالي لكل قطاع، ثم يحوله إلى مدة تشغيل وفق تدفق التصميم. يعرض التقرير مجموع المياه، وأزمنة القطاعات، وما إذا كان البرنامج يتناسب مع ساعات التشغيل اليومية المتاحة. يجب أن تطابق أسماء القطاعات في `crops_by_sector` أسماء القطاعات في تقرير التصميم. استخدم تقريراً كاملاً ناتجاً عن `design_irrigation_sectors` عند التشغيل الفعلي. المثال أعلاه يوضح بنية البيانات فقط.


## مقارنة أقطار الأنبوب الرئيسي واتخاذ القرار

يوفر الأمر `pipe-decision` تحليلاً متكاملاً لبدائل قطر الأنبوب. يجمع بين نقطة تشغيل المضخة، سرعة الماء، كلفة الشراء والطاقة، كلفة دورة الحياة، وفحص ضغط الأنبوب عند توفير مواصفات الشركة المصنعة.

أنشئ ملف `pipe-decision.json` وفق الهيكل التالي، مع إدخال بيانات المضخة ومنحنياتها الفعلية:

```json
{
  "pump_data": {
    "manufacturer": "Example",
    "model": "Pump model",
    "pump_curve": [[0.0001, 25.0], [0.0005, 19.0], [0.001, 12.0]],
    "efficiency_curve": [[0.0001, 30.0], [0.0005, 45.0], [0.001, 40.0]]
  },
  "system_curve_parameters": {
    "static_elevation_difference_m": 3.0,
    "required_sector_inlet_pressure_bar": 1.5,
    "upstream_pipe_length_m": 100.0,
    "hazen_williams_c": 150,
    "local_loss_coefficient": 2.0,
    "flow_rates_m3_s": [0.0001, 0.0005, 0.001]
  },
  "pipe_diameters_m": [0.032, 0.04, 0.05],
  "pipe_costs_tnd_per_m": [
    {"diameter_m": 0.032, "cost_tnd_per_m": 2.0},
    {"diameter_m": 0.04, "cost_tnd_per_m": 3.0},
    {"diameter_m": 0.05, "cost_tnd_per_m": 4.5}
  ],
  "electricity_cost_tnd_per_kwh": 0.2,
  "operating_hours_per_day": 4.0,
  "operating_days_per_year": 300,
  "analysis_period_years": 10,
  "motor_efficiency_percent": 80.0,
  "discount_rate_percent": 5.0
}
```

شغّل التحليل:

```bash
python -m irrigation pipe-decision pipe-decision.json --output pipe-decision-report.json
```

يمكن إضافة تكاليف التركيب والصيانة، تصاعد سعر الكهرباء، الاستبدال، والقيمة المتبقية. كما يدعم الأمر `sensitivity_cases` لتحليل أثر تغير الافتراضات. عند توفير `pipe_specifications`، يجب أن تشمل كل قطر مرشح بيانات القطر الخارجي وسماكة الجدار ومادة الأنبوب وضغطه الاسمي وضغط التصميم. دون مواصفات الشركة المصنعة، لا يصدر التحليل توصية نهائية إلا عند تفعيل `allow_unverified_pipe_specifications` صراحةً.

تعتمد التوصية على أقل كلفة حالية لدورة الحياة بين الأقطار التي تجتاز حدود السرعة وفحوص الضغط المطلوبة. أدخل أسعار الأنابيب والتعرفة الكهربائية وساعات التشغيل وبيانات المضخة الفعلية. المثال توضيحي وليس توصية شراء.


## إنشاء تقرير فني لاختيار قطر الأنبوب

بعد تشغيل `pipe-decision` وحفظ نتيجة التحليل في ملف JSON، أنشئ تقريراً فنياً بصيغتي Markdown وJSON:

```bash
python -m irrigation pipe-report pipe-decision-report.json --output pipe-technical-report.json
```

يحتوي التقرير على:
- القطر الموصى به وحالة التوصية.
- مقارنة البدائل من حيث نقطة تشغيل المضخة والتدفق وHMT والقدرة.
- تقييم سرعة الماء وضغط الأنبوب.
- كلفة الشراء والطاقة وكلفة دورة الحياة.
- فترة استرداد فرق سعر الأقطار.
- نتائج تحليل الحساسية والبيانات التي تحتاج إلى تحقق.

يُحفظ نص التقرير Markdown داخل الحقل `markdown`، والبيانات المنظمة داخل الحقلين `json` وحقول التقرير الأخرى.
## أوامر إضافية عبر سطر الأوامر

أصبحت حسابات مخزون ماء التربة والغسيل والمرشحات متاحة مباشرة عبر CLI. يقبل كل أمر ملف JSON أو الإدخال القياسي، ويصدر النتيجة بصيغة JSON.

### فاصل الري ومخزون ماء التربة

```bash
python -m irrigation soil-water soil-water.json --output soil-water-result.json
```

حقول الإدخال المطلوبة:

```json
{
  "field_capacity_vwc": 0.30,
  "wilting_point_vwc": 0.15,
  "root_depth_m": 0.60,
  "depletion_fraction": 0.50,
  "crop_et_mm_day": 5.0,
  "irrigated_area_m2": 100.0,
  "application_efficiency_percent": 90.0,
  "sector_flow_lph": 1000.0
}
```

### احتياجات غسل الأملاح

```bash
python -m irrigation leaching leaching.json --output leaching-result.json
```

الحقول المطلوبة: `irrigation_water_ec_ds_m`، `crop_max_soil_ec_ds_m`، `net_irrigation_depth_mm`، `irrigated_area_m2`، `application_efficiency_percent`، `sector_flow_lph`.

### عدد وحدات الترشيح المتوازية

```bash
python -m irrigation filter-capacity filters.json --output filter-capacity-result.json
```

مثال ملف الإدخال:

```json
{
  "design_flow_lph": 3000,
  "rated_filter_flow_lph": 2000,
  "safety_factor": 1.2
}
```

تعرض النتيجة عدد المرشحات المقترح، والتدفق على كل مرشح، والسعة الاحتياطية. يجب أن تطابق السعة الاسمية درجة الترشيح وجودة الماء وشروط الشركة المصنعة.

## حساب ET0 وتصميم القطاعات والجدولة اليومية

### حساب البخر المرجعي ET0

يحسب الأمر `et0` قيمة ET0 اليومية بطريقة FAO-56 Penman-Monteith. أدخل قياسات الطقس الفعلية، ولا تستخدم سرعة الرياح قبل تعديلها إلى ارتفاع مترين.

```bash
python -m irrigation et0 weather.json --output et0-result.json
```

مثال للمدخلات:

```json
{
  "tmin_c": 18,
  "tmax_c": 32,
  "wind_speed_2m_m_s": 2.0,
  "solar_radiation_mj_m2_day": 22.0,
  "elevation_m": 10,
  "latitude_degrees": 33.78,
  "day_of_year": 180,
  "relative_humidity_min_percent": 35,
  "relative_humidity_max_percent": 75
}
```

### تصميم عدة قطاعات

يحلل الأمر `sector-design` القطاعات بصورة مستقلة ومتتابعة، مع استعمال بيانات المضخة وخط التغذية نفسها. يحتوي كل عنصر في `sectors` على `name` و`sector_parameters`. أضف كذلك `upstream_system_parameters` و`pump_data` و`pressure_range`.

```bash
python -m irrigation sector-design sectors.json --output sector-design-result.json
```

يدعم الملف أيضاً الحقول الاختيارية `pump_efficiency_percent` و`motor_efficiency_percent` و`flow_match_tolerance_percent` و`suction_parameters`. لا يمثل التحليل تشغيل القطاعات بالتزامن.

### إعداد برنامج التشغيل اليومي

بعد حفظ نتيجة تصميم القطاعات، مررها ضمن حقل `sector_design` في ملف الجدولة، ثم أضف حجم الماء اليومي المطلوب لكل قطاع باللتر.

```bash
python -m irrigation schedule schedule.json --output schedule-result.json
```

مثال:

```json
{
  "sector_design": {
    "sectors": [
      {"name": "trees", "analysis": {"design_duty": {"sector_design_flow_lph": 1200}}},
      {"name": "vegetables", "analysis": {"design_duty": {"sector_design_flow_lph": 800}}}
    ]
  },
  "daily_water_requirements_l": {"trees": 2400, "vegetables": 1200},
  "available_runtime_hours_per_day": 6
}
```

يعرض التقرير زمن تشغيل كل قطاع، وإجمالي زمن الري، والحجم اليومي، والوقت المتبقي. يعتمد الجدول على أحجام الماء التي تدخلها، ولا يحسب الاحتياجات الزراعية أو كفاءة التطبيق تلقائياً. لحساب احتياجات المحاصيل استعمل `crop-plan`.



## مسار موحد من بيانات الطقس إلى برنامج الري اليومي

يوفر الأمر `weather-plan` مساراً واحداً يربط حساب ET₀ بطريقة FAO-56 Penman-Monteith باحتياجات المحاصيل ثم بجدولة القطاعات حسب تدفق التصميم. أدخل بيانات الطقس اليومية، وتقرير تصميم القطاعات، والمحاصيل ومساحاتها ومعاملات Kc لكل قطاع.

مثال ملف `weather-plan.json`:

```json
{
  "sector_design": {
    "sectors": [
      {
        "name": "trees",
        "analysis": {
          "design_duty": {
            "sector_design_flow_lph": 1200
          }
        }
      }
    ]
  },
  "crops_by_sector": {
    "trees": [
      {"name": "fruit trees", "kc": 0.8, "area_m2": 100.0}
    ]
  },
  "weather_parameters": {
    "tmin_c": 18,
    "tmax_c": 32,
    "wind_speed_2m_m_s": 2.0,
    "solar_radiation_mj_m2_day": 22.0,
    "elevation_m": 10,
    "latitude_degrees": 33.78,
    "day_of_year": 180,
    "relative_humidity_min_percent": 35,
    "relative_humidity_max_percent": 75
  },
  "application_efficiency_percent": 90,
  "available_runtime_hours_per_day": 8
}
```

شغّل المسار:

```bash
python -m irrigation weather-plan weather-plan.json --output weather-plan-result.json
```

يحتوي التقرير على نتيجة ET₀ ومدخلات الطقس، والاحتياجات المائية الصافية والإجمالية لكل قطاع، وزمن تشغيل كل قطاع، وفحص توافق البرنامج مع ساعات التشغيل المتاحة. يقبل `weather_parameters` الحقول نفسها التي تقبلها دالة `calculate_fao56_et0`. يجب أن تكون سرعة الرياح على ارتفاع مترين، والإشعاع الشمسي قيمة يومية مقاسة أو موثوقة. أدخل تقرير تصميم القطاعات الكامل الناتج عن `sector-design` عند الاستخدام الفعلي. لا يجلب الأمر بيانات الطقس تلقائياً، ولا يخصم المطر أو يضيف احتياجات الغسيل والملوحة أو تغير مخزون ماء التربة.


## مثال جاهز لخطة رطوبة التربة والتقويم

يوجد ملف إدخال جاهز في `examples/soil_water_plan.json`. يوضح الملف بنية `sector_design` المطلوبة، ومدخلات التربة المستقلة لكل قطاع، وساعات التشغيل اليومية، وأفق التقويم.

```bash
python -m irrigation soil-water-plan examples/soil_water_plan.json --output soil_report.json
```

الملف يستخدم تدفقات تصميمية وبيانات تربة توضيحية. عند العمل على مشروع فعلي، استبدل قسم `sector_design` بنتيجة تصميم القطاعات الفعلية، مع الحفاظ على أسماء القطاعات نفسها في `soil_water_by_sector`. راجع وحدات القياس وخصائص التربة وعمق الجذور وETc وكفاءة التطبيق قبل اعتماد التقرير.


## سير العمل الكامل من التصميم إلى تقويم الري

يوفر الأمر `complete-plan` تنفيذاً متكاملاً في خطوة واحدة. أدخل بيانات تصميم القطاعات والهيدروليك والمضخة، ثم مدخلات التربة لكل قطاع. ينفذ البرنامج تصميم القطاعات أولاً، ويستخدم التدفقات الناتجة لحساب فواصل الري وأزمنة التشغيل، ثم يبني التقويم اليومي.

ملف الإدخال يتضمن الحقول التالية:
- `sectors`: أسماء القطاعات ومعلماتها الهيدروليكية.
- `upstream_system_parameters`: بيانات أنبوب التغذية ومنحنى النظام.
- `pump_data`: بيانات المضخة ومنحنياتها.
- `pressure_range`: مجال ضغط النقاطات.
- `soil_water_by_sector`: خصائص التربة والمحصول والمساحة لكل قطاع.
- `available_runtime_hours_per_day`: ساعات التشغيل اليومية المتاحة.
- `planning_horizon_days`: عدد أيام التقويم.

يتحقق نموذج الإدخال `CompletePlanInput` من بنية الملف قبل بدء الحسابات. يشترط أسماء قطاعات فريدة، ومدخلات تربة لكل قطاع مصمم، ويرفض أسماء القطاعات غير المعروفة داخل خرائط الحساسات أو المحاصيل. كما يتحقق من أن ساعات التشغيل قيمة موجبة محدودة، وأن أفق التخطيط عدد صحيح موجب، وأن هامش مطابقة التدفق غير سالب. تظل الوحدات الحسابية مسؤولة عن التحقق من المعاملات الهندسية والعلمية التفصيلية. لا تستبدل القيم المخبرية أو الميدانية المجهولة بأصفار.

التقرير الفني يعرض تفاصيل مياه التربة والطلب المعدل بالملوحة لكل قطاع، وملخص مقارنة الخطتين، وفحوص مطابقة الشبكة والمضخة عند توفرها. لا يعيد التقرير تنفيذ الحسابات ولا يحول التشخيصات المكانية أو العمقية إلى قرار ري تلقائي. يعرض التقرير ولوحة Complete Plan الحالة الهيدروليكية بصورة مستقلة عن نجاح تنفيذ الحسابات. تظهر علامة النجاح فقط عند اجتياز الفحوصات الهيدروليكية، وتظهر حالة الفشل برسالة خطأ، والتقييم الجزئي بتحذير واضح.

التشغيل:

```bash
python -m irrigation complete-plan examples/complete_irrigation_plan.json --output complete_report.json
```

يتضمن التقرير نتائج التصميم الهيدروليكي، وخطة رطوبة التربة، وتقويم الري. يمكن إضافة قسم اختياري `salinity_parameters` لحساب احتياج المحاصيل اليومي بعد الغسيل وفق ECw وعتبات ECe الخاصة بالمحاصيل. يحتوي هذا القسم على `crops_by_sector` و`et0_mm_day` و`irrigation_water_ec_ds_m`. عند استخدام `crop_specific_thresholds: true`، يختار النظام عتبة FAO لكل محصول، أو يقبل `target_ece_ds_m` موثقاً للمحاصيل غير المدرجة. في الوضع القديم، أدخل `crop_max_soil_ec_ds_m_by_sector` لكل قطاع.

يعرض التقرير `salinity_plan` وتقييماً مستقلاً باسم `decision_summary.salinity_irrigation_assessment` يوضح حجم الري بعد الغسيل وزمن التشغيل ومدى توافقه مع ساعات التشغيل اليومية. لا يغير هذا التحليل تقويم إعادة الملء المحسوب من رطوبة التربة، ولا يدمج حجمي الماء في مجموع واحد. قارن بين المسارين قبل اعتماد برنامج الري، وتحقق من الصرف وملوحة التربة ومياه الري ميدانياً. يمكن إضافة `water_quality_parameters` لتقييم ECw وSAR والكلوريد والبورون في التقرير نفسه. في `complete-plan` يعتمد النظام طريقة التنقيط افتراضياً، لذلك لا يطبق مصفوفة التداخل ECw-SAR أو حدود سمية الأيونات الخاصة بالري السطحي والرش على شبكة التنقيط. يعرض التحذيرات والبيانات الناقصة دون تحويل SAR إلى ESP أو استنتاج احتياج الغسيل منه. إذا أدخلت القسمين معاً، يجب أن تتطابق قيمة ECw في `water_quality_parameters.ecw_ds_m` مع `salinity_parameters.irrigation_water_ec_ds_m`. عند توفر تفاصيل القطاعات في الخطتين، يعرض التقرير `soil_water_salinity_reconciliation` مقارنة يومية لكل قطاع. يحسب متوسط خطة التربة بقسمة حجم إعادة الملء على فاصل الري، ثم يقارنه بالطلب اليومي بعد الغسيل. هذه مقارنة تشخيصية مستقلة، ولا تجمع الأحجام أو تغير التقويم. إذا غابت تفاصيل المقارنة، يصرح التقرير بعدم التقييم بدلاً من تخمين القيم.

يستخدم هذا المسار تحليل القطاعات بالتتابع، ولا يمثل تشغيل قطاعات متعددة في الوقت نفسه. راجع منحنيات المضخة ومواصفات النقاطات وأقطار الأنابيب وبيانات التربة الفعلية قبل اعتماد التصميم.


## تشغيل تحليل الشبكة المتفرعة من JSON

يمكن تشغيل تحليل الشبكة الشجرية مباشرة من سطر الأوامر دون كتابة برنامج Python:

```bash
python -m irrigation network examples/branched_network.json --output network_report.json
```

يحتوي ملف المثال على عقدة مصدر وفرعين، ويعرض التدفق في كل أنبوب والضغط عند كل عقدة وتقييم ضغط القطاعات. أدخل الطلب المائي عند العقد النهائية، والقطر الداخلي لكل أنبوب، وطوله، ومنسوب العقدة. يمكن تحديد الحد الأدنى لضغط العقد والحد الأقصى لسرعة الجريان، مع متطلبات ضغط مستقلة لمداخل القطاعات.

هذا الأمر يستخدم نموذج الشبكة الشجرية الحالي. لا يحلل الحلقات المغلقة أو التدفق المعتمد على ضغط النقاطات أو نقطة تشغيل المضخة. لا تخلط بين ضغط المصدر المدخل وضغط المضخة المطلوب، فربط الشبكة بمنحنى المضخة مرحلة هندسية مستقلة.


يعرض التقرير أيضاً `root_pressure_requirement` عند إدخال متطلبات ضغط القطاعات. يحدد الضغط اللازم عند مصدر الشبكة والقطاع الذي يحكم هذا الضغط، عند التدفق التصميمي المدخل. هذه القيمة ضغط قياسي عند جذر الشبكة، وليست HMT المضخة. أضف فواقد وارتفاع خط السحب وأي معدات قبل الجذر عند حساب HMT الكلية.

## ربط الشبكة المتفرعة بمنحنى المضخة

يضيف الأمر `network-pump` تحليلاً متكاملاً للشبكة الشجرية والمضخة. يعيد البرنامج حساب تدفق كل أنبوب وفواقد الضغط عند كل نقطة تدفق، مع الحفاظ على النسب التصميمية لطلبات العقد. ثم يحسب ضغط الجذر اللازم لتلبية ضغوط القطاعات، ويضيف الارتفاع وفواقد خط التغذية السابق للجذر، ويبني منحنى النظام ويحدد نقطة تشغيل المضخة.

شغّل المثال:

```bash
python -m irrigation network-pump examples/branched_network_pump.json --output network-pump-report.json
```

يتضمن `network_parameters` العقد والأنابيب والعقدة الجذرية ومتطلبات ضغط مداخل القطاعات. أدخل `flow_rates_m3_s` كنقاط متزايدة وموجبة، وبيانات منحنى المضخة الفعلية ضمن `pump_data`. تمثل `static_elevation_difference_m` فرق الارتفاع بين سطح الماء المرجعي عند المصدر وجذر الشبكة. تشمل بيانات الأنبوب العلوي والمعدات الفواقد الواقعة قبل الجذر فقط.

يحسب البرنامج التدفق عند كل نقطة بتغيير طلبات العقد كلها بنسبة واحدة، مع الحفاظ على توزيع الطلب التصميمي. لذلك لا يمثل تشغيل قطاعات مستقلة بالتزامن أو تغيير نسب التدفق بينها. كما لا يحل التدفق المعتمد على ضغط النقاطات أو الشبكات الحلقية أو تحكم الصمامات.

قيمة `reference_root_pressure_bar` اختيارية، وتستخدم كضغط مرجعي عددي لحساب فرق الضغط المطلوب عند الجذر. ليست ضغط المضخة ولا تدخل مباشرة ضمن HMT. لا تكرر إدخال الأنابيب أو المرشحات الواقعة داخل الشبكة ضمن فواقد خط التغذية العلوي.

### مراجعة الضغوط والسرعات عند نقطة تشغيل المضخة

يعرض تقرير `network-pump` أيضاً الحقل `operating_point_hydraulics`. يحتوي على تحليل الشبكة عند تدفق نقطة التشغيل المستوفاة، بما في ذلك تدفق كل أنبوب، والسرعة، والضغط عند العقد، وضغط الجذر المطلوب، وفواقد خط التغذية العلوي. يحسب البرنامج ضغط الجذر المتاح من ارتفاع المضخة بعد طرح فرق الارتفاع وفواقد خط التغذية والمرشحات الواقعة قبله. ثم يعيد تحليل ضغوط العقد ومطابقة مداخل القطاعات بهذا الضغط المتاح، لا بضغط المرجع العددي.

قارن بين `recalculated_system_head_m` و`interpolated_system_head_m`. يعرض `curve_interpolation_residual_m` الفرق بين إعادة الحساب الهيدروليكي عند تدفق التشغيل وبين قيمة منحنى النظام المستوفاة خطياً. نقطة التشغيل تظل محسوبة من المنحنيات الخطية المدخلة. إذا كان الفرق كبيراً بالنسبة لدقة التصميم المطلوبة، أضف نقاط تدفق أكثر حول نقطة التقاطع وأعد التحليل. لا يمثل هذا الفحص حلاً تكرارياً جديداً لنقطة التشغيل.

### ملخص مطابقة نقطة تشغيل المضخة

راجع الحقل `operating_point_assessment` في تقرير `network-pump`. يعرض حالة كل فحص:

- `passed`: تحقق الشرط المدخل.
- `failed`: لم يتحقق الشرط.
- `not_assessed`: لم تدخل بيانات كافية لإجراء الفحص.

تشمل الفحوص ضغط العقدة الأدنى، وسرعة الأنابيب القصوى، وضغط مداخل القطاعات، وقدرة المحرك الاسمية. تعني `partially_assessed` أن بعض الفحوص لم تتوفر لها حدود أو بيانات. لا تعتبر `passed` شهادة أداء ميداني، ولا تغني عن فحص NPSH أو مطابقة المضخة لظروف التركيب.


### فحص NPSH عند نقطة تشغيل المضخة

يدعم الأمر `network-pump` الآن فحص NPSH عند تدفق التشغيل. أضف `suction_parameters` إلى ملف JSON، وأضف منحنى NPSHr إلى `pump_data.npsh_curve` وفق بيانات الشركة المصنعة:

```json
{
  "pump_data": {
    "pump_curve": [[0.0005, 30], [0.0015, 10]],
    "efficiency_curve": [[0.0005, 45], [0.0015, 60]],
    "npsh_curve": [[0.0005, 3.0], [0.0015, 5.0]]
  },
  "suction_parameters": {
    "atmospheric_pressure_bar": 1.01325,
    "vapor_pressure_bar": 0.02339,
    "static_suction_head_m": 2.0,
    "suction_losses_m": 0.5
  }
}
```

الضغطان الجوي والبخاري مطلقان. القيمة الموجبة لـ `static_suction_head_m` تعني أن سطح الماء أعلى من محور المضخة، والسالبة تعني سحباً منسوبياً. أدخل فواقد خط السحب حتى مدخل المضخة. يستوفي البرنامج NPSHr من منحنى المصنع عند تدفق التشغيل، ويرفض الاستقراء خارج مجال المنحنى.

راجع `npsh_analysis` و`operating_point_assessment.checks.npsh_adequacy`. إذا غابت بيانات السحب أو منحنى NPSHr، يظهر الفحص `not_assessed`. لا يفرض البرنامج هامش أمان عاماً، ولا يغني الحساب عن شروط الشركة المصنعة أو التحقق من ظروف التركيب الفعلية.


### ربط complete-plan بتحليل الشبكة المتفرعة والمضخة

يدعم `complete-plan` قسماً اختيارياً باسم `network_pump_parameters` لربط منحنى المضخة بشبكة متفرعة متعددة القطاعات. أضف داخله مدخلات `network-pump` نفسها، مثل `network_parameters` و`flow_rates_m3_s` وظروف خط التغذية. يأخذ المحرك بيانات المضخة والكفاءات وبيانات السحب من الحقول العليا في `complete-plan`، ويرفض النسخ المختلفة داخل القسم الاختياري.

عند وجود قطاع واحد، يختاره المحرك تلقائياً. عند وجود عدة قطاعات، لديك مساران:
- لتقييم جميع القطاعات معاً، اترك `sector_name` محذوفاً، وأضف في `sector_pressure_requirements` متطلب ضغط لكل قطاع بالاسم المطابق تماماً لاسم القطاع في التصميم. اربط كل متطلب بـ `node_id` الخاص بنقطة تغذية القطاع. يجب أن تمثل طلبات العقد التدفقات التصميمية المتزامنة للقطاعات، وأن يساوي مجموعها الطلب الكلي للشبكة.
- لتقييم قطاع واحد فقط، أدخل `sector_name`. يعرض المحرك القطاع المختار ويميز بقية القطاعات بحالة `not_assessed`. لا تعتبر التقييم الجزئي اعتماداً كاملاً للشبكة.

ينشئ المحرك `sector_design_flow_assessments` لكل قطاع، ويعيد حساب هيدروليك القطاع عند ضغط المدخل المتاح فعلياً. يقارن تدفق القطاع المحسوب عند هذا الضغط بتدفق فرعه في الشبكة، ويفحص ضغوط النقاطات الفعلية مقابل الحدين الأدنى والأقصى. يعرض كذلك ضغط المدخل التصميمي والضغط المتاح وهامش الضغط. فشل قطاع واحد يجعل التقييم الإجمالي `failed`. نقص بيانات قطاع يجعل التقييم غير مكتمل ولا يسمح بحالة نجاح شاملة. كما يفحص المحرك حدود التدفق والقدرة وNPSH ضمن تقييم نقطة التشغيل. مثال هيكلي:

```json
{
  "network_pump_parameters": {
    "network_parameters": {
      "nodes": [],
      "pipes": [],
      "root_node_id": "source",
      "sector_pressure_requirements": []
    },
    "flow_rates_m3_s": [0.0002, 0.0004, 0.0006],
    "pump_data": {
      "pump_curve": [[0.0002, 30], [0.0006, 18]],
      "npsh_curve": [[0.0002, 2.5], [0.0006, 4.0]]
    },
    "static_elevation_difference_m": 3.0,
    "upstream_pipe_length_m": 25.0,
    "upstream_pipe_diameter_m": 0.04,
    "suction_parameters": {
      "atmospheric_pressure_bar": 1.01325,
      "vapor_pressure_bar": 0.02339,
      "static_suction_head_m": 2.0,
      "suction_losses_m": 0.5
    }
  }
}
```

املأ العقد والأنابيب ومتطلبات ضغط القطاعات ببيانات الشبكة الفعلية. لا تستخدم القيم الهيكلية الفارغة أعلاه كتصميم. يعرض التقرير `network_pump_analysis` كاملاً، ويضيف إلى `decision_summary.network_pump_assessment` حالة الفحوص ونقطة التشغيل ونتيجة NPSH. عند حذف القسم الاختياري، يستمر complete-plan في مساره السابق وتكون `network_pump_analysis` مساوية لـ `null`.

يبقى تحليل قطاعات الري المستقلة وتحليل الشبكة المتفرعة مسارين هيدروليكيين مختلفين. لا يدمج البرنامج طلبات القطاعات تلقائياً في عقد الشبكة. يجب إدخال نموذج الشبكة وتوزيع الطلبات بصورة متسقة مع تصميم القطاعات.


### التقييم المكاني لقراءات حساسات منطقة الجذور

تتيح الدالة `assess_spatial_root_zone_sensor_distribution` مقارنة كل حجم تربة تمثله قراءة حساس مع السعة الحقلية FC ونقطة الذبول WP. تعرض المناطق الرطبة والجافة والمتوسط الموزون وتحدد الحاجة إلى مراجعة مكانية. النتيجة تشخيصية فقط ولا تصدر قرار ري. لا تستخدم متوسط منطقة البلل داخل جدول ري محسوب على كامل مساحة القطاع قبل التحقق من العلاقة بين نسبة البلل وامتصاص الجذور والتوازن المائي على مساحة الحقل. حدد أحجام التربة التي تمثلها الحساسات ميدانياً، فالتباعد بينها وحده لا يحدد تلك الأحجام.


### تقدير نسبة البلل حول النقاطات المنفردة

استخدم `calculate_isolated_emitter_bulb_wetted_fraction` عندما تبقى البصيلات المبتلة حول النقاطات منفصلة عند عمق الجذور النشطة. أدخل عرض البصيلة عمودياً على الصف، وطولها بمحاذاة الصف، وتباعد النقاطات، وتباعد الصفوف. تحسب الدالة مساحة إهليلجية تقريبية وتقسمها على المساحة الأرضية التي تمثلها النقاطة. ترفض الأبعاد التي تتجاوز تباعد شبكة النقاطات، لأن البصيلات المتداخلة تتطلب قياس المساحة المبتلة المشتركة بدلاً من جمع مساحات منفصلة. استخدم دالة الشرائط المبتلة عند اتصال مناطق البلل. يجب قياس الأبعاد ميدانياً عند عمق ممثل للجذور النشطة.


## تشخيص مساحة البلل وحجم منطقة الجذور

تربط الدالة `assess_drip_wetted_root_zone` نسبة البلل بمساحة الحقل الممثلة، وتستقبل حجم منطقة الجذور المبتلة بصورة مستقلة مع أحجام التربة التي تمثلها الحساسات. مثال:

```python
from irrigation.calculations import assess_drip_wetted_root_zone

result = assess_drip_wetted_root_zone(
    total_represented_field_area_m2=100.0,
    wetted_fraction=0.30,
    effective_wetted_root_zone_volume_m3=12.0,
    sensor_readings=[
        {"position": "near_emitter", "measured_vwc": 0.24, "represented_volume_m3": 6.0},
        {"position": "outer_wetted_zone", "measured_vwc": 0.18, "represented_volume_m3": 6.0},
    ],
    field_capacity_vwc=0.28,
    wilting_point_vwc=0.12,
)

print(result["geometry"]["estimated_wetted_ground_area_m2"])
print(result["geometry"]["implied_mean_wetted_root_zone_depth_m"])
print(result["spatial_sensor_assessment"]["spatial_review_required"])
```

يجب تقدير `effective_wetted_root_zone_volume_m3` من هندسة منطقة الجذور الفعلية بصورة مستقلة. يجب أن يساوي مجموع `represented_volume_m3` لأحجام الحساسات هذا الحجم. لا تستنتج الأحجام من تباعد الحساسات وحده. العمق الضمني مؤشر مراجعة هندسية، وليس قياساً لعمق جبهة البلل. النتيجة تشخيصية ولا تطبق نسبة البلل على ETc أو TAW ولا تصدر قرار ري.


## ربط تشخيص البلل المكاني بأمر complete-plan

يدعم ملف `complete-plan` قسماً اختيارياً باسم `drip_wetted_root_zone_parameters`. مرّر إليه مساحة الأرض الممثلة، ونسبة البلل المقاسة، وحجم منطقة الجذور المبتلة المحدد بصورة مستقلة، وقراءات الحساسات مع أحجام التربة التي تمثلها، وقيم FC وWP. يعرض التقرير `drip_wetted_root_zone_assessment` وملخصاً في `decision_summary`. لا يغيّر هذا القسم خطة التربة أو تقويم الري، ولا يضرب ETc أو TAW في نسبة البلل، ولا يصدر قرار ري. يجب أن يساوي مجموع أحجام الحساسات حجم منطقة الجذور الفعال المدخل.


## التحقق الحقلي من تجانس تصريف النقاطات في Complete Plan

أدخل قياسات الجمع الفعلية ضمن الحقل `emitter_flow_measurements_by_sector`. يحتوي كل قياس على:

- `collected_volume_ml`: حجم الماء المجمع بالملليلتر.
- `collection_duration_minutes`: مدة الجمع بالدقائق.
- `position`: موضع العينة، `head` أو `middle` أو `tail`.
- `lateral_id`: معرف الخط الجانبي، وهو اختياري، لكن يجب إدخاله لكل العينات أو حذفه منها جميعاً.

يشترط النظام أربع عينات على الأقل لكل قطاع. ويجب أن تغطي مجموعة العينات مجتمعة بداية الخط ووسطه ونهايته. عند استعمال معرفات الخطوط الجانبية، تميز المعرفات الخطوط التي أخذت منها العينات، ولا يشترط أخذ المواضع الثلاثة من كل خط منفرداً.

يحول حجم الماء ومدة الجمع إلى تصريف باللتر/ساعة وفق المعادلة:

`التصريف (لتر/ساعة) = الحجم (مل) × 0.06 ÷ مدة الجمع (دقيقة)`

يحسب النظام DU للربع الأدنى ومعامل الاختلاف CV من التصريفات المقاسة. ولا يخلط هذه النتائج مع تقديرات النموذج الهيدروليكي.

لا تظهر حالة التحقق الحقلي `completed` إلا عند تطابق عدد العينات مع القياسات المسجلة، وتوفر أربع قراءات موجبة وصالحة على الأقل، وتغطية المواضع الثلاثة، وصحة قيم DU وCV. إذا أدخلت بيانات ناقصة أو غير صالحة، تظهر الحالة `incomplete`. يحتفظ تقرير JSON بالعينات المدخلة، بينما يحجب التقرير ولوحة المتابعة DU وCV الحقليين إلى حين اكتمال التحقق.
