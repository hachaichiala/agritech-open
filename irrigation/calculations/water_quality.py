"""FAO-guideline screening of irrigation-water salinity and ion hazards.

ECw is reported in dS/m at 25 C. Sodium and chloride are reported in
meq/L (mmol_c/L); boron is reported in mg/L. These are screening
guidelines, not crop-specific yield predictions.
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


def _specific_ion_restriction(value, none_below, severe_above):
    if value < none_below:
        return "none"
    if value <= severe_above:
        return "slight_to_moderate"
    return "severe"


def _sprinkler_foliar_restriction(value):
    # FAO gives one restriction band above 3 meq/L, not a severe band.
    # The exact 3 meq/L boundary is assigned to the cautious restriction band.
    return "none" if value < 3.0 else "slight_to_moderate"


def calculate_irrigation_water_quality(
    ecw_ds_m,
    sodium_meq_l=None,
    calcium_meq_l=None,
    magnesium_meq_l=None,
    chloride_meq_l=None,
    boron_mg_l=None,
    irrigation_method="surface",
):
    """Assess salinity, ECw-SAR infiltration, and FAO specific-ion hazards.

    SAR requires sodium, calcium, and magnesium together. Sodium alone is
    accepted for sprinkler foliar-toxicity screening. Surface-irrigation
    sodium toxicity is screened using SAR. Chloride uses meq/L and boron
    uses mg/L. Supported methods are "surface" and "sprinkler".
    """
    ecw = _finite_non_negative(ecw_ds_m, "ECw")
    if irrigation_method not in ("surface", "sprinkler", "drip"):
        raise ValueError(
            "irrigation_method must be 'surface', 'sprinkler', or 'drip'."
        )

    if ecw > 3.0:
        salinity_restriction = "severe"
    elif ecw >= 0.7:
        salinity_restriction = "slight_to_moderate"
    else:
        salinity_restriction = "none"

    sodium = (
        None if sodium_meq_l is None
        else _finite_non_negative(sodium_meq_l, "Sodium")
    )
    calcium = (
        None if calcium_meq_l is None
        else _finite_non_negative(calcium_meq_l, "Calcium")
    )
    magnesium = (
        None if magnesium_meq_l is None
        else _finite_non_negative(magnesium_meq_l, "Magnesium")
    )
    chloride = (
        None if chloride_meq_l is None
        else _finite_non_negative(chloride_meq_l, "Chloride")
    )
    boron = (
        None if boron_mg_l is None
        else _finite_non_negative(boron_mg_l, "Boron")
    )

    if (calcium is None) != (magnesium is None):
        raise ValueError("Provide calcium and magnesium together to calculate SAR.")
    if calcium is not None and sodium is None:
        raise ValueError(
            "Provide sodium, calcium, and magnesium together to calculate SAR."
        )

    if sodium is None:
        sar = None
        infiltration_restriction = None
        infiltration_basis = "not_assessed_missing_sodium_calcium_magnesium"
    else:
        if calcium is None and magnesium is None:
            sar = None
            infiltration_restriction = None
            infiltration_basis = "not_assessed_missing_calcium_magnesium"
        else:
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
            if irrigation_method == "drip":
                infiltration_restriction = None
                infiltration_basis = (
                    "not_assessed_fao_matrix_not_validated_for_localized_drip"
                )
            else:
                if ecw > no_restriction_ec:
                    infiltration_restriction = "none"
                elif ecw >= severe_ec:
                    infiltration_restriction = "slight_to_moderate"
                else:
                    infiltration_restriction = "severe"
                infiltration_basis = "fao_ecw_sar_matrix"

    if irrigation_method == "drip":
        sodium_toxicity = None
        sodium_basis = "not_assessed_fao_surface_and_sprinkler_thresholds_not_validated_for_drip"
        chloride_toxicity = None
        chloride_basis = "not_assessed_fao_surface_and_sprinkler_thresholds_not_validated_for_drip"
    elif irrigation_method == "surface":
        sodium_toxicity = (
            None if sar is None
            else _specific_ion_restriction(sar, 3.0, 9.0)
        )
        sodium_basis = "sar_surface_irrigation"
        chloride_toxicity = (
            None if chloride is None
            else _specific_ion_restriction(chloride, 4.0, 10.0)
        )
        chloride_basis = "chloride_meq_l_surface_irrigation"
    else:
        sodium_toxicity = (
            None if sodium is None
            else _sprinkler_foliar_restriction(sodium)
        )
        sodium_basis = "sodium_meq_l_sprinkler_irrigation"
        chloride_toxicity = (
            None if chloride is None
            else _sprinkler_foliar_restriction(chloride)
        )
        chloride_basis = "chloride_meq_l_sprinkler_irrigation"

    boron_toxicity = (
        None if boron is None
        else _specific_ion_restriction(boron, 0.7, 3.0)
    )

    return {
        "ecw_ds_m_at_25_c": ecw,
        "salinity_restriction": salinity_restriction,
        "salinity_assessment_basis": (
            "fao_general_screening_requires_local_interpretation_for_drip"
            if irrigation_method == "drip"
            else "fao_general_irrigation_water_guideline"
        ),
        "sar": sar,
        "sar_concentration_unit": "meq/L",
        "infiltration_restriction": infiltration_restriction,
        "infiltration_assessment_basis": infiltration_basis,
        "specific_ion_toxicity": {
            "irrigation_method": irrigation_method,
            "sodium": {
                "restriction": sodium_toxicity,
                "basis": sodium_basis,
                "input_meq_l": sodium,
                "sar": sar if irrigation_method == "surface" else None,
            },
            "chloride": {
                "restriction": chloride_toxicity,
                "basis": chloride_basis,
                "input_meq_l": chloride,
            },
            "boron": {
                "restriction": boron_toxicity,
                "basis": "boron_mg_l_fao_general_guideline",
                "input_mg_l": boron,
            },
        },
        "method": "fao_ayers_westcot_1985_table_1_screening",
        "limitations": [
            "ECw salinity and ECw-SAR infiltration hazards are separate assessments.",
            "Specific-ion categories are general screening levels for sensitive crops, not crop-specific toxicity predictions.",
            "For surface irrigation, sodium toxicity is screened using SAR; sprinkler screening uses sodium concentration.",
            "Sprinkler sodium and chloride hazards depend on foliar wetting, humidity, crop sensitivity, and exposure conditions.",
            "Boron tolerance varies widely by crop; consult crop-specific tolerance data before making planting or water-use decisions.",
            "The infiltration matrix is a screening guideline and does not predict field infiltration for a specific soil.",
            "For localized drip irrigation, ECw salinity is a preliminary screen; the conventional ECw-SAR infiltration and surface/sprinkler ion-toxicity thresholds are not applied as validated drip predictions.",
            "Under drip irrigation, evaluate root-zone soil salinity, emitter wetting pattern, drainage, leaching fraction, and crop-specific ion tolerance using field measurements.",
            "SAR is not ESP and does not estimate exchangeable soil sodium.",
            "No leaching requirement is calculated from SAR or specific-ion categories.",
        ],
    }
