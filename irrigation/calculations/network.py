"""
Hydraulic analysis for a branched, tree-shaped pipe network.

Each pipe carries the sum of downstream node demands. Supports different pipe
lengths, internal diameters, Hazen-Williams coefficients, local-loss
coefficients, and node elevations.

This is a steady-state, demand-driven tree model. It does not solve closed
loops, pressure-dependent demand, control-valve behavior, or simultaneous
pump/sector operating points.
"""
import math
from collections import deque

from .pressure_loss import calculate_hazen_williams_head_loss, calculate_minor_head_loss

BAR_PER_M_WATER = 0.0980665
LITERS_PER_HOUR_PER_M3_S = 3_600_000.0
GRAVITY_M_S2 = 9.80665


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


def analyze_branched_pipe_network(
    nodes,
    pipes,
    root_node_id,
    root_pressure_bar,
    hazen_williams_c=150.0,
    minimum_node_pressure_bar=None,
    maximum_node_pressure_bar=None,
    minimum_pipe_velocity_m_s=None,
    maximum_pipe_velocity_m_s=None,
    sector_pressure_requirements=None,
):
    """Analyze a connected tree network with known demand at each node.

    Nodes require unique ids and accept elevation_m and demand_lph.
    Pipes require id, from_node, to_node, length_m, and diameter_m. They
    optionally accept hazen_williams_c and local_loss_coefficient.
    Pipe direction follows flow from parent to child. Diameters are internal.
    Root pressure is gauge pressure in bar.
    """
    if not isinstance(nodes, (list, tuple)) or not nodes:
        raise ValueError("Nodes must be a non-empty list.")
    if not isinstance(pipes, (list, tuple)):
        raise ValueError("Pipes must be a list.")

    root_pressure = _finite(root_pressure_bar, "Root pressure")
    default_c = _finite(hazen_williams_c, "Hazen-Williams coefficient")
    if root_pressure <= 0:
        raise ValueError("Root pressure must be positive.")
    if default_c <= 0:
        raise ValueError("Hazen-Williams coefficient must be positive.")

    minimum_pressure = None
    if minimum_node_pressure_bar is not None:
        minimum_pressure = _finite(minimum_node_pressure_bar, "Minimum node pressure")
        if minimum_pressure <= 0:
            raise ValueError("Minimum node pressure must be positive.")

    maximum_pressure = None
    if maximum_node_pressure_bar is not None:
        maximum_pressure = _finite(maximum_node_pressure_bar, "Maximum node pressure")
        if maximum_pressure <= 0:
            raise ValueError("Maximum node pressure must be positive.")

    minimum_velocity = None
    if minimum_pipe_velocity_m_s is not None:
        minimum_velocity = _finite(minimum_pipe_velocity_m_s, "Minimum pipe velocity")
        if minimum_velocity < 0:
            raise ValueError("Minimum pipe velocity cannot be negative.")

    maximum_velocity = None
    if maximum_pipe_velocity_m_s is not None:
        maximum_velocity = _finite(maximum_pipe_velocity_m_s, "Maximum pipe velocity")
        if maximum_velocity <= 0:
            raise ValueError("Maximum pipe velocity must be positive.")

    if sector_pressure_requirements is None:
        sector_pressure_requirements = []
    if not isinstance(sector_pressure_requirements, (list, tuple)):
        raise ValueError("Sector pressure requirements must be a list or tuple.")

    node_map = {}
    for node in nodes:
        if not isinstance(node, dict) or "id" not in node:
            raise ValueError("Every node must be a dictionary with an id.")
        node_id = node["id"]
        if not isinstance(node_id, (str, int)) or isinstance(node_id, bool):
            raise ValueError("Node ids must be strings or integers.")
        if node_id in node_map:
            raise ValueError("Node ids must be unique.")
        elevation = _finite(node.get("elevation_m", 0.0), "Node elevation")
        demand = _finite(node.get("demand_lph", 0.0), "Node demand")
        if demand < 0:
            raise ValueError("Node demand cannot be negative.")
        node_map[node_id] = {
            "id": node_id, "elevation_m": elevation, "demand_lph": demand
        }

    if root_node_id not in node_map:
        raise ValueError("Root node id does not exist.")
    pipe_map = {}
    children = {node_id: [] for node_id in node_map}
    parent_count = {node_id: 0 for node_id in node_map}
    for pipe in pipes:
        required = ("id", "from_node", "to_node", "length_m", "diameter_m")
        if not isinstance(pipe, dict) or any(key not in pipe for key in required):
            raise ValueError(
                "Every pipe must include id, from_node, to_node, length_m, and diameter_m."
            )
        pipe_id = pipe["id"]
        if not isinstance(pipe_id, (str, int)) or isinstance(pipe_id, bool):
            raise ValueError("Pipe ids must be strings or integers.")
        if pipe_id in pipe_map:
            raise ValueError("Pipe ids must be unique.")
        start, end = pipe["from_node"], pipe["to_node"]
        if start not in node_map or end not in node_map:
            raise ValueError("Every pipe endpoint must reference an existing node.")
        if start == end:
            raise ValueError("A pipe cannot connect a node to itself.")
        length = _finite(pipe["length_m"], "Pipe length")
        diameter = _finite(pipe["diameter_m"], "Pipe diameter")
        coefficient = _finite(
            pipe.get("hazen_williams_c", default_c), "Pipe Hazen-Williams coefficient"
        )
        local_k = _finite(
            pipe.get("local_loss_coefficient", 0.0), "Pipe local-loss coefficient"
        )
        pressure_rating = None
        if pipe.get("maximum_working_pressure_bar") is not None:
            pressure_rating = _finite(
                pipe["maximum_working_pressure_bar"],
                f"Maximum working pressure for pipe {pipe_id!r}",
            )
            if pressure_rating <= 0:
                raise ValueError("Maximum working pressure for a pipe must be positive.")
        if length < 0:
            raise ValueError("Pipe length cannot be negative.")
        if diameter <= 0 or coefficient <= 0:
            raise ValueError("Pipe diameter and Hazen-Williams coefficient must be positive.")
        if local_k < 0:
            raise ValueError("Pipe local-loss coefficient cannot be negative.")
        if parent_count[end] >= 1:
            raise ValueError("Each non-root node must have exactly one upstream pipe.")
        parent_count[end] += 1
        children[start].append((end, pipe_id))
        pipe_map[pipe_id] = {
            "id": pipe_id, "from_node": start, "to_node": end,
            "length_m": length, "diameter_m": diameter,
            "hazen_williams_c": coefficient,
            "local_loss_coefficient": local_k,
            "maximum_working_pressure_bar": pressure_rating,
        }

    if parent_count[root_node_id] != 0:
        raise ValueError("Root node cannot have an upstream pipe.")
    for node_id, count in parent_count.items():
        if node_id != root_node_id and count != 1:
            raise ValueError("Every non-root node must have exactly one upstream pipe.")

    order, queue = [], deque([root_node_id])
    while queue:
        current = queue.popleft()
        order.append(current)
        for child_id, _ in children[current]:
            queue.append(child_id)
    if len(order) != len(node_map):
        raise ValueError("Network must be connected to the root and contain no cycles.")

    downstream_demand = {}
    for node_id in reversed(order):
        total = node_map[node_id]["demand_lph"] + sum(
            downstream_demand[child_id] for child_id, _ in children[node_id]
        )
        if not math.isfinite(total):
            raise ValueError("Calculated downstream demand must be finite.")
        downstream_demand[node_id] = total

    root_elevation = node_map[root_node_id]["elevation_m"]
    root_head = root_pressure / BAR_PER_M_WATER
    if not math.isfinite(root_head):
        raise ValueError("Calculated root pressure head must be finite.")
    root_hgl = root_elevation + root_head
    if not math.isfinite(root_hgl):
        raise ValueError("Calculated root hydraulic grade line must be finite.")
    node_results = {
        root_node_id: {
            "node_id": root_node_id,
            "elevation_m": root_elevation,
            "demand_lph": node_map[root_node_id]["demand_lph"],
            "downstream_demand_lph": downstream_demand[root_node_id],
            "pressure_bar": root_pressure,
            "pressure_head_m": root_head,
            "hydraulic_grade_line_m": root_hgl,
            "cumulative_friction_loss_m": 0.0,
            "cumulative_local_loss_m": 0.0,
            "cumulative_elevation_change_m": 0.0,
        }
    }
    pipe_results = {}
    queue = deque([root_node_id])
    while queue:
        current = queue.popleft()
        current_result = node_results[current]
        for child_id, pipe_id in children[current]:
            pipe = pipe_map[pipe_id]
            flow_lph = downstream_demand[child_id]
            flow_m3_s = flow_lph / LITERS_PER_HOUR_PER_M3_S
            try:
                area = math.pi * pipe["diameter_m"] ** 2 / 4.0
            except OverflowError:
                raise ValueError(
                    f"Calculated cross-sectional area for pipe {pipe_id!r} "
                    "must be finite and positive."
                ) from None
            if not math.isfinite(area) or area <= 0:
                raise ValueError(
                    f"Calculated cross-sectional area for pipe {pipe_id!r} "
                    "must be finite and positive."
                )
            velocity = flow_m3_s / area
            if not math.isfinite(velocity):
                raise ValueError(
                    f"Calculated velocity for pipe {pipe_id!r} must be finite."
                )
            velocity_head = velocity * velocity / (2.0 * GRAVITY_M_S2)
            if not math.isfinite(velocity_head):
                raise ValueError(
                    f"Calculated velocity head for pipe {pipe_id!r} must be finite."
                )
            friction = calculate_hazen_williams_head_loss(
                length_m=pipe["length_m"],
                flow_m3_s=flow_m3_s,
                diameter_m=pipe["diameter_m"],
                hazen_williams_c=pipe["hazen_williams_c"],
            )
            local = calculate_minor_head_loss(
                flow_m3_s=flow_m3_s,
                diameter_m=pipe["diameter_m"],
                loss_coefficient=pipe["local_loss_coefficient"],
            )
            elevation_change = (
                node_map[child_id]["elevation_m"] - node_map[current]["elevation_m"]
            )
            if not math.isfinite(elevation_change):
                raise ValueError(
                    f"Calculated elevation change for pipe {pipe_id!r} "
                    "must be finite."
                )
            total_head_loss = friction + local
            cumulative_friction = (
                current_result["cumulative_friction_loss_m"] + friction
            )
            cumulative_local = (
                current_result["cumulative_local_loss_m"] + local
            )
            cumulative_elevation = (
                current_result["cumulative_elevation_change_m"] + elevation_change
            )
            if not all(math.isfinite(value) for value in (
                total_head_loss, cumulative_friction, cumulative_local,
                cumulative_elevation,
            )):
                raise ValueError(
                    f"Calculated cumulative head losses for pipe {pipe_id!r} "
                    "must be finite."
                )
            child_head = current_result["pressure_head_m"] - total_head_loss - elevation_change
            child_pressure = child_head * BAR_PER_M_WATER
            child_hgl = node_map[child_id]["elevation_m"] + child_head
            from_hgl = current_result["hydraulic_grade_line_m"]
            from_egl = from_hgl + velocity_head
            to_egl = child_hgl + velocity_head
            if not all(math.isfinite(value) for value in (child_hgl, from_egl, to_egl)):
                raise ValueError(
                    f"Calculated grade line for pipe {pipe_id!r} must be finite."
                )
            if not math.isfinite(child_pressure) or child_pressure <= 0:
                raise ValueError(f"Pressure at node {child_id!r} reaches zero or below.")
            cumulative_total_loss = cumulative_friction + cumulative_local
            if not math.isfinite(cumulative_total_loss):
                raise ValueError(
                    f"Calculated cumulative total head loss for pipe {pipe_id!r} "
                    "must be finite."
                )
            pipe_results[pipe_id] = {
                **pipe,
                "flow_lph": flow_lph,
                "flow_m3_s": flow_m3_s,
                "velocity_m_s": velocity,
                "velocity_head_m": velocity_head,
                "from_hydraulic_grade_line_m": from_hgl,
                "to_hydraulic_grade_line_m": child_hgl,
                "from_energy_grade_line_m": from_egl,
                "to_energy_grade_line_m": to_egl,
                "from_pressure_bar": current_result["pressure_bar"],
                "to_pressure_bar": child_pressure,
                "pressure_change_bar": child_pressure - current_result["pressure_bar"],
                "maximum_working_pressure_bar": pipe["maximum_working_pressure_bar"],
                "maximum_operating_pressure_bar": max(
                    current_result["pressure_bar"], child_pressure
                ),
                "pressure_rating_margin_bar": (
                    None if pipe["maximum_working_pressure_bar"] is None
                    else pipe["maximum_working_pressure_bar"] - max(
                        current_result["pressure_bar"], child_pressure
                    )
                ),
                "pressure_rating_compliant": (
                    None if pipe["maximum_working_pressure_bar"] is None
                    else max(current_result["pressure_bar"], child_pressure)
                    <= pipe["maximum_working_pressure_bar"]
                ),
                "elevation_change_m": elevation_change,
                "friction_loss_m": friction,
                "local_loss_m": local,
                "total_head_loss_m": total_head_loss,
                "cumulative_friction_loss_m": cumulative_friction,
                "cumulative_local_loss_m": cumulative_local,
                "cumulative_elevation_change_m": cumulative_elevation,
                "cumulative_total_head_loss_m": cumulative_total_loss,
            }
            node_results[child_id] = {
                "node_id": child_id,
                "elevation_m": node_map[child_id]["elevation_m"],
                "demand_lph": node_map[child_id]["demand_lph"],
                "downstream_demand_lph": downstream_demand[child_id],
                "pressure_bar": child_pressure,
                "pressure_head_m": child_head,
                "hydraulic_grade_line_m": child_hgl,
                "cumulative_friction_loss_m": cumulative_friction,
                "cumulative_local_loss_m": cumulative_local,
                "cumulative_elevation_change_m": cumulative_elevation,
            }
            queue.append(child_id)

    minimum_actual_pressure = min(item["pressure_bar"] for item in node_results.values())
    maximum_actual_pressure = max(item["pressure_bar"] for item in node_results.values())
    minimum_actual_velocity = min((item["velocity_m_s"] for item in pipe_results.values()), default=0.0)
    maximum_actual_velocity = max((item["velocity_m_s"] for item in pipe_results.values()), default=0.0)
    pressure_compliant = None if minimum_pressure is None else minimum_actual_pressure >= minimum_pressure
    maximum_pressure_compliant = None if maximum_pressure is None else maximum_actual_pressure <= maximum_pressure
    minimum_velocity_compliant = None if minimum_velocity is None else minimum_actual_velocity >= minimum_velocity
    velocity_compliant = None if maximum_velocity is None else maximum_actual_velocity <= maximum_velocity
    assessed_criteria = [
        value for value in (
            pressure_compliant, maximum_pressure_compliant,
            minimum_velocity_compliant, velocity_compliant,
        ) if value is not None
    ]
    pipe_pressure_assessments = [
        {
            "pipe_id": item["id"],
            "maximum_working_pressure_bar": item["maximum_working_pressure_bar"],
            "maximum_operating_pressure_bar": item["maximum_operating_pressure_bar"],
            "pressure_rating_margin_bar": item["pressure_rating_margin_bar"],
            "compliant": item["pressure_rating_compliant"],
        }
        for item in pipe_results.values()
        if item["maximum_working_pressure_bar"] is not None
    ]
    pipe_pressure_compliant = (
        all(item["compliant"] for item in pipe_pressure_assessments)
        if pipe_pressure_assessments else None
    )
    if pipe_pressure_compliant is not None:
        assessed_criteria.append(pipe_pressure_compliant)
    hydraulic_compliant = all(assessed_criteria) if assessed_criteria else None
    violations = []
    if pipe_pressure_compliant is False:
        violations.append("pipe_pressure_rating")
    if pressure_compliant is False:
        violations.append("minimum_node_pressure")
    if maximum_pressure_compliant is False:
        violations.append("maximum_node_pressure")
    if minimum_velocity_compliant is False:
        violations.append("minimum_pipe_velocity")
    if velocity_compliant is False:
        violations.append("maximum_pipe_velocity")

    sector_assessments = []
    sector_names = set()
    for index, requirement in enumerate(sector_pressure_requirements, start=1):
        if not isinstance(requirement, dict):
            raise ValueError(f"Sector pressure requirement {index} must be a dictionary.")
        name = requirement.get("name")
        node_id = requirement.get("node_id")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"Sector pressure requirement {index} needs a non-empty name.")
        if name in sector_names:
            raise ValueError(f"Duplicate sector pressure requirement name: {name}.")
        sector_names.add(name)
        if node_id not in node_results:
            raise ValueError(f"Sector '{name}' references an unknown network node.")
        required_pressure = _finite(
            requirement.get("minimum_pressure_bar"),
            f"Minimum pressure for sector '{name}'",
        )
        if required_pressure <= 0:
            raise ValueError(f"Minimum pressure for sector '{name}' must be positive.")
        available_pressure = node_results[node_id]["pressure_bar"]
        required_root_pressure = root_pressure + required_pressure - available_pressure
        if not math.isfinite(required_root_pressure):
            raise ValueError(
                f"Calculated source pressure for sector '{name}' must be finite."
            )
        sector_assessments.append({
            "name": name,
            "node_id": node_id,
            "available_pressure_bar": available_pressure,
            "minimum_required_pressure_bar": required_pressure,
            "pressure_margin_bar": available_pressure - required_pressure,
            "required_root_pressure_bar": required_root_pressure,
            "pressure_compliant": available_pressure + 1e-9 >= required_pressure,
        })
    governing_sector = (
        max(
            sector_assessments,
            key=lambda item: item["required_root_pressure_bar"],
        )
        if sector_assessments else None
    )
    root_pressure_margin = None
    if governing_sector is not None:
        root_pressure_margin = (
            root_pressure - governing_sector["required_root_pressure_bar"]
        )
        if not math.isfinite(root_pressure_margin):
            raise ValueError("Calculated root pressure margin must be finite.")

    root_pressure_requirement = {
        "current_root_pressure_bar": root_pressure,
        "required_root_pressure_bar": (
            governing_sector["required_root_pressure_bar"]
            if governing_sector else None
        ),
        "pressure_margin_bar": root_pressure_margin,
        "governing_sector": (
            governing_sector["name"] if governing_sector else None
        ),
        "all_sector_requirements_met": (
            root_pressure >= governing_sector["required_root_pressure_bar"]
            if governing_sector else None
        ),
        "method": "fixed_demand_pressure_offset_at_design_flow",
    }
    sector_supply_assessment = {
        "sectors": sector_assessments,
        "assessed_sector_count": len(sector_assessments),
        "compliant_sector_count": sum(item["pressure_compliant"] for item in sector_assessments),
        "non_compliant_sector_names": [
            item["name"] for item in sector_assessments if not item["pressure_compliant"]
        ],
        "all_sectors_compliant": (
            all(item["pressure_compliant"] for item in sector_assessments)
            if sector_assessments else None
        ),
    }

    return {
        "method": "steady_state_tree_network_hazen_williams",
        "root_node_id": root_node_id,
        "root_pressure_bar": root_pressure,
        "total_network_demand_lph": downstream_demand[root_node_id],
        "nodes": list(node_results.values()),
        "pipes": list(pipe_results.values()),
        "minimum_node_pressure_bar": minimum_actual_pressure,
        "maximum_node_pressure_bar": maximum_actual_pressure,
        "minimum_pipe_velocity_m_s": minimum_actual_velocity,
        "maximum_pipe_velocity_m_s": maximum_actual_velocity,
        "pipe_pressure_assessments": pipe_pressure_assessments,
        "non_compliant_pipe_pressure_count": sum(
            item["compliant"] is False for item in pipe_pressure_assessments
        ),
        "sector_supply_assessment": sector_supply_assessment,
        "root_pressure_requirement": root_pressure_requirement,
        "hydraulic_criteria": {
            "minimum_node_pressure_bar": minimum_pressure,
            "maximum_node_pressure_bar": maximum_pressure,
            "minimum_pipe_velocity_m_s": minimum_velocity,
            "maximum_pipe_velocity_m_s": maximum_velocity,
            "pressure_compliant": pressure_compliant,
            "maximum_pressure_compliant": maximum_pressure_compliant,
            "minimum_velocity_compliant": minimum_velocity_compliant,
            "velocity_compliant": velocity_compliant,
            "pipe_pressure_compliant": pipe_pressure_compliant,
            "pipe_pressure_assessments": pipe_pressure_assessments,
            "overall_compliant": hydraulic_compliant,
            "violations": violations,
        },
        "assumptions": [
            "Steady-state flow with user-specified demand at each node.",
            "The pipe layout is a connected, directed tree with one upstream pipe per non-root node.",
            "Each pipe flow equals the sum of all downstream node demands.",
            "Hazen-Williams friction and K-factor local losses are calculated for each pipe.",
            "Node pressure accounts for cumulative pipe losses and elevation changes.",
            "Hydraulic and energy grade lines are reported per node and pipe; pipe energy grade uses the pipe velocity head at both ends.",
            "Closed loops, pressure-dependent emitter discharge, valves, and pump operating points are not solved.",
        ],
    }
