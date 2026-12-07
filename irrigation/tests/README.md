Irrigation Tests


This directory contains tests for verifying the accuracy and reliability of hydraulic calculations.


Testing objectives




Verify calculation results against reference examples.


Test normal and extreme input values.


Detect invalid or inconsistent inputs.


Check unit conversions.


Verify Hazen-Williams head loss calculations.


Ensure consistent results across calculation modules.




Testing principles


Every calculation module must include automated tests before integration into the main application.


Status


Testing framework planned.
def test_invalid_boolean_rate():
    with pytest.raises(ValueError):
        calculate_total_flow(10, True)


def test_invalid_infinite_rate():
    with pytest.raises(ValueError):
        calculate_total_flow(10, float("inf"))


def test_invalid_nan_rate():
    with pytest.raises(ValueError):
        calculate_total_flow(10, float("nan"))


Network flushing plans use `test_network_flushing.py`. The tests cover mixed pipe dimensions, sequential and simultaneous demand, source-flow screening, and invalid inputs.


تقييم أحداث الري المقاسة بعداد المياه موثق في \`test_irrigation_event.py\`. تغطي الاختبارات فرق القراءات وحجم المياه والانحراف وزمن التشغيل وتصنيف النقص والزيادة والمدخلات غير الصالحة.


اختبارات توزيع المياه المحدودة موجودة في \`test_limited_water_allocation.py\`. تشمل تقاسم المياه بالأوزان، وإعادة توزيع الفائض بعد إشباع قطاع، وكفاية المصدر، والتحقق من المدخلات.


اختبارات توازن الخزان اليومية موجودة في \`test_reservoir_balance.py\`. تغطي الوارد والطلب والتخزين والفيض والتبخر والعجز والتحقق من المدخلات.


اختبارات دقة عداد المياه موجودة في \`test_water_meter.py\`. تشمل حساب الخطأ ومعامل التصحيح وحدود القبول واتجاه خطأ التسجيل والتحقق من المدخلات.


اختبارات فاقد تبخر الخزان موجودة في `test_reservoir_evaporation.py`. تشمل تحويل العمق إلى حجم يومي، وحالات الصفر، والمدخلات غير الصالحة والنتائج غير المحدودة.


اختبارات تحويل منسوب الخزان إلى حجم موجودة في \`test_reservoir_level.py\`. تشمل الخزانات الأسطوانية الرأسية والأفقية والمستطيلة، والهندسة الجزئية للمقطع الدائري، وحالتي الفراغ والامتلاء والأبعاد غير الصالحة.

اختبارات حصاد مياه الأمطار موجودة في \`test_rainwater_harvesting.py\`. تغطي معامل الجريان وكفاءة الجمع وسعة التخزين والفائض والمدخلات غير الصالحة.

اختبارات تقييم اختبار ضخ البئر موجودة في \`test_borehole_test.py\`. تشمل الهبوط والسعة النوعية والحجم المضخوخ واسترداد المنسوب وحالات المدخلات غير الصالحة.

اختبارات معايرة معامل جريان الأمطار موجودة في \`test_runoff_calibration.py\`. تشمل استنتاج المعامل من القياس، وتصحيح كفاءة الجمع، وحدود الصلاحية والمدخلات غير الصالحة.

اختبارات تحليل الضخ متعدد المراحل موجودة في \`test_step_drawdown.py\`. تغطي استرجاع معاملات جاكوب، وملاءمة ثلاث مراحل، ورفض بيانات المراحل غير الصالحة والمعاملات السالبة.


اختبارات تقدير سعة خزان الري موجودة في \`test_reservoir_sizing.py\`. تشمل أيام الاستقلالية والخسائر وهامش الاحتياط والتخزين الميت والمدخلات غير الصالحة.

اختبارات كفاءة المضخة المقاسة موجودة في \`test_measured_pump_efficiency.py\`. تشمل القدرة الهيدروليكية والكفاءة والطاقة النوعية وحالة تجاوز الكفاءة 100% والمدخلات غير الصالحة.

اختبارات تجميع أحداث الجريان موجودة في \`test_runoff_events.py\`. تشمل المعامل الموزون والمتوسط والوسيط وتصحيح كفاءة الجمع ورفض الأحداث غير الصالحة.

اختبارات متابعة السعة النوعية للبئر موجودة في \`test_well_specific_capacity.py\`. تشمل ترتيب الاختبارات زمنياً واتجاه التغير وتوافق معدلات الضخ ورفض البيانات غير الصالحة.


اختبارات كتلة الأملاح المحمولة مع مياه الري موجودة في \`test_salt_load.py\`. تشمل تحويل الكتلة والحمل المساحي والمدخلات غير الصالحة والنتائج غير المحدودة.

اختبارات ميزان كتلة الأملاح موجودة في \`test_salt_balance.py\`. تشمل صافي الإدخال والتصدير والتوازن والتطبيع المساحي والمدخلات غير الصالحة.

اختبارات تسرب الماء في التربة موجودة في \`test_infiltration_test.py\`. تشمل معدلات الفترات ومعدل الفترات الأخيرة ومقارنة معدل التطبيق والتحقق من ترتيب القياسات.

اختبارات معدل تطبيق الري موجودة في \`test_application_rate.py\`. تشمل التحويل من التدفق والمساحة والمقارنة بمعدل تسرب التربة والمدخلات غير الصالحة.


اختبارات تقييم عمق الري المقاس موجودة في \`test_metered_depth.py\`. تشمل تحويل الحجم إلى عمق إجمالي وصافي وتصنيف النقص والزيادة وحدود القبول والمدخلات غير الصالحة.

اختبارات معايرة حساس رطوبة التربة موجودة في \`test_sensor_calibration.py\`. تشمل استرجاع العلاقة الخطية والميل السالب ومؤشرات الملاءمة ورفض القراءات المرجعية غير الصالحة.

اختبارات تحويل الرطوبة الوزنية إلى حجمية موجودة في \`test_gravimetric_water.py\`. تشمل تحويل الكثافة والتحقق من المسامية وحالات القيم غير الصالحة.

اختبارات الكثافة الظاهرية للتربة موجودة في \`test_bulk_density.py\`. تشمل حساب الكثافة والمسامية وغياب كثافة الحبيبات وكشف القيم غير المتسقة.

اختبارات الماء المتاح من القياسات الوزنية موجودة في \`test_gravimetric_soil_water.py\`. تشمل تحويل FC وWP وحساب TAW وRAW والحجوم والتحقق من المسامية والمدخلات.


اختبارات الرطوبة الوزنية من كتل العينات موجودة في \`test_gravimetric_content.py\`. تشمل وزن الوعاء وكتلة الماء والكتلة الجافة وحالات القيم غير الصالحة.

اختبارات كثافة حبيبات التربة موجودة في \`test_particle_density.py\`. تشمل حساب الحجم المزاح والكثافة وتأثير كثافة الماء ورفض القياسات غير الصالحة.

اختبارات نموذج كوستياكوف موجودة في \`test_kostiakov.py\`. تشمل استرجاع المعاملات من بيانات معروفة وترتيب القياسات ورفض البيانات غير الصالحة.

اختبارات زمن التشغيل من العمق المستهدف موجودة في \`test_runtime_from_depth.py\`. تشمل الحجم الصافي والإجمالي وزمن التشغيل وكفاءة التطبيق والمدخلات غير الصالحة.

اختبارات تقدير TDS من EC موجودة في \`test_tds_estimation.py\`. تشمل معامل التحويل المدخل وحالة الصفر والمدخلات غير الصالحة والنتائج غير المحدودة.
