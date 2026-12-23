import numpy as np
import pandas as pd
import pytest

from src import analog, data, registry, weekly


def ny(s: str) -> pd.Timestamp:
    return pd.Timestamp(s, tz=data.NY)


@pytest.mark.parametrize(
    "now, week",
    [
        ("2026-11-10 17:00", "2026-11-06"),  # Tuesday
        ("2026-11-13 15:59", "2026-11-06"),  # Friday, before the close
        ("2026-11-13 16:01", "2026-11-13"),  # Friday, after the close
        ("2026-11-14 04:00", "2026-11-13"),  # Saturday
        ("2026-11-16 09:00", "2026-11-13"),  # Monday
    ],
)
def test_expected_week(now, week):
    assert weekly.expected_week(ny(now)) == pd.Timestamp(week)


def test_expected_week_from_madrid_time():
    # 22:30 in Madrid on a Friday is 16:30 in New York: that Friday has closed
    now = pd.Timestamp("2026-11-13 22:30", tz="Europe/Madrid")
    assert weekly.expected_week(now) == pd.Timestamp("2026-11-13")


def test_needs_download():
    week = pd.Timestamp("2026-11-13")
    now = ny("2026-11-14 10:00")
    assert weekly.needs_download(week, now, None)
    assert weekly.needs_download(week, now, ny("2026-11-13 12:00"))  # before the close
    assert not weekly.needs_download(week, now, ny("2026-11-14 08:00"))  # after, recent
    assert weekly.needs_download(week, now, ny("2026-11-14 03:00"))  # after, stale


def test_existing_report_means_no_work(tmp_path, monkeypatch):
    monkeypatch.setattr(weekly, "REPORTS", tmp_path)
    (tmp_path / "2026-11-13.md").write_text("done")
    monkeypatch.setattr(weekly, "_last_taken", lambda: pytest.fail("must not touch the data"))
    assert weekly.run(ny("2026-11-14 10:00")) is None


def _history(last: str, shifts: dict[str, float] | None = None, analogue: str = "A3"):
    """A random walk to the freeze, then the path of one analogue plus the given log shifts."""
    idx = pd.date_range("1997-01-03", last, freq="W-FRI", name="week")
    steps = np.random.default_rng(0).normal(0, 0.02, len(idx))
    lc = pd.Series(7.0 + np.cumsum(steps), index=idx)
    _, _, lag, offset = weekly.H5_ANALOGUES[analogue]
    for week in idx[idx > data.FREEZE]:
        lc[week] = lc[week - pd.Timedelta(weeks=lag)] + offset
    for week, shift in (shifts or {}).items():
        lc[week] += shift
    return pd.DataFrame({"close": np.exp(lc), "days": 5})


def test_h5_frozen_parameters_match_the_registration():
    for start, end, lag, _ in weekly.H5_ANALOGUES.values():
        assert analog.weeks_between(pd.Timestamp(end), data.FREEZE) == lag
        assert analog.weeks_between(pd.Timestamp(start), pd.Timestamp(end)) + 1 == analog.W
    assert weekly.H5_ANALOGUES["A3"][2:] == (analog.LAG, analog.OFFSET)
    assert analog.weeks_between(weekly.H5_LAST_SEEN, weekly.H5_END) == 52


@pytest.mark.skipif(not data.snapshots(), reason="needs a downloaded snapshot")
def test_h5_offsets_match_the_data_at_the_freeze():
    lc = np.log(data.weekly()["close"])
    for start, end, _, offset in weekly.H5_ANALOGUES.values():
        assert lc.iloc[-analog.W :].mean() - lc.loc[start:end].mean() == pytest.approx(
            offset, abs=1e-6
        )


@pytest.mark.parametrize("name", ["A1", "A2", "A3"])
def test_h5_no_error_for_the_analogue_that_is_followed(name):
    h5 = weekly.h5_status(_history("2027-01-08", analogue=name))
    for other in weekly.H5_ANALOGUES:
        followed = h5["tracking_error_from_freeze"][other] == pytest.approx(0, abs=1e-9)
        assert followed == (other == name)


def test_h5_primary_window_excludes_the_weeks_already_seen():
    h5 = weekly.h5_status(_history("2026-12-25", {"2026-12-11": 0.5, "2026-12-25": -0.2}))
    assert (h5["primary_weeks"], h5["forward_weeks"]) == (2, 7)
    assert h5["deviation_latest"]["A3"] == pytest.approx(-0.2)
    assert h5["tracking_error_primary"]["A3"] == pytest.approx(np.sqrt(0.04 / 2))
    assert h5["tracking_error_from_freeze"]["A3"] == pytest.approx(np.sqrt(0.29 / 7))


def test_h5_primary_window_stops_at_its_end():
    h5 = weekly.h5_status(_history("2027-12-24", {"2027-12-17": 0.5}))
    assert h5["primary_weeks"] == 52
    assert h5["tracking_error_primary"]["A3"] == pytest.approx(0, abs=1e-9)


def test_h5_before_the_primary_window_has_no_primary_error():
    h5 = weekly.h5_status(_history("2026-12-11"))
    assert h5["primary_weeks"] == 0 and h5["tracking_error_primary"]["A3"] is None
    assert "n/a" in "\n".join(weekly.h5_section(h5))


@pytest.mark.parametrize("last", ["2026-12-18", "2027-12-10"])
def test_h5_section_gives_no_verdict(last):
    text = "\n".join(weekly.h5_section(weekly.h5_status(_history(last))))
    assert "Not a result" in text and "read once" in text
    for word in ("holds.", "fails", "best", "lowest", "rank"):
        assert word not in text.replace("whether H5 holds.", "")


def test_run_reports_and_logs_h3_and_h5(tmp_path, monkeypatch):
    w = _history("2026-12-18")
    d = pd.DataFrame()
    d.attrs["snapshot"] = "test.parquet"
    monkeypatch.setattr(weekly, "REPORTS", tmp_path)
    monkeypatch.setattr(registry, "TRIALS", tmp_path / "trials.jsonl")
    monkeypatch.setattr(weekly, "_last_taken", lambda: ny("2026-12-19 09:00"))
    monkeypatch.setattr(data, "weekly", lambda forward: w)
    monkeypatch.setattr(data, "daily", lambda: d)
    monkeypatch.setattr(weekly.quality, "revisions", dict)
    monkeypatch.setattr(weekly.quality, "fred_check", lambda d: {})
    monkeypatch.setattr(analog, "plot_status", lambda *a: None)
    monkeypatch.setattr(weekly, "notify", lambda *a, **k: None)
    text = weekly.run(ny("2026-12-19 10:00")).read_text()
    assert "analogue holds" not in text
    assert text.index("## H3") < text.index("## H5") < text.index("## Data checks")
    assert [r["hypothesis"] for r in registry.records()] == ["H3", "H5"]
