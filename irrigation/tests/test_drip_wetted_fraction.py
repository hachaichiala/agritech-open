import pytest

from irrigation.calculations import calculate_drip_wetted_fraction


def test_wetted_fraction_is_width_divided_by_row_spacing():
    result = calculate_drip_wetted_fraction(0.6, 2.0)
    assert result["wetted_area"]["estimated_wetted_fraction"] == pytest.approx(0.3)
    assert result["wetted_area"]["estimated_wetted_percent"] == pytest.approx(30)
    assert result["wetted_area"]["wetted_strips_overlap"] is False


def test_wetted_fraction_is_capped_when_strips_overlap():
    result = calculate_drip_wetted_fraction(2.5, 2.0)
    assert result["wetted_area"]["unbounded_width_to_spacing_ratio"] == pytest.approx(1.25)
    assert result["wetted_area"]["estimated_wetted_fraction"] == 1
    assert result["wetted_area"]["wetted_strips_overlap"] is True


@pytest.mark.parametrize(
    "width, spacing",
    [
        (0, 2),
        (1, 0),
        (-1, 2),
        (1, float("inf")),
        (True, 2),
    ],
)
def test_invalid_wetted_fraction_inputs_are_rejected(width, spacing):
    with pytest.raises(ValueError):
        calculate_drip_wetted_fraction(width, spacing)


def test_overflowing_width_to_spacing_ratio_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_drip_wetted_fraction(1e308, 1e-308)
