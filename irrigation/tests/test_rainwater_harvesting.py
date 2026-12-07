import pytest

from irrigation.calculations import estimate_rainwater_harvesting_yield


def test_rainwater_yield_calculates_runoff_and_collection_losses():
    result = estimate_rainwater_harvesting_yield(
        rainfall_mm=20,
        catchment_area_m2=100,
        runoff_coefficient=0.8,
        collection_efficiency_percent=90,
    )
    assert result["harvesting"]["gross_runoff_volume_l"] == pytest.approx(1600)
    assert result["harvesting"]["collectable_volume_l"] == pytest.approx(1440)
    assert result["harvesting"]["stored_volume_m3"] == pytest.approx(1.44)
    assert result["harvesting"]["storage_overflow_l"] is None


def test_storage_capacity_limits_stored_volume_and_reports_overflow():
    result = estimate_rainwater_harvesting_yield(
        20, 100, 0.8, 90, storage_capacity_l=1000
    )
    assert result["harvesting"]["stored_volume_l"] == pytest.approx(1000)
    assert result["harvesting"]["storage_overflow_l"] == pytest.approx(440)


def test_zero_rainfall_or_zero_runoff_produces_no_harvest():
    assert estimate_rainwater_harvesting_yield(0, 100, 0.8)["harvesting"]["stored_volume_l"] == 0
    assert estimate_rainwater_harvesting_yield(20, 100, 0)["harvesting"]["stored_volume_l"] == 0


@pytest.mark.parametrize(
    "rainfall, area, runoff, efficiency",
    [
        (-1, 100, 0.8, 90),
        (20, 0, 0.8, 90),
        (20, 100, -0.1, 90),
        (20, 100, 1.1, 90),
        (20, 100, 0.8, -1),
        (20, 100, 0.8, 101),
        (float("inf"), 100, 0.8, 90),
        (20, True, 0.8, 90),
    ],
)
def test_invalid_rainwater_harvesting_inputs_are_rejected(rainfall, area, runoff, efficiency):
    with pytest.raises(ValueError):
        estimate_rainwater_harvesting_yield(rainfall, area, runoff, efficiency)


def test_negative_storage_capacity_is_rejected():
    with pytest.raises(ValueError):
        estimate_rainwater_harvesting_yield(10, 100, 0.8, storage_capacity_l=-1)


def test_overflowing_calculated_volume_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        estimate_rainwater_harvesting_yield(1e308, 1e308, 1.0)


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
