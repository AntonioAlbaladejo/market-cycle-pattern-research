import numpy as np
import pandas as pd
import pytest

from src import data, registry, scenarios, similarity


def _history(n: int = 1500, seed: int = 0) -> np.ndarray:
    return np.cumsum(np.random.default_rng(seed).normal(0.001, 0.02, n))


def test_classify_puts_each_threshold_in_the_deeper_scenario():
    dd = np.log([1.0, 0.901, 0.899, 0.801, 0.799])
    assert scenarios.classify(dd).tolist() == [0, 0, 1, 1, 2]


def test_like_present_keeps_the_nearest_fifth_and_the_present():
    flag, vol, rank = scenarios.like_present(_history())
    known = 1500 - scenarios.VOL_WEEKS
    assert flag.sum() == pytest.approx(0.2 * known, abs=2)
    assert flag[-1] and not flag[: scenarios.VOL_WEEKS].any()
    assert vol > 0 and 0 < rank <= 1


@pytest.mark.parametrize("scale", [0.01, 10])
def test_like_present_keeps_its_width_at_the_ends(scale):
    r = np.random.default_rng(1).normal(0, 0.02, 1500)
    r[-60:] *= scale
    flag, _, _ = scenarios.like_present(np.cumsum(r))
    assert flag.sum() == pytest.approx(0.2 * (1500 - scenarios.VOL_WEEKS), abs=2)


def test_separate_counts_non_overlapping_weeks():
    flag = np.zeros(100, bool)
    flag[[0, 5, 10, 11, 50]] = True
    assert scenarios.separate(flag, 10) == 3
    assert scenarios.separate(np.ones(100, bool), 10) == 10


def test_describe_matches_direct_quantiles_and_frequencies():
    lc = _history()
    ret, dd = similarity.outcomes(lc, 13)
    flag, _, _ = scenarios.like_present(lc)
    res = scenarios.describe(ret, dd, flag, 13, reps=200, seed=0)
    keep = flag & ~np.isnan(ret)
    assert res["weeks"] == keep.sum()
    direct = np.quantile(ret[keep], 0.5, method="inverted_cdf")
    assert res["stats"]["R_50"]["value"] == pytest.approx(direct)
    share = (np.expm1(dd[keep]) > -0.10).mean()
    assert res["stats"]["shallow"]["value"] == pytest.approx(share)
    assert sum(res["stats"][s]["value"] for s in scenarios.SCENARIOS) == pytest.approx(1)
    assert all(s["low"] <= s["high"] for s in res["stats"].values())


def _logged_tests(fdr: bool = False) -> None:
    r2 = {"vs_B0": {"R2": -0.1}, "vs_B1": {"R2": -0.2}}
    by_h = {str(h): {"dd": r2, "ret": r2} for h in scenarios.HORIZONS}
    h1 = {"H1a_pi": 0.3, "H1b_p": 0.5, "fdr_pass": {"H1a": fdr, "H1b.b": False}}
    registry.log("test", "H1", {}, h1)
    registry.log("test", "H2", {}, {"by_h": by_h, "decision": {"H2.0-dd": {"confirmed": False}}})
    registry.log("test", "H4", {}, {"dd": {"p": 0.7}, "ret": {"p": 0.4}})


def test_the_text_shows_the_rejections_and_the_levels(tmp_path, monkeypatch):
    monkeypatch.setattr(registry, "TRIALS", tmp_path / "trials.jsonl")
    _logged_tests()
    idx = pd.date_range(end=data.FREEZE, periods=3000, freq="W-FRI", name="week")
    w = pd.DataFrame({"close": np.exp(_history(3000))}, index=idx)
    res = scenarios.build(w, reps=50)
    text = scenarios.text(res)
    assert "Rejected as evidence" in text and "not probabilities" in text
    assert "8,045.89" in text and "2027-10-15" in text
    assert res["levels"]["shallow_out"] == pytest.approx(0.9 * w["close"].iloc[-1])
    assert len(res["analogue_ends"]) == 10


def test_verdicts_stop_if_a_rejection_no_longer_holds(tmp_path, monkeypatch):
    monkeypatch.setattr(registry, "TRIALS", tmp_path / "trials.jsonl")
    _logged_tests(fdr=True)
    with pytest.raises(ValueError):
        scenarios.verdicts()
