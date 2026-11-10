import numpy as np
import pytest

from src import distance as ds


@pytest.fixture
def walk():
    rng = np.random.default_rng(1)
    return np.log(100) + np.cumsum(rng.normal(0.001, 0.02, 400))


def test_shift_invariant_but_not_scale_invariant(walk):
    x = walk[:50]
    assert ds.distance(x, x + 3.7) == pytest.approx(0.0, abs=1e-12)
    assert ds.distance(x, 2 * x) > 0.01  # doubling every log move is a different path


def test_to_query_matches_brute_force(walk):
    q = walk[300:340]
    fast = ds.to_query(walk, q)
    slow = [ds.distance(walk[j : j + 40], q) for j in range(len(walk) - 40 + 1)]
    np.testing.assert_allclose(fast, slow, atol=1e-9)
    assert fast[300] == pytest.approx(0.0, abs=1e-6)


def test_pairwise_matches_to_query(walk):
    m = ds.pairwise(walk, 30)
    np.testing.assert_allclose(m, m.T, atol=1e-12)
    for i in (0, 77, len(m) - 1):
        np.testing.assert_allclose(m[i], ds.to_query(walk, walk[i : i + 30]), atol=1e-7)


def test_profile_respects_exclusion(walk):
    m = ds.pairwise(walk, 30)
    p, nn = ds.profile(m, exclusion=30)
    assert np.all(np.abs(nn - np.arange(len(m))) >= 30)
    i = 123
    allowed = [j for j in range(len(m)) if abs(j - i) >= 30]
    assert p[i] == pytest.approx(min(m[i, j] for j in allowed))


def test_top_k_is_greedy_and_spaced():
    d = np.array([0.1, 0.05, 0.06, 0.5, 0.07, 0.9, 0.2, 0.01])
    assert list(ds.top_k(d, 3, exclusion=2)) == [7, 1, 4]
    assert list(ds.top_k(d, 3, exclusion=2, eligible=5)) == [1, 4]  # only 2 fit in 5 positions
    assert list(ds.top_k(d, 3, exclusion=1)) == [7, 1, 2]


def test_planted_twin_is_found(walk):
    rng = np.random.default_rng(2)
    series = np.log(100) + np.cumsum(rng.normal(0.0, 0.02, 1000))
    twin = series[100:160] - series[100] + series[800]  # same moves, shifted level
    series[800:860] = twin
    p = ds.to_query(series[:700], series[800:860])
    assert p.argmin() == 100
