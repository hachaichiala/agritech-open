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
