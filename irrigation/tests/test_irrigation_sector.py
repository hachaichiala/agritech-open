import pytest

from irrigation.calculations.emitter_pressure import EmitterPressureRange
from irrigation.calculations.irrigation_sector import analyze_irrigation_sector


def _reference_sector(**overrides):
    values = {
        "number_of_laterals": 4,
        "emitters_per_lateral": 3,
        "emitter_flow_lph": 8,
        "lateral_length_m": 20,
        "lateral_diameter_m": 0.016,
        "manifold_length_m": 30,
        "manifold_diameter_m": 0.04,
        "inlet_pressure_bar": 2.0,
        "pressure_range": EmitterPressureRange(1.0, 4.0),
        "hazen_williams_c": 150,
    }
    values.update(overrides)
    return analyze_irrigation_sector(**values)


def test_sector_total_flow_and_emitter_count():
    result = _reference_sector()

    assert result["lateral_flow_lph"] == pytest.approx(24)
    assert result["total_flow_lph"] == pytest.approx(96)
    assert result["total_emitters"] == 12


def test_sector_calculates_distinct_pressure_at_each_lateral_inlet():
    result = _reference_sector()

    pressures = result["lateral_inlet_pressures_bar"]
    assert len(pressures) == 4
    assert all(pressure > 0 for pressure in pressures)
    assert all(
        earlier > later
        for earlier, later in zip(pressures, pressures[1:])
    )


def test_sector_analyzes_each_lateral_at_its_own_inlet_pressure():
    result = _reference_sector()

    for lateral, expected_inlet_pressure in zip(
        result["laterals"],
        result["lateral_inlet_pressures_bar"],
    ):
        assert lateral["inlet_pressure_bar"] == pytest.approx(
            expected_inlet_pressure
        )
        assert len(lateral["emitter_pressures_bar"]) == 3


def test_sector_aggregates_emitter_pressure_compliance():
    result = _reference_sector()

    lateral_pressures = [
        pressure
        for lateral in result["laterals"]
        for pressure in lateral["emitter_pressures_bar"]
    ]
    expected_within = sum(
        1.0 <= pressure <= 4.0 for pressure in lateral_pressures
    )

    assert result["emitters_within_range"] == expected_within
    assert result["emitters_outside_range"] == 12 - expected_within
    assert result["minimum_emitter_pressure_bar"] == pytest.approx(
        min(lateral_pressures)
    )
    assert result["maximum_emitter_pressure_bar"] == pytest.approx(
        max(lateral_pressures)
    )
    assert result["compliance_percentage"] == pytest.approx(
        expected_within / 12 * 100
    )


def test_sector_reports_lateral_pressure_and_head_loss_ranges():
    result = _reference_sector()
    laterals = result["laterals"]

    inlet_pressures = [
        lateral["inlet_pressure_bar"] for lateral in laterals
    ]
    outlet_pressures = [
        lateral["outlet_pressure_bar"] for lateral in laterals
    ]
    head_losses = [
        lateral["head_loss_m"] for lateral in laterals
    ]

    assert result["minimum_lateral_inlet_pressure_bar"] == pytest.approx(
        min(inlet_pressures)
    )
    assert result["maximum_lateral_inlet_pressure_bar"] == pytest.approx(
        max(inlet_pressures)
    )
    assert result["minimum_lateral_outlet_pressure_bar"] == pytest.approx(
        min(outlet_pressures)
    )
    assert result["maximum_lateral_outlet_pressure_bar"] == pytest.approx(
        max(outlet_pressures)
    )
    assert result["minimum_lateral_head_loss_m"] == pytest.approx(
        min(head_losses)
    )
    assert result["maximum_lateral_head_loss_m"] == pytest.approx(
        max(head_losses)
    )


def test_sector_reports_manifold_head_loss():
    from irrigation.calculations.manifold import calculate_manifold_head_loss

    result = _reference_sector()
    expected = calculate_manifold_head_loss(
        length_m=30,
        number_of_laterals=4,
        lateral_flow_lph=24,
        diameter_m=0.04,
        hazen_williams_c=150,
    )

    assert result["manifold_head_loss_m"] == pytest.approx(expected)


def test_sector_accepts_custom_emitter_pressure_range():
    result = _reference_sector(
        pressure_range=EmitterPressureRange(0.5, 2.5)
    )

    assert result["total_emitters"] == 12
    assert isinstance(result["all_emitters_within_range"], bool)


def test_sector_rejects_invalid_pressure_range():
    with pytest.raises(ValueError, match="Invalid emitter pressure range"):
        _reference_sector(pressure_range=None)


@pytest.mark.parametrize(
    "overrides",
    [
        {"number_of_laterals": 0},
        {"emitters_per_lateral": 0},
        {"emitter_flow_lph": 0},
        {"lateral_length_m": 0},
        {"lateral_diameter_m": 0},
        {"manifold_length_m": 0},
        {"manifold_diameter_m": 0},
        {"inlet_pressure_bar": 0},
    ],
)
def test_sector_rejects_invalid_hydraulic_inputs(overrides):
    with pytest.raises(ValueError):
        _reference_sector(**overrides)


def test_sector_rejects_pressure_below_zero_at_lateral_or_emitter():
    with pytest.raises(ValueError, match="pressure reaches zero or below"):
        _reference_sector(inlet_pressure_bar=1e-12)


def test_sector_integrates_manifold_and_lateral_elevation_profiles():
    flat = _reference_sector()
    sloped = _reference_sector(
        lateral_takeoff_elevations_m=[0.0, 0.5, 1.0, 1.5],
        emitter_elevations_m=[0.0, 0.25, 0.5],
    )

    assert sloped["manifold_head_loss_m"] == pytest.approx(
        flat["manifold_head_loss_m"]
    )
    assert sloped["lateral_inlet_pressures_bar"][0] == pytest.approx(
        flat["lateral_inlet_pressures_bar"][0]
    )
    assert sloped["lateral_inlet_pressures_bar"][-1] < (
        flat["lateral_inlet_pressures_bar"][-1]
    )
    assert sloped["laterals"][-1]["outlet_pressure_bar"] < (
        flat["laterals"][-1]["outlet_pressure_bar"]
    )



def test_sector_supports_individual_lateral_lengths():
    result = _reference_sector(lateral_lengths_m=[10, 15, 20, 25])

    assert [item["length_m"] for item in result["laterals"]] == [
        10, 15, 20, 25
    ]
    losses = [item["head_loss_m"] for item in result["laterals"]]
    assert losses[0] < losses[1] < losses[2] < losses[3]
    assert result["total_flow_lph"] == pytest.approx(96)


def test_sector_rejects_lateral_length_count_mismatch():
    with pytest.raises(ValueError, match="one value per lateral"):
        _reference_sector(lateral_lengths_m=[10, 15])



def test_sector_exposes_manifold_segment_hydraulic_profile():
    result = _reference_sector()
    segments = result["manifold_segments"]

    assert len(segments) == 4
    assert [segment["flow_lph"] for segment in segments] == [96, 72, 48, 24]
    assert segments[-1]["cumulative_friction_loss_m"] == pytest.approx(
        result["manifold_head_loss_m"]
    )

def test_sector_propagates_manufacturer_pressure_specification_to_sector_summary():
    result = _reference_sector(
        pressure_range=EmitterPressureRange(
            0.8,
            3.5,
            manufacturer_name="Example Irrigation",
            emitter_model="E-16",
            datasheet_reference="datasheet-page-4",
            manufacturer_verified=True,
        )
    )

    specification = result["manufacturer_pressure_specification"]
    assert specification["status"] == "verified"
    assert specification["minimum_operating_pressure_bar"] == 0.8
    assert specification["maximum_operating_pressure_bar"] == 3.5
    assert result["minimum_emitter_pressure_bar"] >= 0.8
    assert result["maximum_emitter_pressure_bar"] <= 3.5


def test_non_compensating_sector_couples_lateral_flows_to_manifold_pressure():
    result = _reference_sector(
        emitter_type="non_compensating",
        reference_emitter_flow_lph=8.0,
        reference_emitter_pressure_bar=1.0,
        discharge_exponent=0.5,
        manifold_length_m=80.0,
        manifold_diameter_m=0.025,
    )

    assert result["emitter_type"] == "non_compensating"
    assert result["manifold_converged"] is True
    assert result["manifold_iterations"] > 0
    assert result["total_flow_lph"] == pytest.approx(
        sum(result["lateral_flows_lph"])
    )
    assert result["lateral_flows_lph"][0] > result["lateral_flows_lph"][-1]
    assert result["lateral_inlet_pressures_bar"][0] > (
        result["lateral_inlet_pressures_bar"][-1]
    )
    assert result["manifold_segments"][0]["flow_lph"] == pytest.approx(
        result["total_flow_lph"]
    )
    assert result["manifold_segments"][-1]["flow_lph"] == pytest.approx(
        result["lateral_flows_lph"][-1]
    )
    for lateral, inlet_pressure in zip(
        result["laterals"], result["lateral_inlet_pressures_bar"]
    ):
        assert lateral["inlet_pressure_bar"] == pytest.approx(inlet_pressure)
        assert lateral["emitter_flows_lph"][0] > (
            lateral["emitter_flows_lph"][-1]
        )
        assert lateral["converged"] is True
    assert result["emitter_flow_distribution"][
        "low_quarter_distribution_uniformity_percentage"
    ] < 100.0


def test_non_compensating_zero_exponent_matches_constant_lateral_demand():
    compensated = _reference_sector()
    non_compensated = _reference_sector(
        emitter_type="non_compensating",
        reference_emitter_flow_lph=8.0,
        reference_emitter_pressure_bar=1.0,
        discharge_exponent=0.0,
    )

    assert non_compensated["total_flow_lph"] == pytest.approx(
        compensated["total_flow_lph"]
    )
    assert non_compensated["lateral_flows_lph"] == pytest.approx(
        [24.0] * 4
    )
    assert non_compensated["lateral_inlet_pressures_bar"] == pytest.approx(
        compensated["lateral_inlet_pressures_bar"]
    )


def test_non_compensating_sector_requires_manufacturer_emitter_curve():
    with pytest.raises(ValueError, match="reference pressure and discharge exponent"):
        _reference_sector(
            emitter_type="non_compensating",
            reference_emitter_flow_lph=8.0,
        )


def test_non_compensating_sector_rejects_unknown_emitter_type():
    with pytest.raises(ValueError, match="Emitter type"):
        _reference_sector(emitter_type="unknown")


def test_non_compensating_sector_rejects_non_convergent_manifold_iteration():
    with pytest.raises(ValueError, match="did not converge"):
        _reference_sector(
            emitter_type="non_compensating",
            reference_emitter_flow_lph=8.0,
            reference_emitter_pressure_bar=1.0,
            discharge_exponent=0.5,
            manifold_max_iterations=1,
            manifold_flow_tolerance_percent=1e-12,
        )


def test_non_compensating_sector_uses_individual_lateral_lengths_and_elevations():
    result = _reference_sector(
        emitter_type="non_compensating",
        reference_emitter_flow_lph=8.0,
        reference_emitter_pressure_bar=1.0,
        discharge_exponent=0.5,
        lateral_lengths_m=[10.0, 15.0, 20.0, 25.0],
        lateral_takeoff_elevations_m=[0.0, 0.2, 0.4, 0.6],
        emitter_elevations_m=[0.0, 0.1, 0.2],
    )

    assert [item["length_m"] for item in result["laterals"]] == [
        10.0, 15.0, 20.0, 25.0
    ]
    assert result["lateral_inlet_pressures_bar"][0] > (
        result["lateral_inlet_pressures_bar"][-1]
    )
    assert result["lateral_flows_lph"][0] > result["lateral_flows_lph"][-1]
