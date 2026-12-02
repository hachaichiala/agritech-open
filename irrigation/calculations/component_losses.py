"""
Pressure-loss calculations for irrigation filtration and treatment components.
"""


def _finite_number(value) -> bool:
    import math

    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def calculate_component_head_loss(
    flow_lph: float,
    rated_flow_lph: float,
    reference_head_loss_m: float,
    exponent: float = 2.0,
) -> dict:
    """
    Estimate component head loss from a manufacturer's reference point.

    Model: h = h_ref * (Q / Q_ref) ** exponent.
    Use the reference point and exponent from the component manufacturer.
    """
    values = (
        ("Flow", flow_lph),
        ("Rated flow", rated_flow_lph),
        ("Reference head loss", reference_head_loss_m),
        ("Exponent", exponent),
    )
    for name, value in values:
        if not _finite_number(value):
            raise ValueError(f"{name} must be a finite number.")

    if flow_lph < 0:
        raise ValueError("Flow must be non-negative.")
    if rated_flow_lph <= 0:
        raise ValueError("Rated flow must be positive.")
    if reference_head_loss_m < 0:
        raise ValueError("Reference head loss must be non-negative.")
    if exponent <= 0:
        raise ValueError("Exponent must be positive.")

    flow_ratio = flow_lph / rated_flow_lph
    head_loss_m = reference_head_loss_m * flow_ratio**exponent

    return {
        "flow_lph": flow_lph,
        "rated_flow_lph": rated_flow_lph,
        "reference_head_loss_m": reference_head_loss_m,
        "exponent": exponent,
        "flow_ratio": flow_ratio,
        "estimated_head_loss_m": head_loss_m,
        "estimated_pressure_loss_bar": head_loss_m / 10.197162,
        "limitations": [
            "The reference flow and head loss must come from the selected component manufacturer's data.",
            "The power-law estimate is valid only over the manufacturer's stated operating range.",
            "Does not model clogging, backwashing, valve position, or transient conditions.",
        ],
    }


def calculate_filtration_train_head_loss(
    flow_lph: float,
    components: list[dict],
) -> dict:
    """
    Sum component losses in a series filtration/treatment train.

    Each component mapping requires name, rated_flow_lph, and
    reference_head_loss_m. Optional exponent defaults to 2.0.
    """
    if not _finite_number(flow_lph) or flow_lph <= 0:
        raise ValueError("Flow must be a finite positive number.")
    if not isinstance(components, list) or not components:
        raise ValueError("Components must be a non-empty list.")

    results = []
    total_loss_m = 0.0
    for index, component in enumerate(components):
        if not isinstance(component, dict):
            raise ValueError(f"Component {index} must be a mapping.")
        name = component.get("name", f"component_{index + 1}")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"Component {index} name must be a non-empty string.")
        if "rated_flow_lph" not in component:
            raise ValueError(f"Component {name} requires rated_flow_lph.")
        if "reference_head_loss_m" not in component:
            raise ValueError(f"Component {name} requires reference_head_loss_m.")

        result = calculate_component_head_loss(
            flow_lph=flow_lph,
            rated_flow_lph=component["rated_flow_lph"],
            reference_head_loss_m=component["reference_head_loss_m"],
            exponent=component.get("exponent", 2.0),
        )
        total_loss_m += result["estimated_head_loss_m"]
        results.append({"name": name, **result})

    return {
        "flow_lph": flow_lph,
        "components": results,
        "total_head_loss_m": total_loss_m,
        "total_pressure_loss_bar": total_loss_m / 10.197162,
        "component_count": len(results),
        "arrangement": "series",
        "limitations": [
            "All listed components are assumed to carry the same flow in series.",
            "Use manufacturer clean/dirty pressure-loss curves at the actual flow.",
            "Do not add these losses twice if already included in an upstream system-loss input.",
        ],
    }
