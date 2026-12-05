import pytest

from irrigation.calculations import calculate_rainwater_harvesting_inflow


def test_rainwater_harvesting_volume_accounts_for_runoff_and_collection():
    result = calculate_rainwater_harvesting_inflow(
        rainfall_mm=20,
        catchment_area_m2=500,
        runoff_coefficient=0.8,
        collection_efficiency_percent=90,
    )
    harvesting = result["harvesting"]
    assert harvesting["rainfall_volume_on_catchment_m3"] == pytest.approx(10)
    assert harvesting["estimated_gross_runoff_m3"] == pytest.approx(8)
    assert harvesting["estimated_captured_inflow_m3"] == pytest.approx(7.2)
    assert harvesting["uncaptured_runoff_m3"] == pytest.approx(0.8)


def test_zero_rainfall_produces_zero_captured_inflow():
    result = calculate_rainwater_harvesting_inflow(0, 500, 0.8, 90)
    assert result["harvesting"]["estimated_captured_inflow_m3"] == 0


def test_zero_runoff_or_collection_efficiency_produces_zero_capture():
    runoff_zero = calculate_rainwater_harvesting_inflow(20, 500, 0, 90)
    efficiency_zero = calculate_rainwater_harvesting_inflow(20, 500, 0.8, 0)
    assert runoff_zero["harvesting"]["estimated_captured_inflow_m3"] == 0
    assert efficiency_zero["harvesting"]["estimated_captured_inflow_m3"] == 0


@pytest.mark.parametrize(
    "rainfall, area, runoff, efficiency",
    [
        (-1, 500, 0.8, 90),
        (20, 0, 0.8, 90),
        (20, 500, -0.1, 90),
        (20, 500, 1.1, 90),
        (20, 500, 0.8, 101),
        (True, 500, 0.8, 90),
        (20, float("inf"), 0.8, 90),
    ],
)
def test_invalid_rainwater_harvesting_inputs_are_rejected(
    rainfall, area, runoff, efficiency
):
    with pytest.raises(ValueError):
        calculate_rainwater_harvesting_inflow(rainfall, area, runoff, efficiency)


def test_non_finite_captured_volume_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_rainwater_harvesting_inflow(1e308, 1e308, 1, 100)
