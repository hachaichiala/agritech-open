import math

import pytest

from irrigation.calculations.blended_water_chemistry import (
    calculate_blended_water_chemistry,
)


def test_blend_recalculates_sar_from_mixed_ions():
    result = calculate_blended_water_chemistry(
        0.4,
        2.0,
        0.5,
        {"sodium_meq_l": 6, "calcium_meq_l": 2, "magnesium_meq_l": 2},
        {"sodium_meq_l": 2, "calcium_meq_l": 4, "magnesium_meq_l": 4},
    )
    ions = result["blended_ion_concentrations"]
    assert ions["sodium_meq_l"] == pytest.approx(4.0)
    assert ions["calcium_meq_l"] == pytest.approx(3.0)
    assert ions["magnesium_meq_l"] == pytest.approx(3.0)
    assert result["water_quality_assessment"]["sar"] == pytest.approx(
        4 / math.sqrt(3)
    )
    assert result["estimated_blended_ecw_ds_m_at_25_c"] == pytest.approx(1.2)


def test_blend_recalculates_chloride_and_boron_assessments():
    result = calculate_blended_water_chemistry(
        0.5, 1.5, 0.25,
        {"chloride_meq_l": 8, "boron_mg_l": 0.4},
        {"chloride_meq_l": 4, "boron_mg_l": 1.2},
    )
    ions = result["blended_ion_concentrations"]
    assert ions["chloride_meq_l"] == pytest.approx(5.0)
    assert ions["boron_mg_l"] == pytest.approx(1.0)
    hazards = result["water_quality_assessment"]["specific_ion_toxicity"]
    assert hazards["chloride"]["restriction"] == "slight_to_moderate"
    assert hazards["boron"]["restriction"] == "slight_to_moderate"


def test_missing_chemistry_remains_unassessed():
    result = calculate_blended_water_chemistry(
        0.4, 1.0, 0.5, {}, {}
    )
    assert result["water_quality_assessment"]["sar"] is None
    assert result["blended_ion_concentrations"]["sodium_meq_l"] is None


@pytest.mark.parametrize(
    "args",
    [
        (0.4, 1.0, 1.1, {}, {}),
        (0.4, 1.0, 0.5, {"sodium_meq_l": 2}, {}),
        (0.4, 1.0, 0.5, {"chloride_meq_l": -1}, {"chloride_meq_l": 1}),
        (0.4, 1.0, math.inf, {}, {}),
    ],
)
def test_invalid_blend_chemistry_inputs_are_rejected(args):
    with pytest.raises(ValueError):
        calculate_blended_water_chemistry(*args)


def test_invalid_irrigation_method_is_rejected():
    with pytest.raises(ValueError, match="irrigation_method"):
        calculate_blended_water_chemistry(
            0.4, 1.0, 0.5, {}, {}, irrigation_method="unknown"
        )


@pytest.mark.parametrize(
    ("rsc", "classification"),
    [
        (1.24, "suitable"),
        (1.25, "marginal"),
        (2.5, "marginal"),
        (2.51, "unsuitable"),
    ],
)
def test_blend_calculates_residual_sodium_carbonate_at_classification_boundaries(
    rsc, classification
):
    result = calculate_blended_water_chemistry(
        0.5,
        1.0,
        0.5,
        {
            "sodium_meq_l": 1.0,
            "calcium_meq_l": 1.0,
            "magnesium_meq_l": 1.0,
            "carbonate_meq_l": rsc + 2.0,
            "bicarbonate_meq_l": 0.0,
        },
        {
            "sodium_meq_l": 1.0,
            "calcium_meq_l": 1.0,
            "magnesium_meq_l": 1.0,
            "carbonate_meq_l": rsc + 2.0,
            "bicarbonate_meq_l": 0.0,
        },
    )
    assessment = result["residual_sodium_carbonate_assessment"]
    assert assessment["rsc_meq_l"] == pytest.approx(rsc)
    assert assessment["classification"] == classification


def test_rsc_is_not_assessed_when_required_ions_are_missing():
    result = calculate_blended_water_chemistry(
        0.5, 1.0, 0.5,
        {"sodium_meq_l": 1, "calcium_meq_l": 2, "magnesium_meq_l": 2},
        {"sodium_meq_l": 1, "calcium_meq_l": 2, "magnesium_meq_l": 2},
    )
    assessment = result["residual_sodium_carbonate_assessment"]
    assert assessment["rsc_meq_l"] is None
    assert assessment["classification"].startswith("not_assessed")


def test_rsc_requires_carbonate_and_bicarbonate_from_both_sources():
    with pytest.raises(ValueError, match="carbonate_meq_l"):
        calculate_blended_water_chemistry(
            0.5,
            1.0,
            0.5,
            {"carbonate_meq_l": 1.0},
            {},
        )


def test_negative_carbonate_concentration_is_rejected():
    with pytest.raises(ValueError, match="carbonate_meq_l"):
        calculate_blended_water_chemistry(
            0.5,
            1.0,
            0.5,
            {"carbonate_meq_l": -0.1},
            {"carbonate_meq_l": 0.1},
        )
