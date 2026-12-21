import pytest

from irrigation.calculations import calculate_irrigation_salt_balance


def test_salt_balance_calculates_net_input_and_area_load():
    result = calculate_irrigation_salt_balance(
        irrigation_tds_mg_l=1000,
        irrigation_volume_m3=20,
        drainage_tds_mg_l=2000,
        drainage_volume_m3=5,
        irrigated_area_m2=1000,
    )
    balance = result["salt_balance"]
    assert balance["irrigation_salt_input_kg"] == pytest.approx(20)
    assert balance["measured_drainage_salt_export_kg"] == pytest.approx(10)
    assert balance["net_dissolved_solids_balance_kg"] == pytest.approx(10)
    assert balance["net_balance_kg_ha"] == pytest.approx(100)
    assert balance["status"] == "net_dissolved_solids_input"


def test_net_salt_export_and_balanced_status_are_classified():
    exported = calculate_irrigation_salt_balance(500, 10, 1000, 10)
    balanced = calculate_irrigation_salt_balance(1000, 10, 1000, 10)
    assert exported["salt_balance"]["status"] == "net_dissolved_solids_export"
    assert balanced["salt_balance"]["status"] == "approximately_balanced"


def test_area_normalization_is_optional():
    result = calculate_irrigation_salt_balance(1000, 10, 500, 10)
    assert result["salt_balance"]["net_balance_kg_ha"] is None


@pytest.mark.parametrize(
    "kwargs",
    [
        {"irrigation_tds_mg_l": -1},
        {"irrigation_volume_m3": -1},
        {"drainage_tds_mg_l": -1},
        {"drainage_volume_m3": -1},
        {"irrigated_area_m2": 0},
        {"balance_tolerance_kg": -1},
        {"irrigation_tds_mg_l": True},
        {"drainage_volume_m3": float("inf")},
    ],
)
def test_invalid_salt_balance_inputs_are_rejected(kwargs):
    values = {
        "irrigation_tds_mg_l": 1000,
        "irrigation_volume_m3": 10,
        "drainage_tds_mg_l": 500,
        "drainage_volume_m3": 10,
    }
    values.update(kwargs)
    with pytest.raises(ValueError):
        calculate_irrigation_salt_balance(**values)


def test_non_finite_salt_balance_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_irrigation_salt_balance(1e308, 1e308, 0, 0)


def test_non_finite_area_normalization_is_rejected():
    with pytest.raises(ValueError, match="Area-based"):
        calculate_irrigation_salt_balance(1e308, 1, 0, 0, irrigated_area_m2=1e-308)


def test_oversized_integer_measurement_is_rejected_as_value_error():
    with pytest.raises(ValueError, match="finite number"):
        calculate_irrigation_salt_balance(10**10000, 1, 0, 0)
