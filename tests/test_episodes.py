import numpy as np
import pandas as pd
import pytest

from src import episodes as E


def _path(depth: float, rally: float, n: int = 600) -> np.ndarray:
    """Flat at 100, a fall to 100·(1 − depth) at week 300, a linear rally to `rally` above the low
    by week 380, then flat."""
    c = np.full(n, 100.0)
    low = 100 * (1 - depth)
    c[280:301] = np.linspace(100, low, 21)
    c[300:381] = np.linspace(low, low * (1 + rally), 81)
    c[381:] = low * (1 + rally)
    return c


def test_detects_a_correction_then_rally():
    ev = E.detect(_path(0.20, 0.52))
    assert not ev.empty
    first = ev.iloc[0]
    assert first["low_at"] == 300
    assert first["t"] == 370  # 80 + 0.52 per week passes 116 (45 %) in week 70 after the low
    assert first["depth"] == pytest.approx(0.20)


def test_rally_must_reach_the_threshold_by_the_event_week():
    ev = E.detect(_path(0.20, 0.50))
    for _, e in ev.iterrows():
        assert e["rally"] >= 0.45
        assert 60 <= e["t"] - e["low_at"] <= 100


@pytest.mark.parametrize("depth, rally", [(0.30, 0.60), (0.10, 0.60), (0.20, 0.30)])
def test_rejects_other_shapes(depth, rally):
    assert E.detect(_path(depth, rally)).empty


def test_near_high_condition():
    c = _path(0.20, 0.60)
    c[390:] = c[380] * 0.85  # 15 % off the high after the rally
    ev = E.detect(c)
    assert ev["t"].max() < 390


def test_detection_is_invariant_to_the_future():
    rng = np.random.default_rng(3)
    c = 100 * np.exp(np.cumsum(rng.normal(0.002, 0.03, 3000)))
    cut = 2000
    before = E.detect(c)
    changed = c.copy()
    changed[cut + 1 :] *= np.exp(np.cumsum(rng.normal(-0.01, 0.05, len(c) - cut - 1)))
    after = E.detect(changed)
    keep = [x[x["t"] <= cut].reset_index(drop=True) for x in (before, after)]
    pd.testing.assert_frame_equal(*keep)


def test_episodes_merge_close_lows():
    t, low = [100, 101, 102, 300, 301], [30, 30, 40, 230, 231]
    ev = pd.DataFrame({"t": t, "low_at": low, "depth": 0.2, "rally": 0.5})
    ep = E.episodes(ev)
    assert list(ep["first"]) == [100, 300]
    assert list(ep["weeks"]) == [3, 2]


def test_spaced_draws():
    rng = np.random.default_rng(0)
    d = E.spaced_draws(10, 1000, 8, 52, 5000, rng)
    assert d.min() >= 10 and d.max() <= 1000
    assert (np.diff(d, axis=1) >= 52).all()
    assert abs(d.mean() - 505) < 15  # symmetric over the range
    assert len({tuple(r) for r in d[:50]}) == 50  # not a fixed pattern


def test_correction_inside_a_bull_market():
    # rising from 50 to 100 over 300 weeks: the correction low (80) is above closes two years back
    c = _path(0.20, 0.52)
    c[:280] = np.linspace(50, 100, 280)
    ev = E.detect(c)
    assert not ev.empty and ev.iloc[0]["low_at"] == 300
    assert ev.iloc[0]["depth"] == pytest.approx(0.20)


def test_table_lists_episodes_with_dates():
    c = _path(0.20, 0.52)
    w = pd.DataFrame({"close": c}, index=pd.date_range("1990-01-05", periods=len(c), freq="W-FRI"))
    t = E.table(w)
    assert len(t) == 1
    assert t.loc[0, "event"] == w.index[370].date()
    assert t.loc[0, "depth"] == pytest.approx(-0.20)
