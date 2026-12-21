"""
Integrated operating analysis for a branched irrigation network and pump.

The network is recalculated at every flow point. Node demands retain their
design proportions, while the common flow scale changes. The network's
required root pressure is combined with upstream static elevation and losses
to form a system curve before intersecting the manufacturer pump curve.
"""

import math

from .component_losses import calculate_filtration_train_head_loss
from .network import (
    BAR_PER_M_WATER,
    LITERS_PER_HOUR_PER_M3_S,
    analyze_branched_pipe_network,
)
from .operating_analysis import analyze_pump_operation
from .npsh import calculate_npsh_available
from .pressure_loss import (
    calculate_hazen_williams_head_loss,
    calculate_minor_head_loss,
)


def _finite(value, name):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{name} must be a finite number.")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"{name} must be a finite number.") from None
    if not math.isfinite(result):
        raise ValueError(f"{name} must be a finite number.")
    return result



def _interpolate_required_npsh(curve, flow_m3_s):
    """Interpolate manufacturer NPSHr at flow without extrapolation."""
    if not isinstance(curve, (list, tuple)) or len(curve) < 2:
        raise ValueError("NPSH curve must contain at least two points.")
    points = []
    for point in curve:
        if not isinstance(point, (list, tuple)) or len(point) != 2:
            raise ValueError("Each NPSH curve point must contain flow and required NPSH.")
        flow, required = point
        flow = _finite(flow, "NPSH curve flow")
        required = _finite(required, "Required NPSH")
        if flow < 0 or required <= 0:
            raise ValueError("NPSH curve flows must be non-negative and NPSH values positive.")
        points.append((flow, required))
    if any(b[0] <= a[0] for a, b in zip(points, points[1:])):
        raise ValueError("NPSH curve flow values must be strictly increasing.")
    if flow_m3_s < points[0][0] or flow_m3_s > points[-1][0]:
        raise ValueError("Operating flow is outside the manufacturer NPSH curve range.")
    for (flow_a, npsh_a), (flow_b, npsh_b) in zip(points, points[1:]):
        if flow_a <= flow_m3_s <= flow_b:
            ratio = (flow_m3_s - flow_a) / (flow_b - flow_a)
            return npsh_a + ratio * (npsh_b - npsh_a)
    raise ValueError("Operating flow could not be interpolated on the NPSH curve.")


def analyze_branched_network_pump_operation(
    network_parameters,
    flow_rates_m3_s,
    pump_data,
    static_elevation_difference_m,
    upstream_pipe_length_m,
    upstream_pipe_diameter_m,
    upstream_hazen_williams_c=150.0,
    upstream_local_loss_coefficient=0.0,
    filtration_components=None,
    upstream_series_components=None,
    pump_efficiency_percent=None,
    motor_efficiency_percent=None,
    reference_root_pressure_bar=100.0,
    suction_parameters=None,
):
    """
    Recalculate a demand-driven tree network across a flow range and find
    its pump operating point.

    network_parameters contains nodes, pipes, root_node_id, and
    sector_pressure_requirements. Design node demands are scaled in the same
    proportion at every curve point. The reference root pressure is a
    numerical reference used to calculate the pressure offset required by
    the sectors. It is not the pump discharge pressure.

    Upstream pipe and series-component losses cover only the path from the
    pump source reference level to the network root. Series components include
    filters, valves, and treatment equipment when manufacturer reference-loss
    data are supplied. Do not include the same component loss in both the
    series list and the upstream local-loss coefficient.
    """
    if not isinstance(network_parameters, dict):
        raise ValueError("Network parameters must be a dictionary.")
    if not isinstance(flow_rates_m3_s, (list, tuple)) or len(flow_rates_m3_s) < 2:
        raise ValueError("At least two flow-rate points are required.")

    flows = [_finite(value, "Flow rate") for value in flow_rates_m3_s]
    if any(value <= 0 for value in flows):
        raise ValueError("Flow-rate points must be positive.")
    if any(right <= left for left, right in zip(flows, flows[1:])):
        raise ValueError("Flow-rate points must be strictly increasing.")

    elevation = _finite(static_elevation_difference_m, "Static elevation difference")
    upstream_length = _finite(upstream_pipe_length_m, "Upstream pipe length")
    upstream_diameter = _finite(upstream_pipe_diameter_m, "Upstream pipe diameter")
    upstream_c = _finite(upstream_hazen_williams_c, "Upstream Hazen-Williams coefficient")
    local_k = _finite(upstream_local_loss_coefficient, "Upstream local-loss coefficient")
    reference_pressure = _finite(reference_root_pressure_bar, "Reference root pressure")
    if upstream_length < 0:
        raise ValueError("Upstream pipe length cannot be negative.")
    if upstream_diameter <= 0 or upstream_c <= 0 or reference_pressure <= 0:
        raise ValueError("Upstream diameter, coefficient, and reference pressure must be positive.")
    if local_k < 0:
        raise ValueError("Upstream local-loss coefficient cannot be negative.")
    if filtration_components is not None and (
        not isinstance(filtration_components, list) or not filtration_components
    ):
        raise ValueError("Filtration components must be a non-empty list when supplied.")
    if filtration_components is not None and upstream_series_components is not None:
        raise ValueError(
            "Supply either filtration_components or upstream_series_components, not both."
        )
    series_components = (
        upstream_series_components
        if upstream_series_components is not None
        else filtration_components
    )
    if series_components is not None and (
        not isinstance(series_components, list) or not series_components
    ):
        raise ValueError("Upstream series components must be a non-empty list when supplied.")

    required_network_fields = {
        "nodes", "pipes", "root_node_id", "sector_pressure_requirements"
    }
    missing = required_network_fields - set(network_parameters)
    if missing:
        raise ValueError(
            "Missing network parameters: " + ", ".join(sorted(missing))
        )
    allowed_network_fields = required_network_fields | {
        "hazen_williams_c", "minimum_node_pressure_bar",
        "maximum_node_pressure_bar", "minimum_pipe_velocity_m_s",
        "maximum_pipe_velocity_m_s",
    }
    unknown = set(network_parameters) - allowed_network_fields
    if unknown:
        raise ValueError(
            "Unknown network parameters: " + ", ".join(sorted(unknown))
        )

    nodes = network_parameters["nodes"]
    if not isinstance(nodes, (list, tuple)) or not nodes:
        raise ValueError("Network nodes must be a non-empty list.")
    design_demands = []
    for node in nodes:
        if not isinstance(node, dict):
            raise ValueError("Every network node must be a dictionary.")
        demand = _finite(node.get("demand_lph", 0.0), "Node demand")
        if demand < 0:
            raise ValueError("Node demand cannot be negative.")
        design_demands.append(demand)
    design_total_lph = sum(design_demands)
    if not math.isfinite(design_total_lph) or design_total_lph <= 0:
        raise ValueError("Total design network demand must be positive and finite.")

    if not isinstance(network_parameters["sector_pressure_requirements"], (list, tuple)) or not network_parameters["sector_pressure_requirements"]:
        raise ValueError("At least one sector pressure requirement is required.")

    curve = []
    details = []
    for flow in flows:
        flow_lph = flow * LITERS_PER_HOUR_PER_M3_S
        scale = flow_lph / design_total_lph
        scaled_nodes = []
        for node, demand in zip(nodes, design_demands):
            scaled = dict(node)
            scaled["demand_lph"] = demand * scale
            scaled_nodes.append(scaled)

        network_result = analyze_branched_pipe_network(
            nodes=scaled_nodes,
            pipes=network_parameters["pipes"],
            root_node_id=network_parameters["root_node_id"],
            root_pressure_bar=reference_pressure,
            hazen_williams_c=network_parameters.get("hazen_williams_c", 150.0),
            minimum_node_pressure_bar=network_parameters.get("minimum_node_pressure_bar"),
            maximum_node_pressure_bar=network_parameters.get("maximum_node_pressure_bar"),
            minimum_pipe_velocity_m_s=network_parameters.get("minimum_pipe_velocity_m_s"),
            maximum_pipe_velocity_m_s=network_parameters.get("maximum_pipe_velocity_m_s"),
            sector_pressure_requirements=network_parameters["sector_pressure_requirements"],
        )
        required_root_pressure = network_result["root_pressure_requirement"]["required_root_pressure_bar"]
        if required_root_pressure is None or not math.isfinite(required_root_pressure) or required_root_pressure <= 0:
            raise ValueError("Calculated required network root pressure must be positive and finite.")

        friction = calculate_hazen_williams_head_loss(
            length_m=upstream_length,
            flow_m3_s=flow,
            diameter_m=upstream_diameter,
            hazen_williams_c=upstream_c,
        )
        local = calculate_minor_head_loss(
            flow_m3_s=flow,
            diameter_m=upstream_diameter,
            loss_coefficient=local_k,
        )
        component_loss_result = None
        filtration = 0.0
        if series_components is not None:
            component_loss_result = calculate_filtration_train_head_loss(
                flow_lph=flow_lph,
                components=series_components,
            )
            filtration = component_loss_result["total_head_loss_m"]

        root_pressure_head = required_root_pressure / BAR_PER_M_WATER
        total_head = elevation + root_pressure_head + friction + local + filtration
        if not math.isfinite(total_head) or total_head <= 0:
            raise ValueError("Calculated system head must be positive and finite.")

        curve.append((flow, total_head))
        details.append({
            "flow_m3_s": flow,
            "flow_lph": flow_lph,
            "demand_scale_factor": scale,
            "required_root_pressure_bar": required_root_pressure,
            "root_pressure_head_m": root_pressure_head,
            "upstream_friction_loss_m": friction,
            "upstream_local_loss_m": local,
            "filtration_loss_m": filtration,
            "upstream_series_component_loss_m": filtration,
            "upstream_series_component_assessment": component_loss_result,
            "static_elevation_difference_m": elevation,
            "total_system_head_m": total_head,
            "governing_sector": network_result["root_pressure_requirement"]["governing_sector"],
            "network_analysis": network_result,
        })

    for previous, current in zip(curve, curve[1:]):
        if current[1] < previous[1] and not math.isclose(
            current[1], previous[1], rel_tol=1e-10, abs_tol=1e-10
        ):
            raise ValueError(
                "Calculated system curve decreases with flow. Review network demands and hydraulic inputs."
            )

    analysis = analyze_pump_operation(
        pump_data=pump_data,
        system_curve=curve,
        pump_efficiency_percent=pump_efficiency_percent,
        motor_efficiency_percent=motor_efficiency_percent,
    )

    # Recalculate the network at the interpolated operating flow. The
    # intersection is still based on the supplied piecewise-linear curve,
    # so this exact-flow result is a hydraulic validation, not a second solve.
    operating_flow = analysis["operating_point"]["flow_m3_s"]

    npsh_analysis = None
    npsh_curve_status = "not_assessed"
    npsh_curve_reason = None
    if suction_parameters is not None:
        if not isinstance(suction_parameters, dict):
            raise ValueError("Suction parameters must be a dictionary.")
        allowed_suction_fields = {
            "atmospheric_pressure_bar", "vapor_pressure_bar",
            "static_suction_head_m", "suction_losses_m", "required_npsh_m",
            "minimum_npsh_margin_m",
        }
        unknown_suction_fields = set(suction_parameters) - allowed_suction_fields
        if unknown_suction_fields:
            raise ValueError(
                "Unknown suction parameter fields: "
                + ", ".join(sorted(unknown_suction_fields))
            )
        required_suction_fields = {
            "atmospheric_pressure_bar", "vapor_pressure_bar",
            "static_suction_head_m", "suction_losses_m",
        }
        missing_suction_fields = required_suction_fields - set(suction_parameters)
        if missing_suction_fields:
            raise ValueError(
                "Missing suction parameters: "
                + ", ".join(sorted(missing_suction_fields))
            )
        suction_inputs = dict(suction_parameters)
        npsh_curve = pump_data.get("npsh_curve")
        npsh_curve_status = "not_provided"
        npsh_curve_reason = None
        if npsh_curve is not None:
            if "required_npsh_m" in suction_inputs:
                raise ValueError(
                    "Do not supply required_npsh_m when pump_data includes npsh_curve."
                )
            try:
                suction_inputs["required_npsh_m"] = _interpolate_required_npsh(
                    npsh_curve, operating_flow
                )
                npsh_curve_status = "assessed"
            except ValueError as exc:
                # Keep the hydraulic operating-point result. NPSHa remains
                # useful, while NPSHr is explicitly unavailable at this flow.
                npsh_curve_status = "insufficient_data"
                npsh_curve_reason = str(exc)
        npsh_analysis = calculate_npsh_available(**suction_inputs)

    operating_flow_lph = operating_flow * LITERS_PER_HOUR_PER_M3_S
    operating_scale = operating_flow_lph / design_total_lph
    operating_nodes = []
    for node, demand in zip(nodes, design_demands):
        scaled_node = dict(node)
        scaled_node["demand_lph"] = demand * operating_scale
        operating_nodes.append(scaled_node)

    operating_friction = calculate_hazen_williams_head_loss(
        length_m=upstream_length,
        flow_m3_s=operating_flow,
        diameter_m=upstream_diameter,
        hazen_williams_c=upstream_c,
    )
    operating_local = calculate_minor_head_loss(
        flow_m3_s=operating_flow,
        diameter_m=upstream_diameter,
        loss_coefficient=local_k,
    )
    operating_component_loss_result = None
    operating_filtration = 0.0
    if series_components is not None:
        operating_component_loss_result = calculate_filtration_train_head_loss(
            flow_lph=operating_flow_lph,
            components=series_components,
        )
        operating_filtration = operating_component_loss_result["total_head_loss_m"]

    pump_head = analysis["operating_point"]["pump_head_m"]
    available_root_pressure = (
        pump_head
        - elevation
        - operating_friction
        - operating_local
        - operating_filtration
    ) * BAR_PER_M_WATER
    if not math.isfinite(available_root_pressure) or available_root_pressure <= 0:
        raise ValueError(
            "Pump operating point does not provide positive gauge pressure at the network root."
        )

    operating_network = analyze_branched_pipe_network(
        nodes=operating_nodes,
        pipes=network_parameters["pipes"],
        root_node_id=network_parameters["root_node_id"],
        root_pressure_bar=available_root_pressure,
        hazen_williams_c=network_parameters.get("hazen_williams_c", 150.0),
        minimum_node_pressure_bar=network_parameters.get("minimum_node_pressure_bar"),
        maximum_node_pressure_bar=network_parameters.get("maximum_node_pressure_bar"),
        minimum_pipe_velocity_m_s=network_parameters.get("minimum_pipe_velocity_m_s"),
        maximum_pipe_velocity_m_s=network_parameters.get("maximum_pipe_velocity_m_s"),
        sector_pressure_requirements=network_parameters["sector_pressure_requirements"],
    )
    operating_root_pressure = operating_network["root_pressure_requirement"]["required_root_pressure_bar"]
    recalculated_system_head = (
        elevation
        + operating_root_pressure / BAR_PER_M_WATER
        + operating_friction
        + operating_local
        + operating_filtration
    )
    interpolated_system_head = analysis["operating_point"]["system_head_m"]
    operating_criteria = operating_network["hydraulic_criteria"]
    sector_criteria = operating_network["sector_supply_assessment"]
    motor_criteria = analysis.get("motor_power_check")
    pump_flow_criteria = analysis.get("manufacturer_operating_flow_check")
    assessment_checks = {
        "manufacturer_operating_flow": {
            "status": pump_flow_criteria["status"],
            "operating_flow_m3_s": pump_flow_criteria["operating_flow_m3_s"],
            "minimum_operating_flow_m3_s": pump_flow_criteria["minimum_operating_flow_m3_s"],
            "maximum_operating_flow_m3_s": pump_flow_criteria["maximum_operating_flow_m3_s"],
            "within_manufacturer_limits": pump_flow_criteria["within_manufacturer_limits"],
        },
        "npsh_adequacy": {
            "status": (
                "not_assessed" if npsh_analysis is None
                else "insufficient_data" if npsh_curve_status == "insufficient_data"
                else "not_assessed" if npsh_analysis["meets_npsh_requirement"] is None
                else "failed" if npsh_analysis.get("meets_npsh_margin_requirement") is False
                else "passed" if npsh_analysis["meets_npsh_requirement"] else "failed"
            ),
            "available_npsh_m": npsh_analysis["available_npsh_m"] if npsh_analysis else None,
            "required_npsh_m": npsh_analysis["required_npsh_m"] if npsh_analysis else None,
            "margin_m": npsh_analysis["npsh_margin_m"] if npsh_analysis else None,
            "minimum_margin_m": npsh_analysis.get("minimum_npsh_margin_m") if npsh_analysis else None,
            "meets_minimum_margin": npsh_analysis.get("meets_npsh_margin_requirement") if npsh_analysis else None,
            "manufacturer_curve_status": npsh_curve_status,
            "reason": npsh_curve_reason,
        },
        "pump_system_intersection": {
            "status": "passed",
            "value": "single_intersection_within_supplied_curve_ranges",
        },
        "recalculated_system_head_margin": {
            "status": (
                "passed" if pump_head >= recalculated_system_head else "failed"
            ),
            "pump_head_m": pump_head,
            "recalculated_required_head_m": recalculated_system_head,
            "margin_m": pump_head - recalculated_system_head,
            "note": (
                "Compares pump head with the network recalculated at the interpolated operating flow."
            ),
        },
        "minimum_node_pressure": {
            "status": (
                "not_assessed"
                if operating_criteria["pressure_compliant"] is None
                else "passed" if operating_criteria["pressure_compliant"] else "failed"
            ),
            "limit_bar": operating_criteria["minimum_node_pressure_bar"],
            "actual_minimum_bar": operating_network["minimum_node_pressure_bar"],
        },
        "maximum_pipe_velocity": {
            "status": (
                "not_assessed"
                if operating_criteria["velocity_compliant"] is None
                else "passed" if operating_criteria["velocity_compliant"] else "failed"
            ),
            "limit_m_s": operating_criteria["maximum_pipe_velocity_m_s"],
            "actual_maximum_m_s": operating_network["maximum_pipe_velocity_m_s"],
        },
        "maximum_node_pressure": {
            "status": (
                "not_assessed"
                if operating_criteria["maximum_pressure_compliant"] is None
                else "passed" if operating_criteria["maximum_pressure_compliant"] else "failed"
            ),
            "limit_bar": operating_criteria["maximum_node_pressure_bar"],
            "actual_maximum_bar": operating_network["maximum_node_pressure_bar"],
        },
        "minimum_pipe_velocity": {
            "status": (
                "not_assessed"
                if operating_criteria["minimum_velocity_compliant"] is None
                else "passed" if operating_criteria["minimum_velocity_compliant"] else "failed"
            ),
            "limit_m_s": operating_criteria["minimum_pipe_velocity_m_s"],
            "actual_minimum_m_s": operating_network["minimum_pipe_velocity_m_s"],
        },
        "pipe_pressure_ratings": {
            "status": (
                "not_assessed"
                if operating_criteria.get("pipe_pressure_compliant") is None
                else "passed" if operating_criteria["pipe_pressure_compliant"] else "failed"
            ),
            "assessed_pipe_count": len(
                operating_criteria.get("pipe_pressure_assessments", [])
            ),
            "non_compliant_pipe_ids": [
                item["pipe_id"]
                for item in operating_criteria.get("pipe_pressure_assessments", [])
                if item["compliant"] is False
            ],
            "pipe_assessments": operating_criteria.get("pipe_pressure_assessments", []),
        },
        "sector_inlet_pressures": {
            "status": (
                "not_assessed"
                if sector_criteria["all_sectors_compliant"] is None
                else "passed" if sector_criteria["all_sectors_compliant"] else "failed"
            ),
            "assessed_sector_count": sector_criteria["assessed_sector_count"],
            "non_compliant_sector_names": sector_criteria["non_compliant_sector_names"],
        },
        "motor_rated_power": {
            "status": (
                "not_assessed"
                if motor_criteria is None
                else "passed" if motor_criteria["within_rated_power"] else "failed"
            ),
            "rated_power_kw": (
                motor_criteria["rated_motor_power_kw"] if motor_criteria else None
            ),
            "required_shaft_power_kw": (
                motor_criteria["required_shaft_power_kw"] if motor_criteria else None
            ),
            "margin_kw": (
                motor_criteria["available_margin_kw"] if motor_criteria else None
            ),
        },
    }
    assessed_statuses = [
        item["status"] for item in assessment_checks.values()
        if item["status"] != "not_assessed"
    ]
    unassessed_checks = [
        name for name, item in assessment_checks.items()
        if item["status"] == "not_assessed"
    ]
    failed_checks = [
        name for name, item in assessment_checks.items()
        if item["status"] == "failed"
    ]
    insufficient_data_checks = [
        name for name, item in assessment_checks.items()
        if item["status"] == "insufficient_data"
    ]
    overall_status = (
        "failed" if failed_checks
        else "partially_assessed" if unassessed_checks or insufficient_data_checks
        else "passed"
    )
    operating_point_assessment = {
        "status": overall_status,
        "checks": assessment_checks,
        "failed_checks": failed_checks,
        "not_assessed_checks": unassessed_checks,
        "insufficient_data_checks": insufficient_data_checks,
        "note": (
            "A passed status covers only the checks with supplied limits and manufacturer ratings. "
            "It does not certify field performance, transient conditions, or a manufacturer-approved NPSH safety margin."
        ),
    }

    operating_point_hydraulics = {
        "flow_m3_s": operating_flow,
        "flow_lph": operating_flow_lph,
        "demand_scale_factor": operating_scale,
        "network_analysis": operating_network,
        "required_root_pressure_bar": operating_root_pressure,
        "available_root_pressure_bar": available_root_pressure,
        "root_pressure_head_m": operating_root_pressure / BAR_PER_M_WATER,
        "upstream_friction_loss_m": operating_friction,
        "upstream_local_loss_m": operating_local,
        "filtration_loss_m": operating_filtration,
        "upstream_series_component_loss_m": operating_filtration,
        "upstream_series_component_assessment": operating_component_loss_result,
        "static_elevation_difference_m": elevation,
        "recalculated_system_head_m": recalculated_system_head,
        "interpolated_system_head_m": interpolated_system_head,
        "curve_interpolation_residual_m": (
            recalculated_system_head - interpolated_system_head
        ),
        "pump_head_m": pump_head,
        "pump_to_recalculated_head_margin_m": pump_head - recalculated_system_head,
        "method": "exact_network_recalculation_at_piecewise_linear_operating_flow",
    }

    return {
        "system_curve": curve,
        "flow_details": details,
        "operating_point_hydraulics": operating_point_hydraulics,
        "operating_point_assessment": operating_point_assessment,
        "npsh_analysis": npsh_analysis,
        "pump_analysis": analysis,
        "method": "scaled_tree_network_recalculation_plus_upstream_losses",
        "demand_scaling": "all_node_demands_scaled_proportionally_to_total_flow",
        "assumptions": [
            "The network is a connected tree with fixed pipe diameters and known design demand proportions.",
            "Each curve point recalculates network pipe flows and pressure losses at the scaled demand.",
            "Sector minimum inlet pressures remain fixed across the flow range.",
            "Only upstream pipe, local K-factor, and supplied series-component losses are added outside the network.",
            "Series components are assumed to carry the same flow in series and are counted once in the system curve and operating-point recalculation.",
            "The caller must avoid entering the same valve or fitting in both the local K-factor and series-component inputs.",
            "Filter reference losses should represent the selected design condition, including the dirty-filter allowance where required.",
            "Pump and system curves use piecewise-linear interpolation without extrapolation.",
            "Manufacturer operating-flow limits are assessed only when supplied. Missing limits are not interpreted as unrestricted approval.",
            "The network is recalculated at the interpolated operating flow; the head residual reports the difference from the interpolated system curve and does not trigger a second operating-point solve.",
            "The reference root pressure is a calculation reference, not pump head or a measured operating pressure.",
            "NPSH is assessed only when suction parameters are supplied; manufacturer NPSHr is interpolated at operating flow without extrapolation. An out-of-range manufacturer curve leaves NPSHa available and marks NPSH adequacy as insufficient_data.",
            "The recalculated system-head margin compares pump head with a fresh network calculation at the interpolated operating flow; it is reported as an explicit operating-point check.",
            "Pressure-dependent emitter discharge, closed loops, valve regulation, and simultaneous independently controlled sectors are not solved.",
        ],
    }
