import math

import pytest

from irrigation.calculations import calculate_reservoir_volume_from_level


def test_vertical_cylinder_level_converts_to_volume_and_fill_percent():
    result = calculate_reservoir_volume_from_level(
        "vertical_cylinder",
        water_level_m=2,
        reservoir_height_m=4,
        diameter_m=2,
    )
    assert result["storage"]["stored_volume_m3"] == pytest.approx(math.pi * 2)
    assert result["storage"]["fill_percent"] == pytest.approx(50)
    assert result["geometry"]["capacity_m3"] == pytest.approx(math.pi * 4)


def test_rectangular_reservoir_volume_uses_internal_dimensions():
    result = calculate_reservoir_volume_from_level(
        "rectangular",
        water_level_m=1.5,
        reservoir_height_m=2,
        length_m=4,
        width_m=3,
    )
    assert result["storage"]["stored_volume_m3"] == pytest.approx(18)
    assert result["geometry"]["capacity_l"] == pytest.approx(24000)
    assert result["storage"]["remaining_capacity_l"] == pytest.approx(6000)


def test_empty_and_full_reservoir_boundaries():
    empty = calculate_reservoir_volume_from_level(
        "rectangular", 0, 2, length_m=4, width_m=3
    )
    full = calculate_reservoir_volume_from_level(
        "rectangular", 2, 2, length_m=4, width_m=3
    )
    assert empty["storage"]["stored_volume_l"] == 0
    assert full["storage"]["fill_percent"] == 100
    assert full["storage"]["remaining_capacity_l"] == 0


@pytest.mark.parametrize(
    "args, kwargs",
    [
        (("sphere", 1, 2), {}),
        (("vertical_cylinder", 1, 2), {}),
        (("vertical_cylinder", 1, 2), {"diameter_m": 2, "length_m": 3}),
        (("rectangular", 1, 2), {"length_m": 3}),
        (("rectangular", 1, 2), {"length_m": 3, "width_m": 4, "diameter_m": 2}),
        (("rectangular", 3, 2), {"length_m": 3, "width_m": 4}),
        (("rectangular", -1, 2), {"length_m": 3, "width_m": 4}),
    ],
)
def test_invalid_reservoir_geometry_and_levels_are_rejected(args, kwargs):
    with pytest.raises(ValueError):
        calculate_reservoir_volume_from_level(*args, **kwargs)


def test_non_finite_geometry_is_rejected():
    with pytest.raises(ValueError):
        calculate_reservoir_volume_from_level(
            "vertical_cylinder", 1, 2, diameter_m=float("inf")
        )


def test_overflowing_geometry_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_reservoir_volume_from_level(
            "rectangular", 1e308, 1e308, length_m=1e308, width_m=1e308
        )


def test_horizontal_cylinder_half_full_volume_is_half_capacity():
    result = calculate_reservoir_volume_from_level(
        "horizontal_cylinder",
        water_level_m=1,
        reservoir_height_m=2,
        diameter_m=2,
        length_m=5,
    )
    assert result["storage"]["fill_percent"] == pytest.approx(50)
    assert result["storage"]["stored_volume_m3"] == pytest.approx(math.pi * 2.5)
    assert result["geometry"]["capacity_m3"] == pytest.approx(math.pi * 5)


def test_horizontal_cylinder_partial_fill_uses_circular_segment_geometry():
    result = calculate_reservoir_volume_from_level(
        "horizontal_cylinder",
        water_level_m=0.5,
        reservoir_height_m=2,
        diameter_m=2,
        length_m=5,
    )
    assert 0 < result["storage"]["fill_percent"] < 50
    assert result["storage"]["stored_volume_m3"] < math.pi * 5


def test_horizontal_cylinder_requires_height_equal_to_diameter():
    with pytest.raises(ValueError, match="must equal"):
        calculate_reservoir_volume_from_level(
            "horizontal_cylinder", 1, 3, diameter_m=2, length_m=5
        )
