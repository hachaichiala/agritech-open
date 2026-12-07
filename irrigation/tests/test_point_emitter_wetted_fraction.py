import math

import pytest

from irrigation.calculations import calculate_isolated_emitter_bulb_wetted_fraction


def test_isolated_emitter_bulb_fraction_uses_elliptical_area_and_emitter_grid():
    result = calculate_isolated_emitter_bulb_wetted_fraction(
        measured_bulb_width_m=0.40,
        measured_bulb_length_m=0.60,
        emitter_spacing_m=1.0,
        crop_row_spacing_m=2.0,
    )

    expected = math.pi * 0.40 * 0.60 / 4.0 / 2.0
    assert result["wetted_area"]["estimated_bulb_area_m2"] == pytest.approx(
        math.pi * 0.40 * 0.60 / 4.0
    )
    assert result["wetted_area"]["estimated_wetted_fraction"] == pytest.approx(expected)
    assert result["wetted_area"]["bulbs_overlap"] is False


@pytest.mark.parametrize(
    "width, length, emitter_spacing, row_spacing",
    [
        (0.5, 0.5, 0.4, 2.0),
        (0.5, 0.5, 1.0, 0.4),
    ],
)
def test_isolated_bulb_fraction_rejects_possible_neighbor_overlap(
    width, length, emitter_spacing, row_spacing
):
    with pytest.raises(ValueError, match="may overlap"):
        calculate_isolated_emitter_bulb_wetted_fraction(
            width, length, emitter_spacing, row_spacing
        )


@pytest.mark.parametrize(
    "width, length, emitter_spacing, row_spacing",
    [
        (0, 0.5, 1.0, 2.0),
        (0.5, -0.1, 1.0, 2.0),
        (0.5, 0.5, float("inf"), 2.0),
        (True, 0.5, 1.0, 2.0),
    ],
)
def test_isolated_bulb_fraction_rejects_invalid_dimensions(
    width, length, emitter_spacing, row_spacing
):
    with pytest.raises(ValueError):
        calculate_isolated_emitter_bulb_wetted_fraction(
            width, length, emitter_spacing, row_spacing
        )


def test_isolated_bulb_fraction_allows_touching_bounding_dimensions():
    result = calculate_isolated_emitter_bulb_wetted_fraction(
        measured_bulb_width_m=2.0,
        measured_bulb_length_m=1.0,
        emitter_spacing_m=1.0,
        crop_row_spacing_m=2.0,
    )

    assert result["wetted_area"]["bulbs_overlap"] is False
    assert result["wetted_area"]["estimated_wetted_fraction"] == pytest.approx(
        math.pi / 4.0
    )
