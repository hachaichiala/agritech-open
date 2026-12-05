import pytest

from irrigation.calculations import analyze_reservoir_sediment_accumulation


def test_sediment_accumulation_estimates_annual_rate_and_threshold_time():
    result = analyze_reservoir_sediment_accumulation(
        previous_sediment_volume_m3=100,
        current_sediment_volume_m3=160,
        elapsed_years=3,
        total_reservoir_capacity_m3=1000,
        maintenance_threshold_capacity_loss_percent=20,
    )
    trend = result["sediment_trend"]
    assert trend["annual_sediment_accumulation_m3_year"] == pytest.approx(20)
    assert trend["current_capacity_loss_percent"] == pytest.approx(16)
    assert trend["projected_years_to_maintenance_threshold"] == pytest.approx(2)
    assert trend["status"] == "sediment_accumulating"


def test_threshold_already_reached_reports_zero_years():
    result = analyze_reservoir_sediment_accumulation(100, 250, 5, 1000, 20)
    assert result["sediment_trend"]["projected_years_to_maintenance_threshold"] == 0
    assert result["sediment_trend"]["status"] == "maintenance_threshold_reached"


def test_no_accumulation_has_no_projection():
    result = analyze_reservoir_sediment_accumulation(100, 100, 5, 1000, 20)
    assert result["sediment_trend"]["projected_years_to_maintenance_threshold"] is None
    assert result["sediment_trend"]["status"] == "no_measured_accumulation"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"previous_sediment_volume_m3": -1},
        {"current_sediment_volume_m3": 99},
        {"elapsed_years": 0},
        {"total_reservoir_capacity_m3": 0},
        {"maintenance_threshold_capacity_loss_percent": 0},
        {"maintenance_threshold_capacity_loss_percent": 101},
        {"current_sediment_volume_m3": float("inf")},
        {"previous_sediment_volume_m3": True},
    ],
)
def test_invalid_sediment_trend_inputs_are_rejected(kwargs):
    values = {
        "previous_sediment_volume_m3": 100,
        "current_sediment_volume_m3": 150,
        "elapsed_years": 3,
        "total_reservoir_capacity_m3": 1000,
        "maintenance_threshold_capacity_loss_percent": 20,
    }
    values.update(kwargs)
    with pytest.raises(ValueError):
        analyze_reservoir_sediment_accumulation(**values)


def test_non_finite_sediment_trend_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        analyze_reservoir_sediment_accumulation(
            0, 1e308, 1e-308, 1e-308, 100
        )
