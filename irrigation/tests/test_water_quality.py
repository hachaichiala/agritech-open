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
