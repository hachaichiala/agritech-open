"""Compare field-measured emitter discharge with nominal rated flow."""

import math


def _positive_finite(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{label} must be finite and positive.")
    return number


def assess_emitter_discharge_against_nominal(
    nominal_emitter_flow_lph,
    measured_emitter_flows_lph,
    acceptable_mean_deviation_percent,
    minimum_individual_flow_percent,
):
    """Compare field flow samples with manufacturer nominal discharge.

    The nominal flow must correspond to the measured operating pressure.
    The individual-flow threshold is a user-defined percentage of nominal
    discharge and is not a universal clogging criterion.
    """
    nominal = _positive_finite(nominal_emitter_flow_lph, "Nominal emitter flow")
    tolerance = _positive_finite(
        acceptable_mean_deviation_percent, "Acceptable mean deviation"
    )
    minimum_percent = _positive_finite(
        minimum_individual_flow_percent, "Minimum individual flow percentage"
    )
    if minimum_percent > 100:
        raise ValueError("Minimum individual flow percentage must not exceed 100.")
    if (
        not isinstance(measured_emitter_flows_lph, (list, tuple))
        or len(measured_emitter_flows_lph) < 4
    ):
        raise ValueError("At least four measured emitter flows are required.")

    measured = [
        _positive_finite(value, f"Measured emitter flow {index}")
        for index, value in enumerate(measured_emitter_flows_lph, start=1)
    ]
    mean_flow = math.fsum(value / len(measured) for value in measured)
    deviation_percent = (mean_flow - nominal) / nominal * 100.0
    minimum_flow = nominal * minimum_percent / 100.0
    below_limit = sum(value < minimum_flow for value in measured)
    if not math.isfinite(deviation_percent) or not math.isfinite(minimum_flow):
        raise ValueError("Emitter discharge comparison must be finite.")

    if deviation_percent < -tolerance:
        mean_status = "mean_under_discharge"
    elif deviation_percent > tolerance:
        mean_status = "mean_over_discharge"
    else:
        mean_status = "mean_within_tolerance"

    return {
        "method": "measured_emitter_flow_compared_with_nominal_rated_flow",
        "nominal": {
            "nominal_emitter_flow_lph": nominal,
            "acceptable_mean_deviation_percent": tolerance,
            "minimum_individual_flow_percent": minimum_percent,
            "minimum_individual_flow_lph": minimum_flow,
        },
        "measurements": {
            "sample_count": len(measured),
            "measured_flow_rates_lph": measured,
            "mean_measured_flow_lph": mean_flow,
            "mean_deviation_from_nominal_percent": deviation_percent,
            "minimum_measured_flow_lph": min(measured),
            "maximum_measured_flow_lph": max(measured),
            "emitters_below_individual_flow_limit_count": below_limit,
            "emitters_below_individual_flow_limit_percent": below_limit / len(measured) * 100.0,
            "mean_discharge_status": mean_status,
        },
        "limitations": [
            "Nominal emitter discharge must correspond to the actual operating pressure and manufacturer specification.",
            "Measurements must use consistent collection durations and stable operating conditions.",
            "Low discharge may result from pressure, clogging, wear, manufacturing variation, or measurement error.",
            "The assessment flags deviations but does not diagnose the cause or prescribe chemical treatment.",
        ],
    }
