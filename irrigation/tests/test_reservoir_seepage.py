import pytest

from irrigation.calculations import estimate_reservoir_seepage_loss


def test_seepage_is_corrected_for_evaporation_and_rainfall():
    result = estimate_reservoir_seepage_loss(
        observed_water_level_drop_mm=12,
        evaporation_depth_mm=5,
        rainfall_depth_mm=1,
        reservoir_surface_area_m2=100,
        test_duration_days=2,
    )
    seepage = result["seepage_assessment"]
    assert seepage["uncorrected_water_balance_residual_mm"] == pytest.approx(8)
    assert seepage["estimated_seepage_loss_depth_mm"] == pytest.approx(8)
    assert seepage["estimated_seepage_loss_volume_m3"] == pytest.approx(0.8)
    assert seepage["average_seepage_rate_mm_day"] == pytest.approx(4)
    assert seepage["status"] == "positive_seepage_residual"


def test_non_positive_residual_does_not_report_positive_seepage():
    result = estimate_reservoir_seepage_loss(4, 5, 0, 100, 1)
    seepage = result["seepage_assessment"]
    assert seepage["uncorrected_water_balance_residual_mm"] == pytest.approx(-1)
    assert seepage["estimated_seepage_loss_depth_mm"] == 0
    assert seepage["status"] == "non_positive_residual_check_measurements"


def test_rainfall_increases_corrected_seepage_residual():
    dry = estimate_reservoir_seepage_loss(10, 5, 0, 100, 1)
    wet = estimate_reservoir_seepage_loss(10, 5, 2, 100, 1)
    assert wet["seepage_assessment"]["estimated_seepage_loss_depth_mm"] == pytest.approx(
        dry["seepage_assessment"]["estimated_seepage_loss_depth_mm"] + 2
    )


@pytest.mark.parametrize(
    "kwargs",
    [
        {"observed_water_level_drop_mm": -1},
        {"evaporation_depth_mm": -1},
        {"rainfall_depth_mm": -1},
        {"reservoir_surface_area_m2": 0},
        {"test_duration_days": 0},
        {"observed_water_level_drop_mm": True},
        {"reservoir_surface_area_m2": float("inf")},
    ],
)
def test_invalid_reservoir_seepage_inputs_are_rejected(kwargs):
    values = {
        "observed_water_level_drop_mm": 10,
        "evaporation_depth_mm": 5,
        "rainfall_depth_mm": 0,
        "reservoir_surface_area_m2": 100,
        "test_duration_days": 1,
    }
    values.update(kwargs)
    with pytest.raises(ValueError):
        estimate_reservoir_seepage_loss(**values)


def test_non_finite_seepage_volume_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        estimate_reservoir_seepage_loss(1e308, 0, 0, 1e308, 1)
