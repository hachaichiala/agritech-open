"""Interpolate crop coefficients between user-defined growth-stage points."""

import math


def _finite_nonnegative(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"{label} must be finite and non-negative.")
    return number


def interpolate_crop_coefficient(growth_stages, days_after_planting):
    """Linearly interpolate Kc between ordered day/Kc stage points.

    Each stage requires day_after_planting and kc. Extrapolation outside the
    supplied stage range is rejected so the caller must supply valid values
    for the crop and season.
    """
    if not isinstance(growth_stages, (list, tuple)) or len(growth_stages) < 2:
        raise ValueError("At least two crop growth-stage points are required.")
    day = _finite_nonnegative(days_after_planting, "Days after planting")

    stages = []
    for index, stage in enumerate(growth_stages, start=1):
        if not isinstance(stage, dict):
            raise ValueError(f"Growth stage {index} must be a dictionary.")
        stage_day = _finite_nonnegative(
            stage.get("day_after_planting"),
            f"Day for growth stage {index}",
        )
        kc = _finite_nonnegative(stage.get("kc"), f"Kc for growth stage {index}")
        stages.append({"day_after_planting": stage_day, "kc": kc})

    stage_days = [stage["day_after_planting"] for stage in stages]
    if any(later <= earlier for earlier, later in zip(stage_days, stage_days[1:])):
        raise ValueError("Growth-stage days must be strictly increasing.")
    if day < stage_days[0] or day > stage_days[-1]:
        raise ValueError("Requested day is outside the supplied growth-stage range.")

    for stage in stages:
        if day == stage["day_after_planting"]:
            return {
                "method": "linear_interpolation_between_user_supplied_Kc_stages",
                "days_after_planting": day,
                "kc": stage["kc"],
                "lower_stage": stage,
                "upper_stage": stage,
                "interpolation_fraction": 0.0,
                "extrapolated": False,
            }

    for lower, upper in zip(stages, stages[1:]):
        if lower["day_after_planting"] < day < upper["day_after_planting"]:
            fraction = (
                (day - lower["day_after_planting"])
                / (upper["day_after_planting"] - lower["day_after_planting"])
            )
            kc = lower["kc"] + fraction * (upper["kc"] - lower["kc"])
            if not math.isfinite(kc):
                raise ValueError("Interpolated crop coefficient must be finite.")
            return {
                "method": "linear_interpolation_between_user_supplied_Kc_stages",
                "days_after_planting": day,
                "kc": kc,
                "lower_stage": lower,
                "upper_stage": upper,
                "interpolation_fraction": fraction,
                "extrapolated": False,
            }

    raise ValueError("Unable to bracket requested crop growth day.")
