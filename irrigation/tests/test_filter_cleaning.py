import pytest

from irrigation.calculations import assess_filter_cleaning_effectiveness


def test_effective_filter_cleaning_meets_clean_pressure_drop_threshold():
    result = assess_filter_cleaning_effectiveness(0.8, 0.2, 0.25)
    assessment = result["assessment"]
    assert assessment["pressure_drop_reduction_bar"] == pytest.approx(0.6)
    assert assessment["pressure_drop_reduction_percent"] == pytest.approx(75)
    assert assessment["residual_pressure_drop_percent_of_pre_cleaning"] == pytest.approx(25)
    assert assessment["cleaning_status"] == "cleaning_effective"


def test_cleaning_incomplete_when_residual_pressure_drop_exceeds_threshold():
    result = assess_filter_cleaning_effectiveness(0.8, 0.5, 0.25)
    assert result["assessment"]["cleaning_status"] == "cleaning_incomplete"


def test_pressure_drop_increase_after_cleaning_is_flagged():
    result = assess_filter_cleaning_effectiveness(0.4, 0.6, 0.2)
    assert result["assessment"]["pressure_drop_reduction_percent"] == pytest.approx(-50)
    assert result["assessment"]["cleaning_status"] == "pressure_drop_increased_after_cleaning"


def test_zero_post_cleaning_pressure_drop_is_valid():
    result = assess_filter_cleaning_effectiveness(0.5, 0, 0.1)
    assert result["assessment"]["cleaning_status"] == "cleaning_effective"


@pytest.mark.parametrize(
    "before, after, threshold",
    [
        (0, 0.1, 0.2),
        (-1, 0.1, 0.2),
        (0.5, -0.1, 0.2),
        (0.5, 0.1, -0.1),
        (float("inf"), 0.1, 0.2),
        (0.5, True, 0.2),
    ],
)
def test_invalid_filter_cleaning_measurements_are_rejected(before, after, threshold):
    with pytest.raises(ValueError):
        assess_filter_cleaning_effectiveness(before, after, threshold)


def test_non_finite_filter_cleaning_result_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        assess_filter_cleaning_effectiveness(1e-308, 1e308, 0)
