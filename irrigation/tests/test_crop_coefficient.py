import pytest

from irrigation.calculations import interpolate_crop_coefficient


STAGES = [
    {"day_after_planting": 0, "kc": 0.3},
    {"day_after_planting": 30, "kc": 0.8},
    {"day_after_planting": 60, "kc": 1.1},
    {"day_after_planting": 100, "kc": 0.7},
]


def test_crop_coefficient_is_interpolated_between_growth_stages():
    result = interpolate_crop_coefficient(STAGES, 45)
    assert result["kc"] == pytest.approx(0.95)
    assert result["interpolation_fraction"] == pytest.approx(0.5)
    assert result["lower_stage"]["day_after_planting"] == 30
    assert result["upper_stage"]["day_after_planting"] == 60


def test_exact_growth_stage_returns_exact_kc():
    result = interpolate_crop_coefficient(STAGES, 60)
    assert result["kc"] == pytest.approx(1.1)
    assert result["lower_stage"] == result["upper_stage"]


def test_interpolation_supports_declining_late_stage_kc():
    result = interpolate_crop_coefficient(STAGES, 80)
    assert result["kc"] == pytest.approx(0.9)


@pytest.mark.parametrize(
    "stages, day",
    [
        ([], 10),
        ([{"day_after_planting": 0, "kc": 0.3}], 0),
        (STAGES, -1),
        (STAGES, 101),
        (
            [
                {"day_after_planting": 0, "kc": 0.3},
                {"day_after_planting": 30, "kc": -0.2},
            ],
            10,
        ),
        (
            [
                {"day_after_planting": 0, "kc": 0.3},
                {"day_after_planting": 0, "kc": 0.8},
            ],
            0,
        ),
    ],
)
def test_invalid_growth_stage_inputs_are_rejected(stages, day):
    with pytest.raises(ValueError):
        interpolate_crop_coefficient(stages, day)


def test_non_finite_stage_values_are_rejected():
    with pytest.raises(ValueError):
        interpolate_crop_coefficient([
            {"day_after_planting": 0, "kc": 0.3},
            {"day_after_planting": float("inf"), "kc": 0.8},
        ], 10)
