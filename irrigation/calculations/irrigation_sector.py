"""
Integrated hydraulic analysis for a sector of parallel drip laterals.

Pressure-compensating emitters use the configured nominal flow model.
Non-compensating emitters are solved from manufacturer q = k H^x data.
For non-compensating sectors, lateral withdrawals and manifold pressures
are iterated together because each lateral's demand affects downstream
manifold pressure and therefore every lateral's emitter discharge.
"""

import math

from .emitter_pressure import (
    EmitterPressureRange,
    analyze_dripline_emitter_pressures,
    analyze_non_compensating_dripline,
    analyze_emitter_pressure_distribution,
    analyze_emitter_flow_distribution,
)
from .flow import calculate_total_flow
from .manifold import (
    calculate_manifold_head_loss,
    calculate_manifold_hydraulic_profile,
    calculate_manifold_total_flow,
    calculate_pressure_at_each_lateral_takeoff,
    calculate_manifold_profile_for_lateral_flows,
)


def analyze_irrigation_sector(
    number_of_laterals: int,
    emitters_per_lateral: int,
    emitter_flow_lph: float,
    lateral_length_m: float,
    lateral_diameter_m: float,
    manifold_length_m: float,
    manifold_diameter_m: float,
    inlet_pressure_bar: float,
    pressure_range: EmitterPressureRange,
    hazen_williams_c: float = 150,
    lateral_takeoff_elevations_m: list | None = None,
    emitter_elevations_m: list | None = None,
    lateral_lengths_m: list | None = None,
    emitter_type: str = "pressure_compensating",
    reference_emitter_flow_lph: float | None = None,
    reference_emitter_pressure_bar: float | None = None,
    discharge_exponent: float | None = None,
    manifold_flow_tolerance_percent: float = 0.01,
    manifold_max_iterations: int = 100,
) -> dict:
    """
    Analyze manifold pressure and every emitter in a parallel-lateral sector.

    emitter_type is either "pressure_compensating" or "non_compensating".
    Non-compensating emitters require manufacturer reference flow, reference
    pressure, and discharge exponent. If reference_emitter_flow_lph is omitted,
    emitter_flow_lph supplies the manufacturer's reference flow.

    The non-compensating calculation iterates the lateral emitter solver and
    the manifold flow profile until total lateral withdrawals stabilize.
    """
    if not isinstance(pressure_range, EmitterPressureRange):
        raise ValueError("Invalid emitter pressure range.")
    if emitter_type not in ("pressure_compensating", "non_compensating"):
        raise ValueError(
            "Emitter type must be 'pressure_compensating' or 'non_compensating'."
        )
    if (
        not isinstance(number_of_laterals, int)
        or isinstance(number_of_laterals, bool)
        or number_of_laterals <= 0
    ):
        raise ValueError("Number of laterals must be a positive integer.")
    if (
        not isinstance(emitters_per_lateral, int)
        or isinstance(emitters_per_lateral, bool)
        or emitters_per_lateral <= 0
    ):
        raise ValueError("Emitters per lateral must be a positive integer.")

    if lateral_lengths_m is None:
        effective_lateral_lengths = [lateral_length_m] * number_of_laterals
    else:
        if (
            not isinstance(lateral_lengths_m, (list, tuple))
            or len(lateral_lengths_m) != number_of_laterals
        ):
            raise ValueError(
                "Lateral lengths must contain one value per lateral."
            )
        effective_lateral_lengths = []
        for length in lateral_lengths_m:
            if (
                not isinstance(length, (int, float))
                or isinstance(length, bool)
            ):
                raise ValueError(
                    "Every lateral length must be a positive finite number."
                )
            try:
                length = float(length)
            except (TypeError, ValueError, OverflowError):
                raise ValueError(
                    "Every lateral length must be a positive finite number."
                ) from None
            if not math.isfinite(length) or length <= 0:
                raise ValueError(
                    "Every lateral length must be a positive finite number."
                )
            effective_lateral_lengths.append(length)

    all_emitter_pressures_bar = []
    laterals = []
    emitter_flows_lph = []

    if emitter_type == "pressure_compensating":
        lateral_flow_lph = calculate_total_flow(
            number_of_drippers=emitters_per_lateral,
            flow_per_dripper_lph=emitter_flow_lph,
        )
        total_flow_lph = calculate_manifold_total_flow(
            number_of_laterals=number_of_laterals,
            lateral_flow_lph=lateral_flow_lph,
        )
        manifold_head_loss_m = calculate_manifold_head_loss(
            length_m=manifold_length_m,
            number_of_laterals=number_of_laterals,
            lateral_flow_lph=lateral_flow_lph,
            diameter_m=manifold_diameter_m,
            hazen_williams_c=hazen_williams_c,
        )
        manifold_segments = calculate_manifold_hydraulic_profile(
            length_m=manifold_length_m,
            number_of_laterals=number_of_laterals,
            lateral_flow_lph=lateral_flow_lph,
            diameter_m=manifold_diameter_m,
            hazen_williams_c=hazen_williams_c,
        )
        lateral_inlet_pressures_bar = calculate_pressure_at_each_lateral_takeoff(
            inlet_pressure_bar=inlet_pressure_bar,
            length_m=manifold_length_m,
            number_of_laterals=number_of_laterals,
            lateral_flow_lph=lateral_flow_lph,
            diameter_m=manifold_diameter_m,
            hazen_williams_c=hazen_williams_c,
            takeoff_elevations_m=lateral_takeoff_elevations_m,
        )
        for index, (lateral_inlet_pressure_bar, lateral_length) in enumerate(
            zip(lateral_inlet_pressures_bar, effective_lateral_lengths),
            start=1,
        ):
            lateral_result = analyze_dripline_emitter_pressures(
                inlet_pressure_bar=lateral_inlet_pressure_bar,
                length_m=lateral_length,
                number_of_emitters=emitters_per_lateral,
                emitter_flow_lph=emitter_flow_lph,
                diameter_m=lateral_diameter_m,
                pressure_range=pressure_range,
                hazen_williams_c=hazen_williams_c,
                emitter_elevations_m=emitter_elevations_m,
            )
            all_emitter_pressures_bar.extend(
                lateral_result["emitter_pressures_bar"]
            )
            laterals.append({
                "lateral_number": index,
                "length_m": lateral_length,
                "emitter_type": emitter_type,
                **lateral_result,
            })
        emitter_flows_lph = [
            emitter_flow_lph
        ] * (number_of_laterals * emitters_per_lateral)
        lateral_flows_lph = [lateral_flow_lph] * number_of_laterals
        manifold_iterations = 1
        manifold_converged = True
    else:
        reference_flow = (
            emitter_flow_lph
            if reference_emitter_flow_lph is None
            else reference_emitter_flow_lph
        )
        if reference_emitter_pressure_bar is None or discharge_exponent is None:
            raise ValueError(
                "Non-compensating emitters require manufacturer reference "
                "pressure and discharge exponent."
            )
        if (
            not isinstance(manifold_flow_tolerance_percent, (int, float))
            or isinstance(manifold_flow_tolerance_percent, bool)
            or not math.isfinite(manifold_flow_tolerance_percent)
            or manifold_flow_tolerance_percent <= 0
        ):
            raise ValueError(
                "Manifold flow tolerance must be a positive finite percentage."
            )
        if (
            not isinstance(manifold_max_iterations, int)
            or isinstance(manifold_max_iterations, bool)
            or manifold_max_iterations <= 0
        ):
            raise ValueError("Manifold maximum iterations must be a positive integer.")

        initial_lateral_flow = calculate_total_flow(
            number_of_drippers=emitters_per_lateral,
            flow_per_dripper_lph=reference_flow,
        )
        lateral_flows_lph = [initial_lateral_flow] * number_of_laterals
        manifold_converged = False
        lateral_results = []

        for manifold_iterations in range(1, manifold_max_iterations + 1):
            manifold_state = calculate_manifold_profile_for_lateral_flows(
                length_m=manifold_length_m,
                lateral_flows_lph=lateral_flows_lph,
                diameter_m=manifold_diameter_m,
                hazen_williams_c=hazen_williams_c,
                inlet_pressure_bar=inlet_pressure_bar,
                takeoff_elevations_m=lateral_takeoff_elevations_m,
            )
            lateral_results = [
                analyze_non_compensating_dripline(
                    inlet_pressure_bar=takeoff_pressure,
                    length_m=lateral_length,
                    number_of_emitters=emitters_per_lateral,
                    reference_flow_lph=reference_flow,
                    reference_pressure_bar=reference_emitter_pressure_bar,
                    discharge_exponent=discharge_exponent,
                    diameter_m=lateral_diameter_m,
                    hazen_williams_c=hazen_williams_c,
                    emitter_elevations_m=emitter_elevations_m,
                )
                for takeoff_pressure, lateral_length in zip(
                    manifold_state["lateral_inlet_pressures_bar"],
                    effective_lateral_lengths,
                )
            ]
            updated_flows = [
                result["total_flow_lph"] for result in lateral_results
            ]
            relative_change_percent = max(
                abs(updated - previous) / max(updated, 1e-12) * 100.0
                for updated, previous in zip(updated_flows, lateral_flows_lph)
            )
            if relative_change_percent <= manifold_flow_tolerance_percent:
                lateral_flows_lph = updated_flows
                manifold_converged = True
                break
            lateral_flows_lph = [
                0.5 * previous + 0.5 * updated
                for previous, updated in zip(lateral_flows_lph, updated_flows)
            ]

        if not manifold_converged:
            raise ValueError(
                "Coupled lateral and manifold flow calculation did not converge "
                f"within {manifold_max_iterations} iterations."
            )

        manifold_state = calculate_manifold_profile_for_lateral_flows(
            length_m=manifold_length_m,
            lateral_flows_lph=lateral_flows_lph,
            diameter_m=manifold_diameter_m,
            hazen_williams_c=hazen_williams_c,
            inlet_pressure_bar=inlet_pressure_bar,
            takeoff_elevations_m=lateral_takeoff_elevations_m,
        )
        lateral_inlet_pressures_bar = manifold_state[
            "lateral_inlet_pressures_bar"
        ]
        lateral_results = [
            analyze_non_compensating_dripline(
                inlet_pressure_bar=takeoff_pressure,
                length_m=lateral_length,
                number_of_emitters=emitters_per_lateral,
                reference_flow_lph=reference_flow,
                reference_pressure_bar=reference_emitter_pressure_bar,
                discharge_exponent=discharge_exponent,
                diameter_m=lateral_diameter_m,
                hazen_williams_c=hazen_williams_c,
                emitter_elevations_m=emitter_elevations_m,
            )
            for takeoff_pressure, lateral_length in zip(
                lateral_inlet_pressures_bar, effective_lateral_lengths
            )
        ]
        lateral_flows_lph = [
            result["total_flow_lph"] for result in lateral_results
        ]
        total_flow_lph = sum(lateral_flows_lph)
        lateral_flow_lph = total_flow_lph / number_of_laterals
        manifold_head_loss_m = manifold_state["total_head_loss_m"]
        manifold_segments = manifold_state["segment_profile"]
        for index, (takeoff_pressure, lateral_length, solver_result) in enumerate(
            zip(
                lateral_inlet_pressures_bar,
                effective_lateral_lengths,
                lateral_results,
            ),
            start=1,
        ):
            pressure_distribution = analyze_emitter_pressure_distribution(
                solver_result["emitter_pressures_bar"], pressure_range
            )
            lateral_result = {
                "inlet_pressure_bar": takeoff_pressure,
                "outlet_pressure_bar": solver_result["outlet_pressure_bar"],
                "head_loss_m": solver_result["head_loss_m"],
                "pressure_head_change_m": (
                    takeoff_pressure - solver_result["outlet_pressure_bar"]
                ) / 0.0980665,
                "emitter_pressures_bar": solver_result["emitter_pressures_bar"],
                "inlet_within_range": (
                    pressure_range.minimum_bar
                    <= takeoff_pressure
                    <= pressure_range.maximum_bar
                ),
                **pressure_distribution,
                "all_pressures_within_range": (
                    pressure_range.minimum_bar <= takeoff_pressure
                    <= pressure_range.maximum_bar
                    and pressure_distribution["all_emitters_within_range"]
                ),
                "emitter_flows_lph": solver_result["emitter_flows_lph"],
                "segment_flows_lph": solver_result["segment_flows_lph"],
                "segment_head_losses_m": solver_result["segment_head_losses_m"],
                "total_flow_lph": solver_result["total_flow_lph"],
                "iterations": solver_result["iterations"],
                "converged": solver_result["converged"],
                "minimum_flow_lph": solver_result["minimum_flow_lph"],
                "maximum_flow_lph": solver_result["maximum_flow_lph"],
                "mean_flow_lph": solver_result["mean_flow_lph"],
                "low_quarter_distribution_uniformity_percentage": (
                    solver_result["low_quarter_distribution_uniformity_percentage"]
                ),
                "minimum_to_maximum_flow_ratio_percentage": (
                    solver_result["minimum_to_maximum_flow_ratio_percentage"]
                ),
                "manufacturer_pressure_specification": {
                    "status": (
                        "verified"
                        if pressure_range.manufacturer_verified
                        else "unverified_user_supplied"
                        if any((
                            pressure_range.manufacturer_name,
                            pressure_range.emitter_model,
                            pressure_range.datasheet_reference,
                        ))
                        else "not_provided"
                    ),
                    "manufacturer_name": pressure_range.manufacturer_name,
                    "emitter_model": pressure_range.emitter_model,
                    "datasheet_reference": pressure_range.datasheet_reference,
                    "minimum_operating_pressure_bar": pressure_range.minimum_bar,
                    "maximum_operating_pressure_bar": pressure_range.maximum_bar,
                    "limits_confirmed_against_manufacturer_datasheet": (
                        pressure_range.manufacturer_verified
                    ),
                },
            }
            all_emitter_pressures_bar.extend(
                solver_result["emitter_pressures_bar"]
            )
            emitter_flows_lph.extend(solver_result["emitter_flows_lph"])
            laterals.append({
                "lateral_number": index,
                "length_m": lateral_length,
                "emitter_type": emitter_type,
                **lateral_result,
            })

        # Use the converged, recomputed lateral withdrawals for the final
        # manifold profile so the reported mass balance matches lateral data.
        manifold_state = calculate_manifold_profile_for_lateral_flows(
            length_m=manifold_length_m,
            lateral_flows_lph=lateral_flows_lph,
            diameter_m=manifold_diameter_m,
            hazen_williams_c=hazen_williams_c,
            inlet_pressure_bar=inlet_pressure_bar,
            takeoff_elevations_m=lateral_takeoff_elevations_m,
        )
        lateral_inlet_pressures_bar = manifold_state[
            "lateral_inlet_pressures_bar"
        ]
        manifold_head_loss_m = manifold_state["total_head_loss_m"]
        manifold_segments = manifold_state["segment_profile"]
        total_flow_lph = sum(lateral_flows_lph)
        lateral_flow_lph = total_flow_lph / number_of_laterals

    total_emitters = len(all_emitter_pressures_bar)
    lateral_inlet_pressures = [
        lateral["inlet_pressure_bar"] for lateral in laterals
    ]
    lateral_outlet_pressures = [
        lateral["outlet_pressure_bar"] for lateral in laterals
    ]
    lateral_head_losses = [
        lateral["head_loss_m"] for lateral in laterals
    ]
    emitters_within_range = sum(
        pressure_range.minimum_bar <= pressure <= pressure_range.maximum_bar
        for pressure in all_emitter_pressures_bar
    )
    emitters_outside_range = total_emitters - emitters_within_range
    compliance_percentage = emitters_within_range / total_emitters * 100.0

    result = {
        "emitter_type": emitter_type,
        "inlet_pressure_bar": inlet_pressure_bar,
        "total_flow_lph": total_flow_lph,
        "lateral_flow_lph": lateral_flow_lph,
        "lateral_flows_lph": lateral_flows_lph,
        "manifold_head_loss_m": manifold_head_loss_m,
        "manifold_segments": manifold_segments,
        "lateral_inlet_pressures_bar": lateral_inlet_pressures_bar,
        "minimum_lateral_inlet_pressure_bar": min(lateral_inlet_pressures),
        "maximum_lateral_inlet_pressure_bar": max(lateral_inlet_pressures),
        "minimum_lateral_outlet_pressure_bar": min(lateral_outlet_pressures),
        "maximum_lateral_outlet_pressure_bar": max(lateral_outlet_pressures),
        "minimum_lateral_head_loss_m": min(lateral_head_losses),
        "maximum_lateral_head_loss_m": max(lateral_head_losses),
        "laterals": laterals,
        "total_emitters": total_emitters,
        "emitters_within_range": emitters_within_range,
        "emitters_outside_range": emitters_outside_range,
        "minimum_emitter_pressure_bar": min(all_emitter_pressures_bar),
        "maximum_emitter_pressure_bar": max(all_emitter_pressures_bar),
        "compliance_percentage": compliance_percentage,
        "all_emitters_within_range": emitters_within_range == total_emitters,
        "manufacturer_pressure_specification": laterals[0][
            "manufacturer_pressure_specification"
        ],
    }
    if emitter_type == "non_compensating":
        flow_distribution = analyze_emitter_flow_distribution(emitter_flows_lph)
        result.update({
            "emitter_flows_lph": emitter_flows_lph,
            "emitter_flow_distribution": flow_distribution,
            "manifold_iterations": manifold_iterations,
            "manifold_converged": manifold_converged,
            "manifold_flow_tolerance_percent": manifold_flow_tolerance_percent,
            "manifold_max_iterations": manifold_max_iterations,
        })
    return result
