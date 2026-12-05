import pytest

from irrigation.calculations import calculate_reservoir_usable_storage


def test_usable_storage_subtracts_sediment_dead_storage_and_reserve():
    result = calculate_reservoir_usable_storage(1000, 100, 50, 150)
    storage = result["storage"]
    assert storage["total_excluded_volume_m3"] == pytest.approx(300)
    assert storage["usable_storage_m3"] == pytest.approx(700)
    assert storage["usable_storage_l"] == pytest.approx(700000)
    assert storage["usable_storage_percent_of_total"] == pytest.approx(70)


def test_full_capacity_is_usable_when_no_excluded_volumes():
    result = calculate_reservoir_usable_storage(1000)
    assert result["storage"]["usable_storage_m3"] == 1000
    assert result["storage"]["usable_storage_percent_of_total"] == 100


def test_all_capacity_excluded_gives_zero_usable_storage():
    result = calculate_reservoir_usable_storage(100, 50, 30, 20)
    assert result["storage"]["usable_storage_m3"] == 0


@pytest.mark.parametrize(
    "kwargs",
    [
        {"total_reservoir_capacity_m3": -1},
        {"sediment_volume_m3": -1},
        {"dead_storage_m3": -1},
        {"operational_reserve_m3": -1},
        {"sediment_volume_m3": 1001},
        {"total_reservoir_capacity_m3": True},
        {"dead_storage_m3": float("inf")},
    ],
)
def test_invalid_usable_storage_inputs_are_rejected(kwargs):
    values = {
        "total_reservoir_capacity_m3": 1000,
    }
    values.update(kwargs)
    with pytest.raises(ValueError):
        calculate_reservoir_usable_storage(**values)


def test_non_finite_usable_storage_output_is_rejected():
    with pytest.raises(ValueError, match="must be finite"):
        calculate_reservoir_usable_storage(1e308, 0, 0, 0)
