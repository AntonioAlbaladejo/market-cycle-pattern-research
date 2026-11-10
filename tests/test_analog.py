import numpy as np
import pandas as pd
import pytest

from src import analog, data


def _weeks(forward: list[tuple[str, float]]) -> pd.DataFrame:
    """Weekly closes: flat history, the frozen peak, 7,500 to the freeze, then `forward` levels
    from each given week on."""
    idx = pd.date_range("1997-01-03", "2029-12-28", freq="W-FRI")
    c = pd.Series(1000.0, index=idx)
    c.loc["2024-01-01":] = 7500.0
    c.loc[analog.PEAK_WEEK] = analog.PEAK
    for week, level in forward:
        c.loc[week:] = level
    last = max([data.FREEZE] + [pd.Timestamp(wk) for wk, _ in forward])
    return pd.DataFrame({"close": c.loc[: last + pd.Timedelta(weeks=1)]})


def test_new_high_invalidates():
    res = analog.status(_weeks([("2026-11-13", 7600), ("2027-01-08", 8100)]))
    assert res["outcome"] == "invalidated by I1 in the week ending 2027-01-08"


def test_a_new_high_within_three_percent_does_not():
    res = analog.status(_weeks([("2026-11-13", 8000)]))
    assert res["outcome"] == "not invalidated so far"


def test_no_decline_by_the_deadline_invalidates():
    res = analog.status(_weeks([("2026-11-13", 7000), ("2027-10-22", 7000)]))
    assert res["outcome"] == "invalidated by I2 in the week ending 2027-10-15"


def test_decline_measured_from_the_running_peak():
    # a new high of 8,000 (allowed) then 6,700: 16 % below 8,000 but only 14 % below 7,811.54
    res = analog.status(_weeks([("2027-01-08", 8000), ("2027-06-04", 6700), ("2027-10-22", 6700)]))
    assert res["I2_met"] and res["outcome"] == "not invalidated so far"


def test_survival_at_the_horizon():
    res = analog.status(_weeks([("2027-03-05", 6000), ("2029-04-20", 5000)]))
    assert res["outcome"] == "survived"


def test_a_new_high_after_the_decline_still_invalidates():
    res = analog.status(_weeks([("2027-03-05", 6000), ("2028-06-02", 8100)]))
    assert res["outcome"] == "invalidated by I1 in the week ending 2028-06-02"


@pytest.mark.skipif(not data.snapshots(), reason="needs a downloaded snapshot")
def test_frozen_parameters_match_the_reconstruction():
    table = analog.reconstruct(data.weekly())
    best = table["distance"].idxmin()
    assert best == analog.LAG
    assert table.loc[best, "offset"] == pytest.approx(analog.OFFSET, abs=1e-6)
    assert table.loc[best, "bars"] == analog.W
    peak = data.weekly()["close"].loc["2025-04-11":]
    assert peak.max() == pytest.approx(analog.PEAK, abs=0.005)
    assert peak.idxmax() == analog.PEAK_WEEK
    assert np.isclose(analog.I1_LEVEL, 8045.886, atol=1e-3)
