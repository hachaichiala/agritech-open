"""Assess field-measured emitter discharge uniformity."""

import math


def _positive_finite(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{label} must be finite and positive.")
    return number


def assess_emitter_flow_uniformity(emitter_flow_rates_lph):
    """Calculate low-quarter discharge uniformity and flow coefficient of variation.

    At least four emitter flow measurements are required. The low-quarter
    mean uses the lowest ceil(25 percent of the sample) readings. CV uses
    population standard deviation divided by the overall mean.
    """
    if not isinstance(emitter_flow_rates_lph, (list, tuple)) or len(emitter_flow_rates_lph) < 4:
        raise ValueError("At least four emitter flow measurements are required.")

    flows = [
        _positive_finite(value, f"Emitter flow measurement {index}")
        for index, value in enumerate(emitter_flow_rates_lph, start=1)
    ]
    mean_flow = math.fsum(value / len(flows) for value in flows)
    sorted_flows = sorted(flows)
    low_quarter_count = max(1, math.ceil(len(flows) * 0.25))
    low_quarter_mean = math.fsum(
        value / low_quarter_count for value in sorted_flows[:low_quarter_count]
    )
    deviations = [value - mean_flow for value in flows]
    if any(abs(value) > 1e154 for value in deviations):
        raise ValueError("Emitter flow variation exceeds the supported numeric range.")
    variance = math.fsum(value * value for value in deviations) / len(flows)
    standard_deviation = math.sqrt(variance)
    du_percent = low_quarter_mean / mean_flow * 100.0
    cv_percent = standard_deviation / mean_flow * 100.0
    values = (mean_flow, low_quarter_mean, standard_deviation, du_percent, cv_percent)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Emitter uniformity statistics must be finite.")

    return {
        "method": "field_emitter_discharge_low_quarter_uniformity_and_population_CV",
        "sample": {
            "emitter_count": len(flows),
            "flow_rates_lph": flows,
            "minimum_flow_lph": min(flows),
            "maximum_flow_lph": max(flows),
        },
        "uniformity": {
            "mean_emitter_flow_lph": mean_flow,
            "low_quarter_sample_count": low_quarter_count,
            "low_quarter_mean_flow_lph": low_quarter_mean,
            "low_quarter_discharge_uniformity_percent": du_percent,
            "population_flow_standard_deviation_lph": standard_deviation,
            "flow_coefficient_of_variation_percent": cv_percent,
        },
        "limitations": [
            "Measure emitters under stable operating pressure and consistent collection duration.",
            "Sampling locations must represent head, middle, and tail positions across representative laterals.",
            "Low-quarter emitter discharge uniformity is not the same as catch-can distribution uniformity or field application efficiency.",
            "The calculation does not diagnose pressure variation, clogging, emitter aging, or filtration causes.",
        ],
    }
