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
