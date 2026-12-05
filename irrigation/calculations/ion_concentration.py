"""Convert common irrigation-water ion concentrations between mg/L and meq/L.

The conversion uses the ion's molar mass and absolute ionic charge.
Concentrations must refer to the named ion, not to an elemental reporting
basis such as nitrate-nitrogen (NO3-N).
"""

import math


_ION_EQUIVALENT_WEIGHTS_MG_PER_MEQ = {
    "na": 22.989769,
    "sodium": 22.989769,
    "k": 39.0983,
    "potassium": 39.0983,
    "ca": 20.039,
    "calcium": 20.039,
    "mg": 12.1525,
    "magnesium": 12.1525,
    "cl": 35.453,
    "chloride": 35.453,
    "hco3": 61.0168,
    "bicarbonate": 61.0168,
    "co3": 30.0045,
    "carbonate": 30.0045,
    "so4": 48.03,
    "sulfate": 48.03,
    "no3": 62.0049,
    "nitrate": 62.0049,
}


def convert_irrigation_ion_concentration(
    concentration,
    ion,
    to_unit="meq_l",
):
    """Convert an ion concentration between mg/L and meq/L.

    Args:
        concentration: Finite non-negative concentration.
        ion: Supported ion symbol or name, e.g. "Ca" or "calcium".
        to_unit: "meq_l" to convert mg/L to meq/L, or "mg_l" for
            the reverse conversion.

    Returns:
        A dictionary containing normalized ion name, input and output
        concentrations, units, and equivalent weight.

    Note:
        For laboratory results reported as NO3-N, first convert the
        nitrogen basis to nitrate-ion basis. This function expects mg/L
        of the named ion itself.
    """
    if (
        not isinstance(concentration, (int, float))
        or isinstance(concentration, bool)
    ):
        raise ValueError("Concentration must be a finite non-negative number.")
    try:
        concentration = float(concentration)
    except (OverflowError, ValueError):
        raise ValueError(
            "Concentration must be a finite non-negative number."
        ) from None
    if not math.isfinite(concentration) or concentration < 0:
        raise ValueError("Concentration must be a finite non-negative number.")

    if not isinstance(ion, str) or not ion.strip():
        raise ValueError("Ion must be a non-empty string.")

    key = ion.strip().casefold()
    if key not in _ION_EQUIVALENT_WEIGHTS_MG_PER_MEQ:
        supported = ", ".join(sorted({
            "Na", "K", "Ca", "Mg", "Cl", "HCO3", "CO3", "SO4", "NO3"
        }))
        raise ValueError(f"Unsupported ion. Supported ions: {supported}.")

    equivalent_weight = _ION_EQUIVALENT_WEIGHTS_MG_PER_MEQ[key]
    if to_unit == "meq_l":
        input_unit, output_unit = "mg/L", "meq/L"
        result = concentration / equivalent_weight
    elif to_unit == "mg_l":
        input_unit, output_unit = "meq/L", "mg/L"
        result = concentration * equivalent_weight
    else:
        raise ValueError("to_unit must be 'meq_l' or 'mg_l'.")

    if not math.isfinite(result):
        raise ValueError("Converted concentration is not finite.")

    return {
        "ion": key,
        "input_concentration": float(concentration),
        "input_unit": input_unit,
        "converted_concentration": result,
        "output_unit": output_unit,
        "equivalent_weight_mg_per_meq": equivalent_weight,
    }
