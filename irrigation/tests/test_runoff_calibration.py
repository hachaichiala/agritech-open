import pytest

from irrigation.calculations import estimate_catchment_runoff_coefficient


def test_runoff_coefficient_is_inferred_from_collected_event_volume():
    result = estimate_catchment_runoff_coefficient(
        rainfall_mm=20,
        catchment_area_m2=100,
        measured_collected_volume_l=1440,
        collection_efficiency_percent=90,
    )
    assert result["calibration"]["rainfall_volume_over_catchment_l"] == pytest.approx(2000)
    assert result["calibration"]["estimated_gross_runoff_volume_l"] == pytest.approx(1600)
    assert result["calibration"]["estimated_runoff_coefficient"] == pytest.approx(0.8)


def test_zero_collected_runoff_gives_zero_coefficient():
    result = estimate_catchment_runoff_coefficient(20, 100, 0)
    assert result["calibration"]["estimated_runoff_coefficient"] == 0


def test_coefficient_above_one_is_rejected():
    with pytest.raises(ValueError, match="exceeds 1"):
        estimate_catchment_runoff_coefficient(10, 10, 101)


def test_collection_efficiency_corrects_the_measured_volume():
    result = estimate_catchment_runoff_coefficient(10, 10, 50, 50)
    assert result["calibration"]["estimated_runoff_coefficient"] == pytest.approx(1)


@pytest.mark.parametrize(
    "rainfall, area, collected, efficiency",
    [
        (0, 100, 10, 100),
        (-1, 100, 10, 100),
        (10, 0, 10, 100),
        (10, 100, -1, 100),
        (10, 100, 10, 0),
        (10, 100, 10, 101),
        (float("inf"), 100, 10, 100),
        (10, True, 10, 100),
    ],
)
def test_invalid_runoff_coefficient_inputs_are_rejected(rainfall, area, collected, efficiency):
    with pytest.raises(ValueError):
        estimate_catchment_runoff_coefficient(rainfall, area, collected, efficiency)


def test_non_finite_intermediate_volume_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        estimate_catchment_runoff_coefficient(1e308, 1e308, 0)
