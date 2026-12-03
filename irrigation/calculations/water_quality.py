"""FAO-guideline screening of irrigation-water salinity and infiltration hazards.

ECw is reported in dS/m at 25 C. Dissolved Na, Ca and Mg are reported
in meq/L (mmol_c/L). The FAO infiltration matrix is a screening guide,
not a soil-specific prediction.
"""

import math


_SAR_BANDS = (
    (3.0, 0.7, 0.2),
    (6.0, 1.2, 0.3),
    (12.0, 1.9, 0.5),
    (20.0, 2.9, 1.3),
    (40.0, 5.0, 2.9),
)


def _finite_non_negative(value, name):
    if (
        not isinstance(value, (int, float))
        or isinstance(value, bool)
        or not math.isfinite(value)
        or value < 0
    ):
        raise ValueError(f"{name} must be a finite non-negative number.")
    return float(value)


def _restriction(value, none_below, severe_above):
    if value < none_below:
        return "none"
    if value <= severe_above:
        return "slight_to_moderate"
    return "severe"


def calculate_irrigation_water_quality(
    ecw_ds_m,
    sodium_meq_l=None,
    calcium_meq_l=None,
    magnesium_meq_l=None,
):
    """Assess ECw salinity and FAO ECw-SAR infiltration restriction.

    Supply all three cations to calculate SAR, or omit all three. SAR is
    Na / sqrt((Ca + Mg) / 2), with concentrations in meq/L.
    The FAO infiltration matrix covers SAR up to 40 only.
    """
    ecw = _finite_non_negative(ecw_ds_m, "ECw")
    if ecw > 3.0:
        salinity_restriction = "severe"
    elif ecw >= 0.7:
        salinity_restriction = "slight_to_moderate"
    else:
        salinity_restriction = "none"

    ions = (sodium_meq_l, calcium_meq_l, magnesium_meq_l)
    if all(value is None for value in ions):
        sar = None
        infiltration_restriction = None
        infiltration_basis = "not_assessed_missing_sodium_calcium_magnesium"
    elif any(value is None for value in ions):
        raise ValueError(
            "Provide sodium, calcium, and magnesium together to calculate SAR."
        )
    else:
        sodium = _finite_non_negative(sodium_meq_l, "Sodium")
        calcium = _finite_non_negative(calcium_meq_l, "Calcium")
        magnesium = _finite_non_negative(magnesium_meq_l, "Magnesium")
        denominator = (calcium + magnesium) / 2.0
        if denominator == 0:
            if sodium > 0:
                raise ValueError(
                    "SAR is undefined when calcium and magnesium are both zero."
                )
            sar = 0.0
        else:
            sar = sodium / math.sqrt(denominator)

        if sar > 40.0:
            raise ValueError(
                "SAR above 40 is outside the FAO infiltration guideline matrix."
            )
        if sar <= 3.0:
            _, no_restriction_ec, severe_ec = _SAR_BANDS[0]
        else:
            _, no_restriction_ec, severe_ec = next(
                band for band in _SAR_BANDS if sar <= band[0]
            )
        if ecw > no_restriction_ec:
            infiltration_restriction = "none"
        elif ecw >= severe_ec:
            infiltration_restriction = "slight_to_moderate"
        else:
            infiltration_restriction = "severe"
        infiltration_basis = "fao_ecw_sar_matrix"

    return {
        "ecw_ds_m_at_25_c": ecw,
        "salinity_restriction": salinity_restriction,
        "sar": sar,
        "sar_concentration_unit": "meq/L",
        "infiltration_restriction": infiltration_restriction,
        "infiltration_assessment_basis": infiltration_basis,
        "method": "fao_ayers_westcot_1985_table_1_screening",
        "limitations": [
            "ECw salinity and ECw-SAR infiltration hazards are separate assessments.",
            "The infiltration matrix is a screening guideline and does not predict field infiltration for a specific soil.",
            "The matrix assumes conventional irrigation conditions and requires local interpretation for frequent localized drip irrigation.",
            "Specific-ion toxicity from sodium, chloride, and boron is not assessed.",
            "SAR is not ESP and does not estimate exchangeable soil sodium.",
            "No leaching requirement is calculated from SAR.",
        ],
    }
