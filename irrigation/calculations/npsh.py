"""Net positive suction head (NPSH) availability calculations.

Pressure inputs are absolute pressures in bar. Static suction head is
positive for a flooded suction and negative for a suction lift.
"""

import math


BAR_TO_METRES_WATER = 10.197162129779


def _finite_number(value, name):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{name} must be a finite number.")
    try:
        value = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"{name} must be a finite number.") from None
    if not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number.")
    return value


def calculate_npsh_available(
    atmospheric_pressure_bar,
    vapor_pressure_bar,
    static_suction_head_m,
    suction_losses_m,
    required_npsh_m=None,
    minimum_npsh_margin_m=None,
):
    """Calculate NPSH available at the pump suction.

    NPSHa = (Patm - Pv) * 10.197162 + hs - hfs

    Patm and Pv must be absolute pressures. A positive hs means the
    source free surface is above the pump datum. Suction losses include
    friction and local losses between the source free surface and pump.
    The equation assumes negligible source-surface velocity.
    """
    atmospheric = _finite_number(
        atmospheric_pressure_bar, "Atmospheric absolute pressure"
    )
    vapor = _finite_number(vapor_pressure_bar, "Vapor absolute pressure")
    static_head = _finite_number(
        static_suction_head_m, "Static suction head"
    )
    losses = _finite_number(suction_losses_m, "Suction losses")

    if atmospheric <= 0:
        raise ValueError("Atmospheric absolute pressure must be positive.")
    if vapor < 0:
        raise ValueError("Vapor pressure must be non-negative.")
    if vapor >= atmospheric:
        raise ValueError(
            "Vapor pressure must be lower than atmospheric absolute pressure."
        )
    if losses < 0:
        raise ValueError("Suction losses must be non-negative.")

    pressure_head = (atmospheric - vapor) * BAR_TO_METRES_WATER
    available = pressure_head + static_head - losses
    if not math.isfinite(available):
        raise ValueError("Calculated NPSH available is not finite.")

    result = {
        "atmospheric_pressure_bar_absolute": atmospheric,
        "vapor_pressure_bar_absolute": vapor,
        "pressure_head_difference_m": pressure_head,
        "static_suction_head_m": static_head,
        "suction_losses_m": losses,
        "available_npsh_m": available,
        "method": "absolute_pressure_head_plus_static_suction_head_minus_suction_losses",
    }

    if required_npsh_m is not None:
        required = _finite_number(required_npsh_m, "Required NPSH")
        if required <= 0:
            raise ValueError("Required NPSH must be positive.")
        margin = available - required
        result.update({
            "required_npsh_m": required,
            "npsh_margin_m": margin,
            "meets_npsh_requirement": margin >= 0,
        })
    else:
        result.update({
            "required_npsh_m": None,
            "npsh_margin_m": None,
            "meets_npsh_requirement": None,
        })

    if minimum_npsh_margin_m is not None:
        minimum_margin = _finite_number(
            minimum_npsh_margin_m, "Minimum NPSH margin"
        )
        if minimum_margin < 0:
            raise ValueError("Minimum NPSH margin must be non-negative.")
        result.update({
            "minimum_npsh_margin_m": minimum_margin,
            "meets_npsh_margin_requirement": (
                None if result["npsh_margin_m"] is None
                else result["npsh_margin_m"] >= minimum_margin
            ),
        })
    else:
        result.update({
            "minimum_npsh_margin_m": None,
            "meets_npsh_margin_requirement": None,
        })

    result["limitations"] = [
        "Atmospheric and vapor pressures must be absolute, not gauge pressures.",
        "Use site atmospheric pressure and water vapor pressure at the actual operating temperature.",
        "Required NPSH must come from the pump manufacturer's curve at the operating flow.",
        "No universal NPSH safety margin is imposed. An optional project-specific minimum margin is assessed when supplied.",
    ]
    return result
