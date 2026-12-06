"""Screen drip-irrigation water for emitter-clogging potential.

Thresholds follow FAO Water Quality for Agriculture, Table 24, adapted
from Nakayama (1982). FAO describes these values as a first approximation,
not firm criteria. Interpret combined hazards and local water chemistry.
"""

import math


def _finite_non_negative(value, name):
    if (
        not isinstance(value, (int, float))
        or isinstance(value, bool)
        or not math.isfinite(value)
        or value < 0
    ):
        raise ValueError(f"{name} must be a finite non-negative number.")
    return float(value)


def _classify(value, none_limit, moderate_limit):
    if value < none_limit:
        return "none"
    if value <= moderate_limit:
        return "slight_to_moderate"
    return "severe"


def assess_drip_emitter_clogging_potential(
    suspended_solids_mg_l=None,
    ph=None,
    dissolved_solids_mg_l=None,
    manganese_mg_l=None,
    iron_mg_l=None,
    hydrogen_sulfide_mg_l=None,
    bacterial_population_per_ml=None,
):
    """Assess measured physical, chemical, and biological clogging factors.

    All concentration inputs are in mg/L, except pH and bacterial count.
    At least one parameter is required. Missing parameters are not inferred.
    """
    specifications = {
        "suspended_solids_mg_l": (
            suspended_solids_mg_l, "Suspended solids", 50.0, 100.0,
            "mg/L", "physical",
        ),
        "dissolved_solids_mg_l": (
            dissolved_solids_mg_l, "Dissolved solids", 500.0, 2000.0,
            "mg/L", "chemical",
        ),
        "manganese_mg_l": (
            manganese_mg_l, "Manganese", 0.1, 1.5, "mg/L", "chemical",
        ),
        "iron_mg_l": (
            iron_mg_l, "Iron", 0.1, 1.5, "mg/L", "chemical",
        ),
        "hydrogen_sulfide_mg_l": (
            hydrogen_sulfide_mg_l, "Hydrogen sulfide", 0.5, 2.0,
            "mg/L", "chemical",
        ),
        "bacterial_population_per_ml": (
            bacterial_population_per_ml, "Bacterial population",
            10000.0, 50000.0, "count/mL", "biological",
        ),
    }

    assessments = {}
    for key, (raw, label, none_limit, moderate_limit, unit, category) in specifications.items():
        if raw is None:
            continue
        value = _finite_non_negative(raw, label)
        assessments[key] = {
            "value": value,
            "unit": unit,
            "restriction": _classify(value, none_limit, moderate_limit),
            "category": category,
            "thresholds": {
                "none_below": none_limit,
                "slight_to_moderate_through": moderate_limit,
                "severe_above": moderate_limit,
            },
        }

    if ph is not None:
        value = _finite_non_negative(ph, "pH")
        if value > 14.0:
            raise ValueError("pH must not exceed 14.")
        assessments["ph"] = {
            "value": value,
            "unit": "pH",
            "restriction": _classify(value, 7.0, 8.0),
            "category": "chemical",
            "thresholds": {
                "none_below": 7.0,
                "slight_to_moderate_through": 8.0,
                "severe_above": 8.0,
            },
        }

    if not assessments:
        raise ValueError("Provide at least one measured water-quality parameter.")

    rank = {"none": 0, "slight_to_moderate": 1, "severe": 2}
    overall = max(
        (item["restriction"] for item in assessments.values()),
        key=rank.__getitem__,
    )
    highest = [
        key for key, item in assessments.items()
        if item["restriction"] == overall
    ]

    return {
        "irrigation_method": "localized_drip",
        "overall_clogging_restriction": overall,
        "highest_restriction_parameters": highest,
        "assessed_parameter_count": len(assessments),
        "assessments": assessments,
        "method": "FAO_Water_Quality_for_Agriculture_Table_24_Nakayama_1982_adapted",
        "limitations": [
            "FAO presents these thresholds as a first approximation, not firm criteria for predicting whether or when clogging will occur.",
            "Physical, chemical, and biological factors interact. The overall class reports the highest individual screening class and is not a calibrated combined-risk probability.",
            "Unprovided parameters are not assessed. Obtain a representative laboratory analysis before selecting treatment or filtration equipment.",
            "Iron and manganese precipitation depends on oxidation, pH, dissolved oxygen, sulfides, and microbial activity.",
            "This screen does not size filters, prescribe chemical doses, or replace emitter and filter manufacturer requirements.",
        ],
    }
