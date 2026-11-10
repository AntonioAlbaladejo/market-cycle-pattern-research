import pandas as pd
import pytest

from src import data, weekly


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
