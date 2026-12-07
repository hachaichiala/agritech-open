"""Assess pump wire-to-water efficiency from field measurements."""

import math


def _positive_finite(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{label} must be finite and positive.")
    return number


def assess_measured_pump_efficiency(
    measured_flow_m3_h,
    measured_total_dynamic_head_m,
    measured_electrical_input_power_kw,
):
    """Estimate wire-to-water efficiency and specific energy consumption.

    Hydraulic power uses water density 1000 kg/m3 and gravitational
    acceleration 9.80665 m/s2. Electrical input power must be measured at
    the pump system electrical input, not taken from the motor nameplate.
    """
    flow = _positive_finite(measured_flow_m3_h, "Measured flow")
    head = _positive_finite(measured_total_dynamic_head_m, "Measured total dynamic head")
    electrical_power = _positive_finite(
        measured_electrical_input_power_kw, "Measured electrical input power"
    )

    flow_m3_s = flow / 3600.0
    hydraulic_power_kw = 9.80665 * flow_m3_s * head
    efficiency_percent = hydraulic_power_kw / electrical_power * 100.0
    specific_energy = electrical_power / flow
    values = (flow_m3_s, hydraulic_power_kw, efficiency_percent, specific_energy)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Measured pump efficiency results must be finite.")

    status = (
        "physically_inconsistent"
        if efficiency_percent > 100.0 and not math.isclose(
            efficiency_percent, 100.0, rel_tol=0.0, abs_tol=1e-9
        )
        else "within_physical_range"
    )
    return {
        "method": "hydraulic_output_power_divided_by_measured_electrical_input_power",
        "measurements": {
            "measured_flow_m3_h": flow,
            "measured_total_dynamic_head_m": head,
            "measured_electrical_input_power_kw": electrical_power,
        },
        "performance": {
            "flow_m3_s": flow_m3_s,
            "hydraulic_output_power_kw": hydraulic_power_kw,
            "wire_to_water_efficiency_percent": efficiency_percent,
            "specific_energy_consumption_kwh_per_m3": specific_energy,
            "physical_consistency_status": status,
        },
        "assumptions": {
            "water_density_kg_m3": 1000.0,
            "gravitational_acceleration_m_s2": 9.80665,
        },
        "limitations": [
            "Electrical input power must be measured under the same stable operating condition as flow and head.",
            "Total dynamic head must include the relevant elevation, pressure, and hydraulic losses.",
            "The calculation assumes water density of 1000 kg/m3.",
            "Efficiency above 100 percent indicates inconsistent measurements, units, or system boundaries and must be investigated.",
            "The result is an operating-point assessment, not a full pump performance curve or motor-only efficiency.",
        ],
    }
