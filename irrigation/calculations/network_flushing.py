"""Flushing demand planning for networks with non-identical pipe segments."""

import math

from .dripline_flushing import _positive_finite


def calculate_network_flushing_plan(segments, available_flow_lph=None):
    """Aggregate flushing demand for a list of different pipe segments.

    Each segment requires internal_diameter_m, length_m, and
    flushing_velocity_m_s. pipe_volume_exchanges defaults to 2.0.
    Sequential operation flushes segments one after another. Simultaneous
    operation assumes all segment outlets are open at once.
    """
    if not isinstance(segments, (list, tuple)) or not segments:
        raise ValueError("Segments must be a non-empty list or tuple.")

    available_flow = None
    if available_flow_lph is not None:
        available_flow = _positive_finite(available_flow_lph, "Available flushing flow")

    results = []
    names = set()
    for index, segment in enumerate(segments):
        if not isinstance(segment, dict):
            raise ValueError(f"Segment {index + 1} must be a mapping.")
        name = segment.get("name", f"segment_{index + 1}")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"Segment {index + 1} name must be non-empty.")
        name = name.strip()
        if name in names:
            raise ValueError("Segment names must be unique.")
        names.add(name)

        diameter = _positive_finite(segment.get("internal_diameter_m"), f"{name} internal diameter")
        length = _positive_finite(segment.get("length_m"), f"{name} length")
        velocity = _positive_finite(segment.get("flushing_velocity_m_s"), f"{name} flushing velocity")
        exchanges = _positive_finite(segment.get("pipe_volume_exchanges", 2.0), f"{name} pipe-volume exchanges")

        try:
            area = math.pi * diameter ** 2 / 4.0
            pipe_volume_l = area * length * 1000.0
            flow_lph = velocity * area * 3_600_000.0
            water_volume_l = pipe_volume_l * exchanges
            runtime_minutes = exchanges * length / velocity / 60.0
        except (OverflowError, ZeroDivisionError):
            raise ValueError(f"{name} flushing calculation produced an invalid result.") from None

        values = (area, pipe_volume_l, flow_lph, water_volume_l, runtime_minutes)
        if not all(math.isfinite(value) and value > 0 for value in values):
            raise ValueError(f"{name} flushing calculation produced a non-finite result.")

        results.append({
            "name": name,
            "internal_diameter_m": diameter,
            "length_m": length,
            "flushing_velocity_m_s": velocity,
            "pipe_volume_exchanges": exchanges,
            "internal_pipe_volume_l": pipe_volume_l,
            "required_flushing_flow_lph": flow_lph,
            "flushing_water_volume_l": water_volume_l,
            "estimated_runtime_minutes": runtime_minutes,
            "source_flow_available": None if available_flow is None else available_flow >= flow_lph,
        })

    total_volume_l = sum(item["flushing_water_volume_l"] for item in results)
    sequential_time = sum(item["estimated_runtime_minutes"] for item in results)
    simultaneous_flow = sum(item["required_flushing_flow_lph"] for item in results)
    simultaneous_time = max(item["estimated_runtime_minutes"] for item in results)
    totals = (total_volume_l, sequential_time, simultaneous_flow, simultaneous_time)
    if not all(math.isfinite(value) for value in totals):
        raise ValueError("Network flushing totals are not finite.")

    return {
        "segments": results,
        "network_totals": {
            "total_flushing_water_volume_l": total_volume_l,
            "total_flushing_water_volume_m3": total_volume_l / 1000.0,
            "sequential_runtime_minutes": sequential_time,
            "simultaneous_required_flow_lph": simultaneous_flow,
            "simultaneous_runtime_minutes": simultaneous_time,
        },
        "source_capacity": None if available_flow is None else {
            "available_flow_lph": available_flow,
            "all_segments_individually_feasible": all(item["source_flow_available"] for item in results),
            "all_segments_simultaneously_feasible": available_flow >= simultaneous_flow,
            "segments_exceeding_available_flow": [
                item["name"] for item in results if not item["source_flow_available"]
            ],
        },
        "limitations": [
            "Each segment is treated as a full circular pipe with uniform internal diameter and selected flushing velocity.",
            "Sequential runtime is the sum of segment runtimes. Simultaneous operation assumes all segment flows are available together.",
            "Does not calculate pressure at flushing outlets, valve losses, sediment transport, or a valve-by-valve sequence.",
            "Select flushing velocities and volume exchanges from project requirements and manufacturer guidance.",
        ],
    }
