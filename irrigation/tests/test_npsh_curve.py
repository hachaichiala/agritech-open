import pytest

from irrigation.calculations.design_workflow import design_drip_irrigation_system
from irrigation.calculations.emitter_pressure import EmitterPressureRange
from irrigation.calculations.pump_data import validate_pump_data


def test_pump_data_validates_manufacturer_npsh_curve():
    pump = validate_pump_data({
        "pump_curve": [(0.0, 40.0), (0.001, 20.0)],
        "npsh_curve": [(0.0, 1.0), (0.001, 5.0)],
    })
    assert pump["npsh_curve"] == [(0.0, 1.0), (0.001, 5.0)]


@pytest.mark.parametrize(
    "curve",
    [
        [(0.0, 1.0)],
        [(0.001, 2.0), (0.0, 1.0)],
        [(0.0, 0.0), (0.001, 2.0)],
        [(0.0, 1.0), (0.001, float("nan"))],
        [(0.0, 1.0, 2.0), (0.001, 3.0, 4.0)],
    ],
)
def test_pump_data_rejects_invalid_npsh_curve(curve):
    with pytest.raises(ValueError, match="NPSH"):
        validate_pump_data({
            "pump_curve": [(0.0, 40.0), (0.001, 20.0)],
            "npsh_curve": curve,
        })


def test_design_workflow_interpolates_npshr_at_operating_flow():
    sector_parameters = {
        "number_of_laterals": 2,
        "emitters_per_lateral": 2,
        "emitter_flow_lph": 4.0,
        "lateral_length_m": 10.0,
        "lateral_diameter_m": 0.016,
        "manifold_length_m": 5.0,
        "manifold_diameter_m": 0.025,
        "inlet_pressure_bar": 1.0,
    }
    system_parameters = {
        "flow_rates_m3_s": [0.0, 0.001],
        "static_elevation_difference_m": 0.0,
        "required_sector_inlet_pressure_bar": 1.0,
        "upstream_pipe_length_m": 1.0,
        "upstream_pipe_diameter_m": 0.05,
        "hazen_williams_c": 150,
        "local_loss_coefficient": 0.0,
    }
    pump = {
        "pump_curve": [(0.0, 30.0), (0.001, 10.0)],
        "efficiency_curve": [(0.0, 50.0), (0.001, 60.0)],
        "npsh_curve": [(0.0, 1.0), (0.001, 5.0)],
    }
    result = design_drip_irrigation_system(
        sector_parameters=sector_parameters,
        upstream_system_parameters=system_parameters,
        pump_data=pump,
        pressure_range=EmitterPressureRange(0.5, 2.0),
        suction_parameters={
            "atmospheric_pressure_bar": 1.0,
            "vapor_pressure_bar": 0.03,
            "static_suction_head_m": 2.0,
            "suction_losses_m": 0.5,
        },
    )
    flow = result["pump_system_analysis"]["pump_analysis"]["operating_point"]["flow_m3_s"]
    expected = 1.0 + 4.0 * flow / 0.001
    assert result["npsh_analysis"]["required_npsh_m"] == pytest.approx(expected)
