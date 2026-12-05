"""Chemical screening of a two-source irrigation-water blend.

Ion concentrations are blended by volume before SAR and FAO screening are
recalculated. ECw remains a linear estimate and requires laboratory checking.
"""

import math

from .water_quality import calculate_irrigation_water_quality


_ION_FIELDS = (
    "sodium_meq_l",
    "calcium_meq_l",
    "magnesium_meq_l",
    "chloride_meq_l",
    "boron_mg_l",
    "carbonate_meq_l",
    "bicarbonate_meq_l",
)


def _finite_non_negative(value, name):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{name} must be a finite non-negative number.")
    try:
        number = float(value)
    except (OverflowError, TypeError, ValueError):
        raise ValueError(f"{name} must be a finite non-negative number.") from None
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"{name} must be a finite non-negative number.")
    return number


def calculate_blended_water_chemistry(
    source_a_ecw_ds_m,
    source_b_ecw_ds_m,
    source_a_volume_fraction,
    source_a_chemistry,
    source_b_chemistry,
    irrigation_method="surface",
):
    """Blend source ion analyses by volume, then recalculate water hazards.

    Each chemistry mapping accepts sodium_meq_l, calcium_meq_l,
    magnesium_meq_l, chloride_meq_l, boron_mg_l, carbonate_meq_l, and
    bicarbonate_meq_l. A field must be
    supplied for both sources or neither. SAR is recalculated from the
    blended cation concentrations, not averaged from source SAR values.
    """
    ec_a = _finite_non_negative(source_a_ecw_ds_m, "Source A ECw")
    ec_b = _finite_non_negative(source_b_ecw_ds_m, "Source B ECw")
    fraction = _finite_non_negative(source_a_volume_fraction, "Source A volume fraction")
    if fraction > 1.0:
        raise ValueError("Source A volume fraction must not exceed 1.")
    if not isinstance(source_a_chemistry, dict) or not isinstance(source_b_chemistry, dict):
        raise ValueError("Both source chemistry values must be dictionaries.")

    blended = {}
    for field in _ION_FIELDS:
        value_a = source_a_chemistry.get(field)
        value_b = source_b_chemistry.get(field)
        if (value_a is None) != (value_b is None):
            raise ValueError(f"Provide {field} for both sources or neither.")
        if value_a is None:
            blended[field] = None
            continue
        a = _finite_non_negative(value_a, f"Source A {field}")
        b = _finite_non_negative(value_b, f"Source B {field}")
        blended[field] = fraction * a + (1.0 - fraction) * b

    estimated_ecw = fraction * ec_a + (1.0 - fraction) * ec_b
    rsc_fields = (
        blended["carbonate_meq_l"],
        blended["bicarbonate_meq_l"],
        blended["calcium_meq_l"],
        blended["magnesium_meq_l"],
    )
    if all(value is not None for value in rsc_fields):
        carbonate, bicarbonate, calcium, magnesium = rsc_fields
        rsc = carbonate + bicarbonate - calcium - magnesium
        if rsc < 1.25:
            rsc_classification = "suitable"
        elif rsc <= 2.5:
            rsc_classification = "marginal"
        else:
            rsc_classification = "unsuitable"
        rsc_assessment = {
            "rsc_meq_l": rsc,
            "classification": rsc_classification,
            "method": "traditional_rsc_screening",
        }
    else:
        rsc_assessment = {
            "rsc_meq_l": None,
            "classification": "not_assessed_missing_carbonate_bicarbonate_calcium_magnesium",
            "method": "traditional_rsc_screening",
        }

    quality = calculate_irrigation_water_quality(
        ecw_ds_m=estimated_ecw,
        sodium_meq_l=blended["sodium_meq_l"],
        calcium_meq_l=blended["calcium_meq_l"],
        magnesium_meq_l=blended["magnesium_meq_l"],
        chloride_meq_l=blended["chloride_meq_l"],
        boron_mg_l=blended["boron_mg_l"],
        irrigation_method=irrigation_method,
    )
    return {
        "method": "volume_weighted_ion_blend_with_recalculated_water_quality",
        "source_a_volume_fraction": fraction,
        "source_b_volume_fraction": 1.0 - fraction,
        "estimated_blended_ecw_ds_m_at_25_c": estimated_ecw,
        "blended_ion_concentrations": blended,
        "water_quality_assessment": quality,
        "residual_sodium_carbonate_assessment": rsc_assessment,
        "limitations": [
            "Ion concentrations are estimated by volume-weighted mass balance and assume no precipitation, dissolution, or chemical reaction during mixing.",
            "ECw is estimated by linear interpolation and is not a substitute for measuring the prepared blend.",
            "Residual sodium carbonate uses the traditional screening bands: below 1.25 meq/L suitable, 1.25 to 2.5 meq/L marginal, and above 2.5 meq/L unsuitable. Local guidance and soil conditions take precedence.",
            "RSC is a screening indicator and does not model carbonate precipitation, calcium availability, or long-term soil response.",
            "Analyze the prepared blend in a laboratory before operational use.",
        ],
    }
