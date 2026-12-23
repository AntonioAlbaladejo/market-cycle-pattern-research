import pandas as pd
import pytest

from src import data


def _daily(dates, taken):
    d = pd.DataFrame(
        {"close": range(1, len(dates) + 1), "high": 0.0, "low": 0.0},
        index=pd.DatetimeIndex(dates),
        dtype=float,
    )
    d["high"], d["low"] = d["close"] + 0.5, d["close"] - 0.5
    d.attrs["downloaded_at"] = pd.Timestamp(taken, tz=data.NY)
    return d


DAYS = ["2026-10-26", "2026-10-27", "2026-10-30", "2026-11-02", "2026-11-03"]


def test_week_is_indexed_by_friday_with_last_close():
    w = data.to_weekly(_daily(DAYS, "2026-11-10 12:00"))
    assert list(w.index) == [pd.Timestamp("2026-10-30"), pd.Timestamp("2026-11-06")]
    assert list(w["close"]) == [3.0, 5.0]
    assert list(w["days"]) == [3, 2]
    assert w["high"].iloc[0] == 3.5 and w["low"].iloc[0] == 0.5


def test_week_in_progress_is_dropped():
    w = data.to_weekly(_daily(DAYS, "2026-11-04 10:00"))
    assert w.index[-1] == pd.Timestamp("2026-10-30")
    w = data.to_weekly(_daily(DAYS, "2026-11-06 15:59"))  # Friday, before the close
    assert w.index[-1] == pd.Timestamp("2026-10-30")
    w = data.to_weekly(_daily(DAYS, "2026-11-06 16:01"))  # holiday Friday: Tuesday's close counts
    assert w.index[-1] == pd.Timestamp("2026-11-06")


def test_research_loader_stops_at_freeze(monkeypatch):
    days = pd.bdate_range("2026-10-01", "2026-11-13")
    monkeypatch.setattr(data, "daily", lambda snapshot=None: _daily(days, "2026-11-20 00:00"))
    assert data.weekly().index[-1] == data.FREEZE
    assert data.weekly(forward=True).index[-1] == pd.Timestamp("2026-11-13")


def test_research_loader_refuses_a_snapshot_before_freeze(monkeypatch):
    days = pd.bdate_range("2026-10-01", "2026-10-30")
    monkeypatch.setattr(data, "daily", lambda snapshot=None: _daily(days, "2026-11-20 00:00"))
    with pytest.raises(ValueError):
        data.weekly()


def test_historical_tests_read_the_first_snapshot(monkeypatch):
    starts = {"first": "2026-09-01", "latest": "2026-10-01"}
    monkeypatch.setattr(data, "snapshots", lambda name="gspc": list(starts))

    def daily(snapshot=None):
        days = pd.bdate_range(starts[snapshot or "latest"], "2026-11-13")
        return _daily(days, "2026-11-20 00:00")

    monkeypatch.setattr(data, "daily", daily)
    assert data.weekly().index[0] == pd.Timestamp("2026-09-04")
    assert data.weekly(forward=True).index[0] == pd.Timestamp("2026-10-02")
