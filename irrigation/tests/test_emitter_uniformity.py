import pytest

from irrigation.calculations import assess_emitter_flow_uniformity


def test_uniform_emitter_flows_give_full_uniformity_and_zero_cv():
    result = assess_emitter_flow_uniformity([4, 4, 4, 4, 4, 4, 4, 4])
    assert result["uniformity"]["low_quarter_discharge_uniformity_percent"] == pytest.approx(100)
    assert result["uniformity"]["flow_coefficient_of_variation_percent"] == pytest.approx(0)
    assert result["uniformity"]["low_quarter_sample_count"] == 2


def test_nonuniform_emitter_flows_calculate_low_quarter_and_cv():
    result = assess_emitter_flow_uniformity([2, 3, 4, 5])
    assert result["uniformity"]["mean_emitter_flow_lph"] == pytest.approx(3.5)
    assert result["uniformity"]["low_quarter_mean_flow_lph"] == pytest.approx(2)
    assert result["uniformity"]["low_quarter_discharge_uniformity_percent"] == pytest.approx(
        2 / 3.5 * 100
    )
    assert result["uniformity"]["flow_coefficient_of_variation_percent"] > 0


def test_low_quarter_count_uses_ceiling_for_odd_sample_sizes():
    result = assess_emitter_flow_uniformity([1, 2, 3, 4, 5])
    assert result["uniformity"]["low_quarter_sample_count"] == 2
    assert result["uniformity"]["low_quarter_mean_flow_lph"] == pytest.approx(1.5)


@pytest.mark.parametrize(
    "flows",
    [
        [],
        [1, 2, 3],
        [0, 1, 2, 3],
        [1, 2, -1, 3],
        [1, 2, float("inf"), 3],
        [1, 2, True, 3],
    ],
)
def test_invalid_emitter_flow_samples_are_rejected(flows):
    with pytest.raises(ValueError):
        assess_emitter_flow_uniformity(flows)


def test_extreme_emitter_flow_variation_is_rejected():
    with pytest.raises(ValueError, match="supported numeric range"):
        assess_emitter_flow_uniformity([1e308, 1e308, 1e-308, 1e-308])
