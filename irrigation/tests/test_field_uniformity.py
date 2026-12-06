import pytest

from irrigation.calculations import assess_field_distribution_uniformity

def test_uniform_catch_volumes_report_full_uniformity():
    result = assess_field_distribution_uniformity([10, 10, 10, 10, 10, 10, 10, 10])
    assert result["distribution_uniformity_low_quarter_percent"] == pytest.approx(100)
    assert result["christiansen_uniformity_coefficient_percent"] == pytest.approx(100)
    assert result["coefficient_of_variation_percent"] == pytest.approx(0)

def test_low_quarter_du_uses_lowest_quarter_samples():
    result = assess_field_distribution_uniformity([10, 10, 10, 10, 20, 20, 20, 20])
    assert result["low_quarter_sample_count"] == 2
    assert result["low_quarter_mean_volume"] == pytest.approx(10)
    assert result["mean_catch_volume"] == pytest.approx(15)
    assert result["distribution_uniformity_low_quarter_percent"] == pytest.approx(100 * 10 / 15)

def test_nonuniform_samples_report_lower_uniformity_and_positive_cv():
    result = assess_field_distribution_uniformity([5, 10, 15, 20])
    assert result["distribution_uniformity_low_quarter_percent"] == pytest.approx(40)
    assert result["christiansen_uniformity_coefficient_percent"] < 100
    assert result["coefficient_of_variation_percent"] > 0

@pytest.mark.parametrize("samples", [[], [1, 2, 3]])
def test_at_least_four_samples_are_required(samples):
    with pytest.raises(ValueError, match="at least four"):
        assess_field_distribution_uniformity(samples)

@pytest.mark.parametrize("bad", [-1, float("inf"), float("nan"), True, "2"])
def test_invalid_sample_volume_is_rejected(bad):
    with pytest.raises(ValueError, match="Catch volume"):
        assess_field_distribution_uniformity([1, 2, 3, bad])

def test_zero_mean_is_rejected():
    with pytest.raises(ValueError, match="Mean catch volume"):
        assess_field_distribution_uniformity([0, 0, 0, 0])