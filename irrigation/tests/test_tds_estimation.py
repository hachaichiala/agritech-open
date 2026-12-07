import pytest

from irrigation.calculations import estimate_tds_from_electrical_conductivity


def test_tds_estimate_uses_supplied_conversion_factor():
    result = estimate_tds_from_electrical_conductivity(2.0, 640)
    assert result["estimate"]["estimated_tds_mg_l"] == pytest.approx(1280)
    assert result["estimate"]["estimated_tds_g_l"] == pytest.approx(1.28)


def test_zero_ec_produces_zero_estimated_tds():
    result = estimate_tds_from_electrical_conductivity(0, 640)
    assert result["estimate"]["estimated_tds_mg_l"] == 0


@pytest.mark.parametrize(
    "ec, factor",
    [
        (-1, 640),
        (2, 0),
        (2, -1),
        (float("inf"), 640),
        (2, float("nan")),
        (True, 640),
    ],
)
def test_invalid_ec_to_tds_inputs_are_rejected(ec, factor):
    with pytest.raises(ValueError):
        estimate_tds_from_electrical_conductivity(ec, factor)


def test_overflowing_tds_estimate_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        estimate_tds_from_electrical_conductivity(1e308, 1e308)
