import math

import pytest

from irrigation.calculations.water_quality import (
    calculate_irrigation_water_quality,
)


def test_calculates_sar_and_fao_infiltration_classification():
    result = calculate_irrigation_water_quality(
        ecw_ds_m=0.5,
        sodium_meq_l=6,
        calcium_meq_l=1,
        magnesium_meq_l=1,
    )
    assert result["sar"] == pytest.approx(6.0)
    assert result["salinity_restriction"] == "none"
    assert result["infiltration_restriction"] == "slight_to_moderate"


def test_low_ec_water_has_severe_infiltration_restriction_even_at_low_sar():
    result = calculate_irrigation_water_quality(
        ecw_ds_m=0.1,
        sodium_meq_l=1,
        calcium_meq_l=2,
        magnesium_meq_l=2,
    )
    # SAR = Na / sqrt((Ca + Mg) / 2), so 1 / sqrt(2) is the expected value.
    assert result["sar"] == pytest.approx(1 / math.sqrt(2))
    assert result["infiltration_restriction"] == "severe"


def test_salinity_and_infiltration_are_reported_separately():
    result = calculate_irrigation_water_quality(
        ecw_ds_m=2.0,
        sodium_meq_l=1,
        calcium_meq_l=2,
        magnesium_meq_l=2,
    )
    assert result["salinity_restriction"] == "slight_to_moderate"
    assert result["infiltration_restriction"] == "none"


def test_missing_all_cations_leaves_sar_and_infiltration_unassessed():
    result = calculate_irrigation_water_quality(ecw_ds_m=0.4)
    assert result["sar"] is None
    assert result["infiltration_restriction"] is None


def test_partial_cation_data_is_rejected():
    with pytest.raises(ValueError, match="together"):
        calculate_irrigation_water_quality(
            ecw_ds_m=0.8, sodium_meq_l=2, calcium_meq_l=1
        )


@pytest.mark.parametrize("ecw", [-0.1, math.inf, math.nan, True])
def test_invalid_ecw_is_rejected(ecw):
    with pytest.raises(ValueError, match="ECw"):
        calculate_irrigation_water_quality(ecw_ds_m=ecw)


def test_sar_above_fao_matrix_range_is_rejected():
    with pytest.raises(ValueError, match="above 40"):
        calculate_irrigation_water_quality(
            ecw_ds_m=1.0,
            sodium_meq_l=100,
            calcium_meq_l=1,
            magnesium_meq_l=1,
        )


def test_zero_divalent_cations_with_sodium_is_rejected():
    with pytest.raises(ValueError, match="undefined"):
        calculate_irrigation_water_quality(
            ecw_ds_m=1.0,
            sodium_meq_l=1,
            calcium_meq_l=0,
            magnesium_meq_l=0,
        )



def test_surface_irrigation_assesses_sodium_from_sar_and_chloride():
    result = calculate_irrigation_water_quality(
        ecw_ds_m=1.0,
        sodium_meq_l=6.0,
        calcium_meq_l=1.0,
        magnesium_meq_l=1.0,
        chloride_meq_l=5.0,
        irrigation_method="surface",
    )
    toxicity = result["specific_ion_toxicity"]
    assert result["sar"] == pytest.approx(6.0)
    assert toxicity["sodium"]["restriction"] == "slight_to_moderate"
    assert toxicity["sodium"]["basis"] == "sar_surface_irrigation"
    assert toxicity["chloride"]["restriction"] == "slight_to_moderate"


def test_sprinkler_sodium_and_chloride_use_meq_l_thresholds():
    result = calculate_irrigation_water_quality(
        ecw_ds_m=0.5,
        sodium_meq_l=3.5,
        chloride_meq_l=2.0,
        irrigation_method="sprinkler",
    )
    toxicity = result["specific_ion_toxicity"]
    assert result["sar"] is None
    assert toxicity["sodium"]["restriction"] == "slight_to_moderate"
    assert toxicity["chloride"]["restriction"] == "none"


@pytest.mark.parametrize(
    ("chloride", "expected"),
    [
        (3.99, "none"),
        (4.0, "slight_to_moderate"),
        (10.0, "slight_to_moderate"),
        (10.01, "severe"),
    ],
)
def test_surface_chloride_thresholds(chloride, expected):
    result = calculate_irrigation_water_quality(
        ecw_ds_m=0.5, chloride_meq_l=chloride
    )
    assert result["specific_ion_toxicity"]["chloride"]["restriction"] == expected


@pytest.mark.parametrize(
    ("boron", "expected"),
    [
        (0.69, "none"),
        (0.7, "slight_to_moderate"),
        (3.0, "slight_to_moderate"),
        (3.01, "severe"),
    ],
)
def test_boron_thresholds(boron, expected):
    result = calculate_irrigation_water_quality(
        ecw_ds_m=0.5, boron_mg_l=boron
    )
    assert result["specific_ion_toxicity"]["boron"]["restriction"] == expected


def test_surface_sodium_toxicity_is_unassessed_without_sar():
    result = calculate_irrigation_water_quality(
        ecw_ds_m=0.5, sodium_meq_l=2.0
    )
    assert result["sar"] is None
    assert result["specific_ion_toxicity"]["sodium"]["restriction"] is None


def test_sprinkler_sodium_does_not_require_calcium_or_magnesium():
    result = calculate_irrigation_water_quality(
        ecw_ds_m=0.5, sodium_meq_l=4.0, irrigation_method="sprinkler"
    )
    assert result["specific_ion_toxicity"]["sodium"]["restriction"] == "slight_to_moderate"


def test_invalid_irrigation_method_is_rejected():
    with pytest.raises(ValueError, match="irrigation_method"):
        calculate_irrigation_water_quality(
            ecw_ds_m=0.5, irrigation_method="subsurface"
        )


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("chloride_meq_l", -1, "Chloride"),
        ("boron_mg_l", math.inf, "Boron"),
        ("sodium_meq_l", True, "Sodium"),
    ],
)
def test_invalid_specific_ion_concentrations_are_rejected(field, value, message):
    with pytest.raises(ValueError, match=message):
        calculate_irrigation_water_quality(ecw_ds_m=0.5, **{field: value})



def test_sprinkler_foliar_restriction_has_no_severe_band_in_fao_table():
    result = calculate_irrigation_water_quality(
        ecw_ds_m=0.5,
        sodium_meq_l=3.01,
        chloride_meq_l=3.01,
        irrigation_method="sprinkler",
    )
    toxicity = result["specific_ion_toxicity"]
    assert toxicity["sodium"]["restriction"] == "slight_to_moderate"
    assert toxicity["chloride"]["restriction"] == "slight_to_moderate"


def test_drip_method_does_not_apply_surface_or_sprinkler_ion_thresholds():
    result = calculate_irrigation_water_quality(
        ecw_ds_m=1.2,
        sodium_meq_l=8.0,
        calcium_meq_l=2.0,
        magnesium_meq_l=2.0,
        chloride_meq_l=6.0,
        boron_mg_l=0.5,
        irrigation_method="drip",
    )
    assert result["sar"] == pytest.approx(8.0 / math.sqrt(2.0))
    assert result["salinity_restriction"] == "slight_to_moderate"
    assert result["salinity_assessment_basis"] == (
        "fao_general_screening_requires_local_interpretation_for_drip"
    )
    assert result["infiltration_restriction"] is None
    assert result["infiltration_assessment_basis"] == (
        "not_assessed_fao_matrix_not_validated_for_localized_drip"
    )
    ions = result["specific_ion_toxicity"]
    assert ions["sodium"]["restriction"] is None
    assert ions["chloride"]["restriction"] is None
    assert ions["boron"]["restriction"] == "none"


def test_drip_method_rejects_unknown_method_values():
    with pytest.raises(ValueError, match="surface.*sprinkler.*drip"):
        calculate_irrigation_water_quality(
            ecw_ds_m=0.5, irrigation_method="subsurface"
        )
