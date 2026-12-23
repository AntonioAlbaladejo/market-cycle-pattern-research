import numpy as np
import pandas as pd
import pytest

from src import conditional as cd


@pytest.fixture
def walk():
    rng = np.random.default_rng(5)
    calm = np.repeat([0.012, 0.035, 0.012, 0.03], 200)
    return np.cumsum(rng.standard_t(4, 800) * calm + 0.001)


ORIGINS = {13: np.arange(300, 787, 9), 52: np.arange(300, 748, 9)}


@pytest.mark.parametrize("name", cd.HYPOTHESES)
def test_forecasts_are_invariant_to_the_future(walk, name):
    cut = 600
    origins = {h: np.arange(300, cut + 1, 10) for h in (13, 52)}
    _, f, f0 = cd.forecasts(name, walk, origins)
    changed = walk.copy()
    changed[cut + 1 :] += np.random.default_rng(9).normal(-0.02, 0.2, len(walk) - cut - 1).cumsum()
    y, g, g0 = cd.forecasts(name, changed, origins)
    for h in origins:
        np.testing.assert_allclose(g[h], f[h], atol=1e-12)
        np.testing.assert_allclose(g0[h], f0[h], atol=1e-12)
    assert not np.array_equal(y[52], cd.forecasts(name, walk, origins)[0][52])


def test_the_baseline_counts_every_known_week(walk):
    _, _, f0 = cd.forecasts("H7", walk, ORIGINS)
    c = cd.cumulative(walk, 52)
    for i, t in enumerate(ORIGINS[52]):
        np.testing.assert_allclose(f0[52][i], c[: t - 52 + 1].mean(axis=0))


def test_volatility_condition_matches_its_definition(walk):
    _, f, _ = cd.forecasts("H6", walk, ORIGINS)
    vol = cd.volatility(walk)
    for h, origins in ORIGINS.items():
        c = cd.cumulative(walk, h)
        for i, t in enumerate(origins):
            rank = pd.Series(vol[: t + 1]).rank().to_numpy()
            gap = np.abs(rank[: t - h + 1] - rank[t])
            known = np.sort(gap[~np.isnan(gap)])
            near = gap <= known[int(np.ceil(len(known) / 5)) - 1]
            np.testing.assert_allclose(f[h][i], c[: t - h + 1][near].mean(axis=0))


def test_phase_condition_matches_its_definition(walk):
    _, f, _ = cd.forecasts("H7", walk, ORIGINS)
    close = np.exp(walk)
    up = np.array([close[t] > close[max(t - 39, 0) : t + 1].mean() for t in range(len(walk))])
    for h, origins in ORIGINS.items():
        c = cd.cumulative(walk, h)
        for i, t in enumerate(origins):
            weeks = np.arange(39, t - h + 1)
            same = weeks[up[weeks] == up[t]]
            np.testing.assert_allclose(f[h][i], c[same].mean(axis=0))


def test_score_rewards_the_truth_and_not_the_baseline():
    y = (np.random.default_rng(0).random((400, 1)) < 0.7).astype(float) * [[1.0, 1.0]]
    f0 = np.full((400, 2), 0.7)
    same = cd.score(y, f0, f0, block=20, reps=200, seed=0)
    perfect = cd.score(y, y, f0, block=20, reps=200, seed=0)
    assert same["skill"] == 0.0
    assert perfect["skill"] == pytest.approx(1.0) and perfect["p"] < 0.01


def test_planted_histories_carry_their_effect():
    r = np.random.default_rng(1).normal(0.001, 0.024, 40_000)
    x = np.diff(cd.planted_volatility(r, np.random.default_rng(2)))
    local = pd.Series(x).rolling(26).std().dropna()
    assert local.quantile(0.1) == pytest.approx(0.012, rel=0.25)
    assert local.quantile(0.9) == pytest.approx(0.035, rel=0.25)

    lc = cd.planted_phase(r, np.random.default_rng(2))
    ph, x = cd.phase(lc)[:-1], np.diff(lc)
    assert x[ph == 1].mean() == pytest.approx(0.003, abs=0.0006)
    assert x[ph == 0].mean() == pytest.approx(-0.001, abs=0.0006)


def test_tests_not_run_stay_in_the_family():
    good = {"p": 0.02, "decades": {d: 0.1 for d in range(7)}}
    alone = cd.decide({("H7", 52): good})
    assert len(alone) == 6
    assert not alone["H7-52"]["confirmed"]  # 0.02 is above 0.05 / 6
    strong = cd.decide({("H7", 52): good | {"p": 0.001}})
    assert strong["H7-52"]["confirmed"] and not strong["H6-52"]["run"]
    shaky = {"p": 0.001, "decades": {d: 0.1 if d < 4 else -0.1 for d in range(7)}}
    assert not cd.decide({("H7", 52): shaky})["H7-52"]["confirmed"]


def test_nothing_runs_without_its_checks(monkeypatch):
    logged = [{"kind": "validation", "hypothesis": "H6", "results": {"runnable": []}}]
    monkeypatch.setattr(cd.registry, "records", lambda: logged)
    with pytest.raises(SystemExit, match="H7"):
        cd.run()
    logged.append({"kind": "validation", "hypothesis": "H7", "results": {"runnable": []}})
    with pytest.raises(SystemExit, match="nothing is run"):
        cd.run()
