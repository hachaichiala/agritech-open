"""Analyze multi-step borehole drawdown measurements."""

import math


def _positive_finite(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{label} must be finite and positive.")
    return number


def analyze_step_drawdown_test(pumping_steps):
    """Fit the Jacob step-drawdown relation s/Q = B + C Q.

    Each step requires a distinct positive pumping flow in m3/h and a
    positive stabilized drawdown in metres. B represents the fitted linear
    aquifer-loss coefficient and C the fitted nonlinear well-loss
    coefficient under this empirical model.
    """
    if not isinstance(pumping_steps, (list, tuple)) or len(pumping_steps) < 2:
        raise ValueError("At least two pumping steps are required.")

    flows = []
    drawdowns = []
    for index, step in enumerate(pumping_steps, start=1):
        if not isinstance(step, dict):
            raise ValueError(f"Pumping step {index} must be a dictionary.")
        flow = _positive_finite(step.get("flow_m3_h"), f"Flow for step {index}")
        drawdown = _positive_finite(
            step.get("drawdown_m"), f"Drawdown for step {index}"
        )
        if not math.isfinite(flow * flow):
            raise ValueError("Squared pumping flow must be finite.")
        flows.append(flow)
        drawdowns.append(drawdown)

    if len(set(flows)) != len(flows):
        raise ValueError("Pumping step flow rates must be distinct.")

    ratios = [drawdown / flow for drawdown, flow in zip(drawdowns, flows)]
    if not all(math.isfinite(value) for value in ratios):
        raise ValueError("Drawdown-to-flow ratios must be finite.")
    mean_flow = math.fsum(flows) / len(flows)
    mean_ratio = math.fsum(ratios) / len(ratios)
    centered_flow = [flow - mean_flow for flow in flows]
    centered_ratio = [ratio - mean_ratio for ratio in ratios]
    sum_xx = math.fsum(value * value for value in centered_flow)
    sum_xy = math.fsum(x * y for x, y in zip(centered_flow, centered_ratio))
    if sum_xx <= 0 or not math.isfinite(sum_xx) or not math.isfinite(sum_xy):
        raise ValueError("Pumping steps do not provide a valid regression.")

    coefficient_c = sum_xy / sum_xx
    coefficient_b = mean_ratio - coefficient_c * mean_flow
    if not math.isfinite(coefficient_b) or not math.isfinite(coefficient_c):
        raise ValueError("Fitted drawdown coefficients must be finite.")
    if coefficient_b < -1e-12 or coefficient_c < -1e-12:
        raise ValueError(
            "Fitted coefficients are negative. Check step measurements and test conditions."
        )
    coefficient_b = max(0.0, coefficient_b)
    coefficient_c = max(0.0, coefficient_c)

    results = []
    residuals = []
    sum_total_squares = math.fsum(value * value for value in centered_ratio)
    for flow, observed_drawdown in zip(flows, drawdowns):
        flow_squared = flow * flow
        if not math.isfinite(flow_squared):
            raise ValueError("Squared pumping flow must be finite.")
        predicted = coefficient_b * flow + coefficient_c * flow_squared
        aquifer_loss = coefficient_b * flow
        well_loss = coefficient_c * flow ** 2
        residual = observed_drawdown - predicted
        efficiency = aquifer_loss / predicted * 100.0 if predicted > 0 else 0.0
        values = (predicted, aquifer_loss, well_loss, residual, efficiency)
        if not all(math.isfinite(value) for value in values):
            raise ValueError("Step-drawdown regression produced a non-finite result.")
        residuals.append(residual / flow)
        results.append({
            "flow_m3_h": flow,
            "observed_drawdown_m": observed_drawdown,
            "predicted_drawdown_m": predicted,
            "aquifer_loss_m": aquifer_loss,
            "well_loss_m": well_loss,
            "residual_m": residual,
            "modeled_well_efficiency_percent": efficiency,
        })

    sum_residual_squares = math.fsum(value * value for value in residuals)
    r_squared = (
        1.0 - sum_residual_squares / sum_total_squares
        if sum_total_squares > 0 else None
    )
    if r_squared is not None and not math.isfinite(r_squared):
        raise ValueError("Regression fit statistic must be finite.")

    return {
        "method": "jacob_step_drawdown_relation_s_over_Q_equals_B_plus_CQ",
        "coefficients": {
            "aquifer_loss_B_m_per_m3_h": coefficient_b,
            "well_loss_C_m_per_m3_h_squared": coefficient_c,
        },
        "fit": {
            "r_squared": r_squared,
            "steps": results,
        },
        "limitations": [
            "Each drawdown must represent a stabilized measurement at its stated constant pumping rate.",
            "The empirical Jacob relation does not replace a full aquifer pumping-test analysis.",
            "Step order, test duration, well development, partial penetration, and boundary effects are not modeled.",
            "Negative fitted coefficients are rejected because they conflict with the assumed non-negative loss model.",
            "Modeled well efficiency is an empirical ratio of fitted aquifer loss to fitted total drawdown, not a pump efficiency.",
        ],
    }
