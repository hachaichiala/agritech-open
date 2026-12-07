import pytest

from irrigation.calculations import calculate_reservoir_volume_from_geometry


def test_vertical_wall_reservoir_volume_matches_rectangular_prism():
    result = calculate_reservoir_volume_from_geometry(10, 5, 2, 0, 0.5)
    storage = result["storage"]
    assert storage["current_water_volume_m3"] == pytest.approx(100)
    assert storage["full_reservoir_capacity_m3"] == pytest.approx(125)
    assert result["geometry"]["current_water_surface_area_m2"] == pytest.approx(50)


def test_sloped_reservoir_volume_uses_frustum_geometry():
    result = calculate_reservoir_volume_from_geometry(10, 5, 2, 1, 0)
    geometry = result["geometry"]
    storage = result["storage"]
    assert geometry["current_water_surface_length_m"] == pytest.approx(14)
    assert geometry["current_water_surface_width_m"] == pytest.approx(9)
    expected = 2 / 3 * (50 + 126 + (50 * 126) ** 0.5)
    assert storage["current_water_volume_m3"] == pytest.approx(expected)
    assert result["method"] == "rectangular_frustum_with_uniform_linear_side_slope"


def test_empty_reservoir_has_zero_current_volume():
    result = calculate_reservoir_volume_from_geometry(10, 5, 0, 1, 2)
    assert result["storage"]["current_water_volume_m3"] == 0
    assert result["storage"]["full_reservoir_capacity_m3"] > 0


@pytest.mark.parametrize(
    "kwargs",
    [
        {"bottom_length_m": 0},
        {"bottom_width_m": 0},
        {"current_water_depth_m": -1},
        {"side_slope_horizontal_to_vertical": -1},
        {"freeboard_m": -1},
        {"bottom_length_m": True},
        {"bottom_width_m": float("inf")},
    ],
)
def test_invalid_reservoir_geometry_inputs_are_rejected(kwargs):
    values = {
        "bottom_length_m": 10,
        "bottom_width_m": 5,
        "current_water_depth_m": 2,
    }
    values.update(kwargs)
    with pytest.raises(ValueError):
        calculate_reservoir_volume_from_geometry(**values)


def test_non_finite_reservoir_geometry_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_reservoir_volume_from_geometry(1e308, 1e308, 1e308, 1e308, 0)
