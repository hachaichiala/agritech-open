import pytest

from irrigation.calculations.crop_salinity import (
    calculate_crop_specific_drip_leaching_plan,
)


def test_crop_specific_plan_uses_fao_yield_target_and_drip_lr():
    result = calculate_crop_specific_drip_leaching_plan(
        ecw_ds_m=1.2,
        crops=[{"name": "orange"}, {"name": "date_palm"}],
        target_yield_percent=90,
    )
    orange, date_palm = result["crops"]
    assert orange["target_root_zone_ece_ds_m"] == pytest.approx(2.3)
    assert orange["required_leaching_fraction"] == pytest.approx(1.2 / 4.6)
    assert date_palm["target_root_zone_ece_ds_m"] == pytest.approx(6.8)
    assert date_palm["required_leaching_fraction"] == pytest.approx(1.2 / 13.6)
    assert result["irrigation_method"] == "drip"


def test_crop_specific_plan_supports_documented_custom_crop_threshold():
    result = calculate_crop_specific_drip_leaching_plan(
        ecw_ds_m=0.8,
        crops=[{"name": "mango", "target_ece_ds_m": 1.5}],
        target_yield_percent=90,
    )
    crop = result["crops"][0]
    assert crop["profile_source"] == "user_supplied_crop_specific_target"
    assert crop["required_leaching_fraction"] == pytest.approx(0.8 / 3.0)


def test_crop_without_supported_profile_requires_explicit_threshold():
    with pytest.raises(ValueError, match="No built-in FAO ECe profile"):
        calculate_crop_specific_drip_leaching_plan(
            ecw_ds_m=0.8, crops=[{"name": "mango"}]
        )


def test_crop_specific_plan_reports_lr_outside_equation_range():
    result = calculate_crop_specific_drip_leaching_plan(
        ecw_ds_m=5.0,
        crops=[{"name": "strawberry"}],
        target_yield_percent=100,
    )
    crop = result["crops"][0]
    assert crop["required_leaching_fraction"] is None
    assert crop["screening_status"] == (
        "outside_equation_range_requires_alternative_assessment"
    )


def test_crop_specific_leaching_fraction_avoids_denominator_overflow():
    result = calculate_crop_specific_drip_leaching_plan(
        ecw_ds_m=1e308,
        crops=[{"name": "custom crop", "target_ece_ds_m": 1e308}],
    )
    crop = result["crops"][0]
    assert crop["required_leaching_fraction"] == pytest.approx(0.5)
    assert crop["required_leaching_percent"] == pytest.approx(50.0)
    assert crop["screening_status"] == "within_equation_range"


def test_crop_specific_leaching_fraction_does_not_divide_outside_valid_range():
    result = calculate_crop_specific_drip_leaching_plan(
        ecw_ds_m=1e308,
        crops=[{"name": "custom crop", "target_ece_ds_m": 1e-300}],
    )
    crop = result["crops"][0]
    assert crop["required_leaching_fraction"] is None
    assert crop["required_leaching_percent"] is None
    assert crop["screening_status"] == (
        "outside_equation_range_requires_alternative_assessment"
    )


@pytest.mark.parametrize("target", [0, 80, 110, True])
def test_crop_specific_plan_rejects_unsupported_yield_targets(target):
    with pytest.raises(ValueError, match="100, 90, 75, or 50"):
        calculate_crop_specific_drip_leaching_plan(
            ecw_ds_m=1.0, crops=[{"name": "orange"}],
            target_yield_percent=target,
        )


def test_crop_specific_plan_rejects_duplicate_crops():
    with pytest.raises(ValueError, match="Duplicate"):
        calculate_crop_specific_drip_leaching_plan(
            ecw_ds_m=1.0,
            crops=[{"name": "orange"}, {"name": "Orange"}],
        )


def test_crop_specific_plan_rejects_invalid_crop_threshold():
    with pytest.raises(ValueError, match="Target ECe"):
        calculate_crop_specific_drip_leaching_plan(
            ecw_ds_m=1.0,
            crops=[{"name": "mango", "target_ece_ds_m": 0}],
        )


@pytest.mark.parametrize(
    ("localized_name", "canonical"),
    [
        ("النخيل", "date_palm"),
        ("نخيل التمر", "date_palm"),
        ("palmier dattier", "date_palm"),
        ("برتقال", "orange"),
        ("oranger", "orange"),
        ("خوخ", "peach"),
        ("عنب", "grape"),
        ("tomate", "tomato"),
        ("courgette", "zucchini"),
        ("النَّخِيلُ", "date_palm"),
        ("الـنخيل", "date_palm"),
        ("اَلْبُرْتُقَالُ", "orange"),
        ("ORANGER", "orange"),
        ("pecher", "peach"),
        ("epinard", "spinach"),
    ],
)
def test_crop_salinity_accepts_exact_arabic_and_french_names(
    localized_name, canonical
):
    result = calculate_crop_specific_drip_leaching_plan(
        ecw_ds_m=0.8, crops=[{"name": localized_name}]
    )
    assert result["crops"][0]["normalized_crop_key"] == canonical


@pytest.mark.parametrize("unknown", ["mandarin", "mango", "banana", "guava", "apple"])
def test_crop_salinity_does_not_guess_unlisted_crop_profiles(unknown):
    with pytest.raises(ValueError, match="No built-in FAO ECe profile"):
        calculate_crop_specific_drip_leaching_plan(
            ecw_ds_m=0.8, crops=[{"name": unknown}]
        )


def test_localized_aliases_are_detected_as_duplicate_crops():
    with pytest.raises(ValueError, match="Duplicate"):
        calculate_crop_specific_drip_leaching_plan(
            ecw_ds_m=0.8,
            crops=[{"name": "date palm"}, {"name": "النخيل"}],
        )


def test_crop_salinity_rejects_unknown_crop_fields():
    with pytest.raises(ValueError, match="Unknown fields for crop"):
        calculate_crop_specific_drip_leaching_plan(
            ecw_ds_m=0.8,
            crops=[{"name": "orange", "target_ece_ds_m": 2.3, "yield": 90}],
        )


def test_crop_salinity_rejects_huge_integer_without_overflowing():
    with pytest.raises(ValueError, match="ECw"):
        calculate_crop_specific_drip_leaching_plan(
            ecw_ds_m=10**1000, crops=[{"name": "orange"}]
        )


@pytest.mark.parametrize(
    ("localized_name", "canonical"),
    [
        ("نخلة", "date_palm"),
        ("شجرة البرتقال", "orange"),
        ("دراق", "peach"),
        ("abricot", "apricot"),
        ("raisin", "grape"),
        ("كرمة العنب", "grape"),
        ("amande", "almond"),
        ("توت أرضي", "strawberry"),
        ("fraisier", "strawberry"),
        ("بندورة", "tomato"),
        ("مطيشة", "tomato"),
        ("فلفل رومي", "pepper"),
        ("فلفل حلو", "pepper"),
        ("بطاطس", "potato"),
        ("قرع أخضر", "zucchini"),
    ],
)
def test_crop_salinity_accepts_additional_arabic_and_french_aliases(
    localized_name, canonical
):
    result = calculate_crop_specific_drip_leaching_plan(
        ecw_ds_m=0.8, crops=[{"name": localized_name}]
    )
    assert result["crops"][0]["normalized_crop_key"] == canonical


def test_arabic_and_french_aliases_resolve_to_the_same_duplicate_crop():
    with pytest.raises(ValueError, match="Duplicate"):
        calculate_crop_specific_drip_leaching_plan(
            ecw_ds_m=0.8,
            crops=[{"name": "مطيشة"}, {"name": "tomate"}],
        )
