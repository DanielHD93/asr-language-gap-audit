import numpy as np
import pytest

from audit.stats import (bonferroni_level, bootstrap_indices, holm, p_gap_above, p_gap_below,
                         percentile_interval, resampled_rates, verdict)


def test_bootstrap_is_deterministic_for_a_seed():
    a = bootstrap_indices(60, 2000, seed=12345)
    b = bootstrap_indices(60, 2000, seed=12345)
    c = bootstrap_indices(60, 2000, seed=12346)
    assert a.shape == (2000, 60)
    assert np.array_equal(a, b)
    assert not np.array_equal(a, c)
    assert a.min() >= 0 and a.max() < 60


def test_identity_resample_gives_pooled_rate():
    errors = np.array([[1, 0, 3], [2, 2, 2]])
    lengths = np.array([[10, 5, 5], [4, 4, 4]])
    rates = resampled_rates(errors, lengths, np.arange(3)[None, :])
    assert rates[:, 0] == pytest.approx([4 / 20, 6 / 12])


def test_pairing_uses_the_same_sentences_for_all_languages():
    rng = np.random.default_rng(0)
    errors = rng.integers(0, 5, size=(1, 30))
    lengths = rng.integers(5, 15, size=(1, 30))
    both_e, both_l = np.vstack([errors, errors]), np.vstack([lengths, lengths])
    rates = resampled_rates(both_e, both_l, bootstrap_indices(30, 500, seed=1))
    assert np.all(rates[0] - rates[1] == 0)          # identical languages: gap 0 in every replicate


def test_percentile_interval():
    samples = np.arange(1001, dtype=float)
    assert percentile_interval(samples, 0.95) == pytest.approx((25.0, 975.0))


def test_bonferroni_level():
    assert bonferroni_level(0.05, 7) == pytest.approx(1 - 0.05 / 7)
    assert bonferroni_level(0.05, 1) == pytest.approx(0.95)


@pytest.mark.parametrize("lo, hi, expected", [
    (-3.0, 9.9, "met"),       # entirely below delta
    (10.1, 25.0, "missed"),   # entirely above delta
    (5.0, 15.0, "open"),      # contains delta
    (5.0, 10.0, "open"),      # touches delta
    (10.0, 12.0, "open"),
])
def test_verdict(lo, hi, expected):
    assert verdict(lo, hi, 10.0) == expected


def test_one_sided_p_values():
    gaps = np.array([1.0, 5.0, 12.0, 20.0])
    assert p_gap_below(gaps, 10.0) == pytest.approx((1 + 2) / 5)
    assert p_gap_above(gaps, 10.0) == pytest.approx((1 + 2) / 5)
    assert p_gap_below(np.zeros(1999), 10.0) == pytest.approx(1 / 2000)


def test_holm_known_example():
    assert holm([0.01, 0.04, 0.03, 0.005]) == pytest.approx([0.03, 0.06, 0.06, 0.02])
    assert holm([0.5, 0.9]) == pytest.approx([1.0, 1.0])
    assert holm([0.01]) == pytest.approx([0.01])
