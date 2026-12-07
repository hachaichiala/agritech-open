"""Tests for dashboard adapters over the existing irrigation workflows."""

import pytest

from irrigation.gui import (
    build_design_payload,
    load_example_payload,
    run_complete_plan,
    run_workflow,
)


@pytest.mark.parametrize(
    "workflow",
    ["design", "complete-plan", "network", "network-pump", "crop-salinity-plan", "water-quality", "soil-water-plan", "pipe-decision"],
)
def test_dashboard_runs_maintained_examples_through_existing_engines(workflow):
    payload = load_example_payload(workflow)
    output = run_workflow(payload, workflow=workflow, language="fr")

    assert output["workflow"] == workflow
    assert output["result"]
    if workflow == "complete-plan":
        assert output["result"]["sector_design"]
        assert output["report"]["language"] == "fr"
        assert 'lang="fr" dir="ltr"' in output["report"]["html"]
        assert output["report"]["sector_count"] == len(payload["sectors"])
    elif workflow == "pipe-decision":
        assert output["report"]["language"] == "fr"
        assert output["report"]["alternatives"]
        assert output["report"]["html"].startswith("<!doctype html>")
    else:
        assert output["report"] is None


def test_dashboard_complete_plan_adapter_remains_available():
    output = run_complete_plan(load_example_payload(), language="en")

    assert output["result"]["sector_design"]
    assert output["report"]["language"] == "en"
    assert 'lang="en" dir="ltr"' in output["report"]["html"]


def test_dashboard_rejects_non_object_payload():
    with pytest.raises(ValueError, match="JSON object"):
        run_workflow([], workflow="network")


def test_dashboard_rejects_unknown_workflow():
    with pytest.raises(ValueError, match="Unsupported dashboard workflow"):
        load_example_payload("unknown")


def test_design_form_payload_updates_geometry_and_preserves_pump_curve():
    base = load_example_payload("design")
    original_pump = base["pump_data"]
    payload = build_design_payload(
        base,
        number_of_laterals=12,
        emitters_per_lateral=24,
        emitter_flow_lph=8.0,
        lateral_length_m=45.0,
        lateral_diameter_m=0.02,
        manifold_length_m=22.0,
        manifold_diameter_m=0.05,
        inlet_pressure_bar=1.8,
        static_elevation_difference_m=4.0,
        upstream_pipe_length_m=35.0,
        upstream_pipe_diameter_m=0.05,
    )
    assert payload["sector_parameters"]["number_of_laterals"] == 12
    assert payload["sector_parameters"]["emitter_flow_lph"] == 8.0
    assert payload["upstream_system_parameters"]["static_elevation_difference_m"] == 4.0
    assert payload["pump_data"] == original_pump
    assert base["sector_parameters"]["number_of_laterals"] == 10

