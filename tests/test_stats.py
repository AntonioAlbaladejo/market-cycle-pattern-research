import numpy as np

from src import stats


def _ar1(n, phi, rng):
    e = rng.normal(size=n)
    x = np.empty(n)
    x[0] = e[0] / np.sqrt(1 - phi**2)
    for i in range(1, n):
        x[i] = phi * x[i - 1] + e[i]
    return x


def test_stationary_indices_have_the_requested_mean_block():
    rng = np.random.default_rng(0)
    idx = stats.stationary_indices(200_000, 20, rng)
    assert idx.min() >= 0 and idx.max() < 200_000
    breaks = np.flatnonzero(np.diff(idx) != 1).size + 1
    assert 18 < 200_000 / breaks < 22


def test_synthetic_path_reuses_the_returns():
    rng = np.random.default_rng(0)
    r = np.array([0.01, -0.02, 0.03, 0.005])
    p = stats.synthetic_path(r, 2, rng)
    assert p[0] == 0.0 and len(p) == 5
    assert set(np.round(np.diff(p), 10)) <= set(np.round(r, 10))


def test_circular_blocks_are_contiguous_and_joint():
    x = np.c_[np.arange(10.0), -np.arange(10.0)]
    m = stats.circular_block_means(x, block=10, reps=50, seed=1)
    np.testing.assert_allclose(m[:, 0], 4.5)  # one whole circular block is a rotation
    np.testing.assert_allclose(m[:, 1], -m[:, 0])


def test_mean_test_is_calibrated_on_dependent_noise():
    rng = np.random.default_rng(3)
    p = [stats.mean_test(_ar1(1500, 0.8, rng), block=60, reps=500, seed=i)["p"] for i in range(200)]
    rate = np.mean(np.array(p) < 0.05)
    assert rate <= 0.10
    assert 0.35 < np.mean(p) < 0.65  # roughly uniform


def test_mean_test_detects_a_planted_effect():
    rng = np.random.default_rng(4)
    hits = [
        stats.mean_test(_ar1(1500, 0.8, rng) + 0.5, block=60, reps=500, seed=i)["p"] < 0.05
        for i in range(50)
    ]
    assert np.mean(hits) >= 0.9


def test_fdr():
    assert stats.fdr([0.01, 0.04, 0.03, 0.5]) == [True, False, False, False]
    assert stats.fdr([0.01, 0.04, 0.02, 0.5]) == [True, False, True, False]
    assert stats.fdr([0.03, 0.035, 0.04, 0.045]) == [True] * 4  # step-up: the largest passes
    assert stats.fdr([0.2, 0.3]) == [False, False]


def test_circular_indices_are_fixed_blocks():
    idx = stats.circular_indices(100, 10, np.random.default_rng(0))
    assert len(idx) == 100
    for b in range(10):
        assert np.all(np.diff(idx[b * 10 : b * 10 + 10]) % 100 == 1)
