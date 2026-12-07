"""Estimate total dissolved solids from EC using a supplied local factor."""

import math


def _finite_nonnegative(value, label, positive=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{label} must be finite and {qualifier}.")
    return number


def estimate_tds_from_electrical_conductivity(
    ec_ds_m,
    tds_conversion_factor_mg_l_per_ds_m,
):
    """Estimate TDS as EC multiplied by a user-supplied conversion factor.

    The factor must be derived from paired EC and laboratory TDS measurements
    representative of the water source. No universal factor is assumed.
    """
    ec = _finite_nonnegative(ec_ds_m, "Electrical conductivity")
    factor = _finite_nonnegative(
        tds_conversion_factor_mg_l_per_ds_m,
        "TDS conversion factor",
        positive=True,
    )
    tds = ec * factor
    if not math.isfinite(tds):
        raise ValueError("Estimated TDS must be finite.")

    return {
        "method": "EC_times_user_supplied_local_TDS_conversion_factor",
        "inputs": {
            "ec_ds_m": ec,
            "tds_conversion_factor_mg_l_per_ds_m": factor,
        },
        "estimate": {
            "estimated_tds_mg_l": tds,
            "estimated_tds_g_l": tds / 1000.0,
        },
        "limitations": [
            "The conversion factor varies with ionic composition and must be calibrated using paired EC and laboratory TDS measurements.",
            "The result is an estimate, not a substitute for direct TDS analysis.",
            "EC and TDS measurements must refer to the same sample and temperature-correction basis.",
            "Do not reuse a factor from a different water source without validation.",
        ],
    }
