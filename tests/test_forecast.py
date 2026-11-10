import numpy as np
import pandas as pd
import pytest

from src import forecast as fc
from src.similarity import outcomes


@pytest.fixture
def walk():
    rng = np.random.default_rng(5)
    return np.log(100) + np.cumsum(rng.standard_t(4, 900) * 0.02 + 0.001)


def test_baselines_use_only_known_outcomes():
    rng = np.random.default_rng(0)
    n, h = 60, 5
    y = rng.normal(size=n)
    y[-h:] = np.nan  # unknown at the end, as forward outcomes are
    x = np.c_[np.ones(n), rng.normal(size=n), rng.normal(size=n)]
    x[:3] = np.nan  # features undefined during warm-up
    origins = np.array([30, 54])
    b0, b1 = fc.baselines(y, x, origins, h)
    for i, t in enumerate(origins):
        known = y[: t - h + 1]
        assert b0[i] == pytest.approx(np.nanmean(known))
        rows = np.arange(3, t - h + 1)
        beta, *_ = np.linalg.lstsq(x[rows], y[rows], rcond=None)
        assert b1[i] == pytest.approx(x[t] @ beta)


def test_analogues_end_before_the_gap(walk):
    cfg = fc.Config(W=60, k=3, h=20)
    origins = np.arange(400, 880, 37)
    chosen = fc.select(fc.distances(walk, cfg), origins, cfg, gap=60)
    for t, ends in zip(origins, chosen, strict=True):
        assert len(ends) == 3
        assert np.all(ends <= t - 60)
        assert np.all(np.diff(np.sort(ends)) >= 30)


def test_forecasts_are_invariant_to_the_future(walk):
    cfg = fc.Config(W=60, k=3, h=20)
    cut = 600
    origins = np.arange(300, cut + 1, 10)
    x = fc.trailing_features(walk, cfg.W)

    def forecasts(lc):
        _, dd = outcomes(lc, cfg.h)
        chosen = fc.select(fc.distances(lc, cfg), origins, cfg, gap=cfg.W)
        a = np.array([dd[e].mean() for e in chosen])
        b0, b1 = fc.baselines(dd, fc.trailing_features(lc, cfg.W), origins, cfg.h)
        return a, b0, b1

    before = forecasts(walk)
    changed = walk.copy()
    changed[cut + 1 :] += np.random.default_rng(9).normal(0, 0.3, len(walk) - cut - 1).cumsum()
    after = forecasts(changed)
    for b, a in zip(before, after, strict=True):
        np.testing.assert_allclose(a, b, atol=1e-12)
    assert np.isfinite(x[cfg.W :]).all()


def test_score_is_zero_for_identical_forecasts():
    y = np.random.default_rng(1).normal(size=300)
    base = np.zeros(300)
    s = fc.score(y, base, base, block=20, reps=200, seed=0)
    assert s["R2"] == 0.0


def test_score_sees_a_perfect_forecast():
    y = np.random.default_rng(1).normal(size=300)
    s = fc.score(y, y, np.zeros(300), block=20, reps=200, seed=0)
    assert s["R2"] == pytest.approx(1.0)
    assert s["p"] < 0.01


def test_decades_and_stability():
    idx = pd.date_range("1960-01-01", periods=4, freq="20YS")
    y = np.array([1.0, 1.0, 1.0, 1.0])
    d = fc.by_decade(idx, y, model=np.array([1, 1, 0, 1.0]), base=np.zeros(4))
    assert d == {1960: 1.0, 1980: 1.0, 2000: 0.0, 2020: 1.0}
    assert not fc.stable(d)
    assert fc.stable({k: 0.1 for k in range(7)})
