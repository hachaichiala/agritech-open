import pytest

from irrigation.calculations import (
    calculate_component_head_loss,
    calculate_filtration_train_head_loss,
)


def test_component_head_loss_uses_manufacturer_reference_point():
    result = calculate_component_head_loss(
        flow_lph=2000.0,
        rated_flow_lph=1000.0,
        reference_head_loss_m=2.0,
        exponent=2.0,
    )

    assert result["flow_ratio"] == pytest.approx(2.0)
    assert result["estimated_head_loss_m"] == pytest.approx(8.0)
    assert result["estimated_pressure_loss_bar"] == pytest.approx(
        8.0 / 10.197162
    )


def test_filtration_train_sums_series_component_losses():
    result = calculate_filtration_train_head_loss(
        flow_lph=1000.0,
        components=[
            {
                "name": "screen_filter",
                "rated_flow_lph": 2000.0,
                "reference_head_loss_m": 1.0,
                "exponent": 2.0,
            },
            {
                "name": "disc_filter",
                "rated_flow_lph": 1000.0,
                "reference_head_loss_m": 1.5,
                "exponent": 2.0,
            },
        ],
    )

    assert result["component_count"] == 2
    assert result["components"][0]["estimated_head_loss_m"] == pytest.approx(0.25)
    assert result["components"][1]["estimated_head_loss_m"] == pytest.approx(1.5)
    assert result["total_head_loss_m"] == pytest.approx(1.75)


def test_component_head_loss_rejects_invalid_reference_data():
    with pytest.raises(ValueError):
        calculate_component_head_loss(
            flow_lph=1000.0,
            rated_flow_lph=0.0,
            reference_head_loss_m=1.0,
        )
