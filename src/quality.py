"""Structural data checks: gaps, stale values, OHLC coverage, revisions and cross-source agreement.

uv run python -m src.quality
"""

import logging

import numpy as np
import pandas as pd

from src import data

log = logging.getLogger(__name__)

# Closes widely published for well-known turning points, used to check the long history, which no
# free second source covers.
REFERENCE_CLOSES = {
    "1987-10-19": 224.84,
    "2000-03-24": 1527.46,
    "2002-10-09": 776.76,
    "2007-10-09": 1565.15,
    "2009-03-09": 676.53,
    "2020-02-19": 3386.15,
    "2020-03-23": 2237.40,
}


def ohlc_coverage(d: pd.DataFrame) -> dict:
    """First dates with real highs and lows, and how often the open is just the previous close."""
    flat = (d["high"] == d["close"]) & (d["low"] == d["close"])
    o_prev = d["open"].round(2) == d["close"].shift().round(2)
    by_decade = o_prev.groupby(d.index.year // 10 * 10).mean().round(2)
    return {
        "first_real_high_low": str(d.index[~flat][0].date()),
        "flat_days_after_1962": int(flat.loc["1962":].sum()),
        "open_equals_previous_close_by_decade": {int(k): float(v) for k, v in by_decade.items()},
    }


def gaps(d: pd.DataFrame, days: int = 5) -> dict:
    """Calendar gaps longer than `days` between consecutive trading days."""
    g = pd.Series(d.index[1:] - d.index[:-1], index=d.index[1:])
    return {str(k.date()): v.days for k, v in g[g > pd.Timedelta(days=days)].items()}


def stale(d: pd.DataFrame, run: int = 3) -> list[str]:
    """Dates ending a run of at least `run` identical consecutive closes."""
    same = d["close"].diff().eq(0)
    streak = same.groupby((~same).cumsum()).cumsum()
    return [str(x.date()) for x in streak[streak >= run - 1].index]


def extreme_moves(d: pd.DataFrame, threshold: float = 0.10) -> dict:
    r = np.log(d["close"]).diff()
    return {str(k.date()): round(float(v), 4) for k, v in r[r.abs() > threshold].items()}


def reference_check(d: pd.DataFrame) -> dict:
    """Relative error against REFERENCE_CLOSES."""
    return {k: round(float(d["close"].loc[k] / v - 1), 6) for k, v in REFERENCE_CLOSES.items()}


def fred_check(d: pd.DataFrame) -> dict:
    """Agreement with FRED's official closes over their common dates."""
    snaps = data.snapshots("fred_sp500")
    if not snaps:
        return {"status": "no FRED snapshot"}
    f = data.daily("fred_sp500", snaps[-1])["close"]
    both = pd.concat([d["close"], f], axis=1, keys=["yahoo", "fred"], join="inner").dropna()
    both = both.loc[: d.attrs["downloaded_at"].tz_localize(None).normalize() - pd.Timedelta(days=1)]
    rel = (both["yahoo"] / both["fred"] - 1).abs()
    return {
        "common_days": len(both),
        "from": str(both.index[0].date()),
        "to": str(both.index[-1].date()),
        "max_abs_rel_diff": float(rel.max()),
        "days_above_1e-4": int((rel > 1e-4).sum()),
        "missing_in_yahoo": int(len(f.loc[both.index[0] : both.index[-1]]) - len(both)),
    }


def revisions(name: str = "gspc", until: pd.Timestamp = data.FREEZE) -> dict:
    """Changes in closes up to `until` between the first and the latest snapshot."""
    snaps = data.snapshots(name)
    if len(snaps) < 2:
        return {"snapshots": len(snaps)}
    a = data.daily(name, snaps[0])["close"].loc[:until]
    b = data.daily(name, snaps[-1])["close"].loc[:until]
    both = pd.concat([a, b], axis=1, keys=["first", "latest"]).dropna()
    rel = (both["latest"] / both["first"] - 1).abs()
    return {
        "snapshots": len(snaps),
        "dates_only_in_one": int(len(a.index.symmetric_difference(b.index))),
        "changed_closes": int((rel > 1e-9).sum()),
        "max_abs_rel_change": float(rel.max()),
    }


def weekly_summary(w: pd.DataFrame) -> dict:
    return {
        "weeks": len(w),
        "first": str(w.index[0].date()),
        "last": str(w.index[-1].date()),
        "weeks_with_fewer_than_3_days": int((w["days"] < 3).sum()),
    }


def report() -> dict:
    d = data.daily()
    return {
        "snapshot": d.attrs["snapshot"],
        "rows": len(d),
        "first": str(d.index[0].date()),
        "last": str(d.index[-1].date()),
        "duplicated_dates": int(d.index.duplicated().sum()),
        "non_positive_or_missing_closes": int((~(d["close"] > 0)).sum()),
        "gaps_over_5_days": gaps(d),
        "stale_runs_of_3": stale(d),
        "abs_daily_log_moves_over_10pct": extreme_moves(d),
        "ohlc": ohlc_coverage(d),
        "reference_closes_rel_error": reference_check(d),
        "fred": fred_check(d),
        "revisions": revisions(),
        "weekly_to_freeze": weekly_summary(data.weekly()),
    }


if __name__ == "__main__":
    import json

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    print(json.dumps(report(), indent=2))
