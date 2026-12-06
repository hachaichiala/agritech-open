import math

import pytest

from irrigation.calculations.drip_clogging import (
    assess_drip_emitter_clogging_potential,
)


@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("suspended_solids_mg_l", 49.9, "none"),
        ("suspended_solids_mg_l", 50.0, "slight_to_moderate"),
        ("suspended_solids_mg_l", 100.0, "slight_to_moderate"),
        ("suspended_solids_mg_l", 100.1, "severe"),
        ("ph", 6.99, "none"),
        ("ph", 7.0, "slight_to_moderate"),
        ("ph", 8.0, "slight_to_moderate"),
        ("ph", 8.01, "severe"),
        ("dissolved_solids_mg_l", 499.9, "none"),
        ("dissolved_solids_mg_l", 500.0, "slight_to_moderate"),
        ("dissolved_solids_mg_l", 2000.0, "slight_to_moderate"),
        ("dissolved_solids_mg_l", 2000.1, "severe"),
        ("iron_mg_l", 0.099, "none"),
        ("iron_mg_l", 0.1, "slight_to_moderate"),
        ("iron_mg_l", 1.5, "slight_to_moderate"),
        ("iron_mg_l", 1.51, "severe"),
        ("manganese_mg_l", 0.1, "slight_to_moderate"),
        ("hydrogen_sulfide_mg_l", 0.5, "slight_to_moderate"),
        ("hydrogen_sulfide_mg_l", 2.01, "severe"),
        ("bacterial_population_per_ml", 10000, "slight_to_moderate"),
        ("bacterial_population_per_ml", 50000, "slight_to_moderate"),
        ("bacterial_population_per_ml", 50001, "severe"),
    ],
)
def test_fao_table_24_thresholds(field, value, expected):
    result = assess_drip_emitter_clogging_potential(**{field: value})
    assert result["assessments"][field]["restriction"] == expected


def test_reports_highest_individual_restriction_and_parameters():
    result = assess_drip_emitter_clogging_potential(
        suspended_solids_mg_l=70,
        iron_mg_l=2.0,
        ph=7.5,
    )
    assert result["overall_clogging_restriction"] == "severe"
    assert result["highest_restriction_parameters"] == ["iron_mg_l"]
    assert result["assessed_parameter_count"] == 3


def test_missing_parameters_are_not_inferred():
    result = assess_drip_emitter_clogging_potential(iron_mg_l=0.05)
    assert set(result["assessments"]) == {"iron_mg_l"}


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("suspended_solids_mg_l", -1),
        ("iron_mg_l", math.inf),
        ("manganese_mg_l", True),
        ("ph", 14.1),
        ("ph", math.nan),
        ("bacterial_population_per_ml", -1),
    ],
)
def test_rejects_invalid_values(field, value):
    with pytest.raises(ValueError):
        assess_drip_emitter_clogging_potential(**{field: value})


def test_requires_at_least_one_parameter():
    with pytest.raises(ValueError, match="at least one"):
        assess_drip_emitter_clogging_potential()
