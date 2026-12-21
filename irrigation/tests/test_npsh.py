import pytest

from irrigation.calculations.npsh import calculate_npsh_available


def test_npsh_available_accounts_for_flooded_suction_and_required_margin():
    result = calculate_npsh_available(
        atmospheric_pressure_bar=1.01325,
        vapor_pressure_bar=0.02339,
        static_suction_head_m=3.0,
        suction_losses_m=1.2,
        required_npsh_m=4.0,
    )

    expected = (1.01325 - 0.02339) * 10.197162129779 + 3.0 - 1.2
    assert result["available_npsh_m"] == pytest.approx(expected)
    assert result["npsh_margin_m"] == pytest.approx(expected - 4.0)
    assert result["meets_npsh_requirement"] is True


def test_npsh_available_identifies_insufficient_suction_head():
    result = calculate_npsh_available(
        atmospheric_pressure_bar=1.0,
        vapor_pressure_bar=0.03,
        static_suction_head_m=-7.0,
        suction_losses_m=2.0,
        required_npsh_m=3.0,
    )

    assert result["available_npsh_m"] > 0
    assert result["available_npsh_m"] < result["required_npsh_m"]
    assert result["npsh_margin_m"] < 0
    assert result["meets_npsh_requirement"] is False


@pytest.mark.parametrize(
    "overrides",
    [
        {"atmospheric_pressure_bar": 0},
        {"atmospheric_pressure_bar": float("nan")},
        {"vapor_pressure_bar": -0.1},
        {"vapor_pressure_bar": 1.1},
        {"static_suction_head_m": True},
        {"suction_losses_m": -1},
        {"required_npsh_m": 0},
        {"required_npsh_m": float("inf")},
    ],
)
def test_npsh_available_rejects_invalid_inputs(overrides):
    values = {
        "atmospheric_pressure_bar": 1.01325,
        "vapor_pressure_bar": 0.02339,
        "static_suction_head_m": 2.0,
        "suction_losses_m": 1.0,
    }
    values.update(overrides)
    with pytest.raises(ValueError):
        calculate_npsh_available(**values)


def test_npsh_available_allows_omitting_manufacturer_npshr():
    result = calculate_npsh_available(
        atmospheric_pressure_bar=1.01325,
        vapor_pressure_bar=0.02339,
        static_suction_head_m=1.0,
        suction_losses_m=0.5,
    )

    assert result["required_npsh_m"] is None
    assert result["npsh_margin_m"] is None
    assert result["meets_npsh_requirement"] is None



def test_npsh_available_checks_optional_project_specific_safety_margin():
    result = calculate_npsh_available(
        atmospheric_pressure_bar=1.01325,
        vapor_pressure_bar=0.02339,
        static_suction_head_m=3.0,
        suction_losses_m=1.2,
        required_npsh_m=4.0,
        minimum_npsh_margin_m=1.0,
    )

    assert result["meets_npsh_requirement"] is True
    assert result["npsh_margin_m"] > 0
    assert result["minimum_npsh_margin_m"] == pytest.approx(1.0)
    assert result["meets_npsh_margin_requirement"] is (
        result["npsh_margin_m"] >= 1.0
    )


@pytest.mark.parametrize("minimum_margin", [-0.01, float("nan"), float("inf"), True])
def test_npsh_rejects_invalid_project_specific_safety_margin(minimum_margin):
    with pytest.raises(ValueError, match="Minimum NPSH margin"):
        calculate_npsh_available(
            atmospheric_pressure_bar=1.01325,
            vapor_pressure_bar=0.02339,
            static_suction_head_m=3.0,
            suction_losses_m=1.2,
            required_npsh_m=4.0,
            minimum_npsh_margin_m=minimum_margin,
        )


def test_npsh_margin_requirement_is_unassessed_without_manufacturer_npshr():
    result = calculate_npsh_available(
        atmospheric_pressure_bar=1.01325,
        vapor_pressure_bar=0.02339,
        static_suction_head_m=3.0,
        suction_losses_m=1.2,
        minimum_npsh_margin_m=1.0,
    )

    assert result["minimum_npsh_margin_m"] == pytest.approx(1.0)
    assert result["meets_npsh_margin_requirement"] is None
