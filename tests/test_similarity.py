import numpy as np
import pytest

from src import similarity as sim


def test_outcomes_by_hand():
    lc = np.log([100, 110, 90, 95, 120.0])
    ret, dd = sim.outcomes(lc, 2)
    assert ret[0] == pytest.approx(np.log(90 / 100))
    assert dd[0] == pytest.approx(np.log(90 / 100))
    assert ret[1] == pytest.approx(np.log(95 / 110))
    assert dd[1] == pytest.approx(np.log(90 / 110))
    assert dd[2] == 0.0  # never below the starting close
    assert np.isnan(ret[3]) and np.isnan(dd[3])


def test_h1b_p_counts_ties_and_the_observation():
    assert sim.h1b_p(0.5, np.array([0.4, 0.5, 0.6, 0.7])) == pytest.approx(3 / 5)
    assert sim.h1b_p(0.1, np.array([0.4, 0.5])) == pytest.approx(1 / 3)


def test_synthetic_search_finds_closer_matches_for_a_planted_twin():
    rng = np.random.default_rng(0)
    r = rng.normal(0.001, 0.02, 3000)
    q = np.r_[0.0, np.cumsum(rng.normal(0.001, 0.02, 59))]
    r[1000:1059] = np.diff(q)  # plant the query's moves in the history
    hist = np.r_[0.0, np.cumsum(r)]
    observed = sim.ds.to_query(hist, q).min()
    assert observed == pytest.approx(0.0, abs=1e-6)  # sqrt of a ~1e-16 residual
    # short blocks almost never copy the 59 planted moves whole
    synthetic = sim.best_in_synthetic(q, r, reps=50, block=5, seed=1)
    assert sim.h1b_p(observed, synthetic) == pytest.approx(1 / 51)


def test_long_blocks_can_copy_a_twin_into_the_null():
    rng = np.random.default_rng(0)
    r = rng.normal(0.001, 0.02, 600)
    q = np.r_[0.0, np.cumsum(rng.normal(0.001, 0.02, 59))]
    r[100:159] = np.diff(q)
    synthetic = sim.best_in_synthetic(q, r, reps=200, block=150, seed=1)
    assert (synthetic < 1e-6).mean() > 0.05  # a known cost in power of resampling real blocks


def test_fixed_blocks_cannot_copy_a_window_whole():
    rng = np.random.default_rng(0)
    r = rng.normal(0.001, 0.02, 600)
    q = np.r_[0.0, np.cumsum(rng.normal(0.001, 0.02, 59))]
    r[100:159] = np.diff(q)
    synthetic = sim.best_in_synthetic(q, r, reps=200, block=13, seed=1, kind="circular")
    assert synthetic.min() > 1e-3
