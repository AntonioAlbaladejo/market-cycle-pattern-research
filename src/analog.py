"""The 1997-2002 analogue: reconstruction of the visual overlay and its forward test (H3).

The overlay that started the project copied weekly E-mini bars from their first week (September
1997) to the 2002 lows onto the current chart, in log scale, stretched neither in time nor in
price. Its only free parameters were where it was dropped: a lag in weeks and a vertical offset in
log units. `reconstruct` recovers both from the data, searching lags around the visual placement.

    uv run python -m src.analog reconstruct
"""

import logging
import sys

import numpy as np
import pandas as pd

from src import data
from src import distance as ds

log = logging.getLogger(__name__)

REF_START = pd.Timestamp("1997-09-12")  # first full week of E-mini trading (launched 9 Sep 1997)
VISUAL_START = pd.Timestamp("2024-03-15")  # where the overlay's first bar sits, read off the chart
SEARCH = 26  # weeks either side of the visual lag

# Turning points of the reference: the extreme weekly close inside each range
PIVOTS = {
    "1997 Asian-crisis low": ("min", "1997-10-01", "1997-12-31"),
    "1998 July high": ("max", "1998-06-01", "1998-08-15"),
    "1998 LTCM low": ("min", "1998-08-15", "1998-10-31"),
    "2000 March peak": ("max", "2000-01-01", "2000-06-30"),
    "2000 September retest": ("max", "2000-07-01", "2000-12-31"),
    "2001 April low": ("min", "2001-01-01", "2001-05-15"),
    "2001 September low": ("min", "2001-08-01", "2001-12-31"),
    "2002 January rebound": ("max", "2001-12-01", "2002-03-31"),
    "2002 July low": ("min", "2002-06-01", "2002-08-31"),
    "2002 October low": ("min", "2002-09-01", "2002-12-31"),
}


def weeks_between(a: pd.Timestamp, b: pd.Timestamp) -> int:
    return int((b - a).days // 7)


def fit(w: pd.DataFrame, lag: int, end: pd.Timestamp) -> dict:
    """Shift-only fit of the reference, started at REF_START and moved `lag` weeks forward, to the
    weekly log closes up to `end`."""
    lc = pd.Series(data.log_close(w), index=w.index)
    hist = lc.loc[REF_START : end - pd.Timedelta(weeks=lag)]
    cur = lc.loc[REF_START + pd.Timedelta(weeks=lag) : end]
    if len(hist) != len(cur):
        raise ValueError(f"segments differ in length for lag {lag}: {len(hist)} vs {len(cur)}")
    x, y = cur.to_numpy(), hist.to_numpy()
    return {
        "lag": lag,
        "bars": len(x),
        "hist_from": hist.index[0].date(),
        "hist_to": hist.index[-1].date(),
        "cur_from": cur.index[0].date(),
        "cur_to": cur.index[-1].date(),
        "distance": ds.distance(x, y),
        "offset": float(np.mean(x - y)),
        "pearson_levels": ds.pearson_levels(x, y),
        "pearson_returns": ds.pearson_returns(x, y),
    }


def reconstruct(w: pd.DataFrame, end: pd.Timestamp = data.FREEZE) -> pd.DataFrame:
    centre = weeks_between(REF_START, VISUAL_START)
    rows = [fit(w, lag, end) for lag in range(centre - SEARCH, centre + SEARCH + 1)]
    return pd.DataFrame(rows).set_index("lag")


def mapped_pivots(w: pd.DataFrame, lag: int, offset: float) -> pd.DataFrame:
    """Turning points of the reference, moved onto today's calendar and price scale."""
    rows = []
    for name, (kind, a, b) in PIVOTS.items():
        s = w["close"].loc[a:b]
        t = s.idxmax() if kind == "max" else s.idxmin()
        c = float(s.loc[t])
        rows.append(
            {
                "pivot": name,
                "week": t.date(),
                "close": c,
                "maps_to_week": (t + pd.Timedelta(weeks=lag)).date(),
                "mapped_level": c * np.exp(offset),
            }
        )
    return pd.DataFrame(rows).set_index("pivot")


def analogue_path(w: pd.DataFrame, lag: int, offset: float, until: str = "2002-12-31") -> pd.Series:
    """The reference closes from REF_START, moved onto today's calendar and price scale."""
    ref = w["close"].loc[REF_START:until]
    return pd.Series(
        ref.to_numpy() * np.exp(offset), index=ref.index + pd.Timedelta(weeks=lag), name="analogue"
    )


def plot_overlay(w: pd.DataFrame, lag: int, offset: float, name: str, end: pd.Timestamp) -> None:
    from src import plots

    path = analogue_path(w, lag, offset)
    actual = w["close"].loc["2023-01-01":end]
    fig, ax = plots.figure()
    ax.plot(path.index, path, color=plots.ORANGE, linewidth=1.6, label="S&P 500, 1997-2002, moved")
    ax.plot(actual.index, actual, color=plots.BLUE, linewidth=2.0, label="S&P 500, 2023-")
    ax.axvline(end, color=plots.INK_2, linewidth=0.8, linestyle=(0, (3, 3)))
    top = ax.get_ylim()[1]
    ax.text(end, top, f" data to {end.date()}", color=plots.INK_2, fontsize=8, va="top")
    for label, series in (("1997-2002", path), ("2023-", actual)):
        c = plots.ORANGE if series is path else plots.BLUE
        ax.annotate(
            label,
            (series.index[-1], series.iloc[-1]),
            xytext=(4, 0),
            textcoords="offset points",
            color=plots.INK_2,
            fontsize=8,
            va="center",
        )
        ax.plot(series.index[-1], series.iloc[-1], "o", color=c, markersize=4)
    plots.log_price_axis(ax)
    plots.title(
        ax,
        "The overlay, reconstructed",
        f"Weekly closes, log scale. Reference moved {lag} weeks forward and multiplied by "
        f"{np.exp(offset):.2f}; nothing stretched.",
    )
    ax.legend(frameon=False, fontsize=9, labelcolor=plots.INK_2, loc="lower right")
    plots.save(fig, name)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    pd.set_option("display.width", 200)
    if sys.argv[1:] == ["reconstruct"]:
        w = data.weekly()
        table = reconstruct(w)
        print(table.sort_values("distance").head(10).round(4).to_string())
        best = table["distance"].idxmin()
        print(f"\nbest lag {best}, visual lag {weeks_between(REF_START, VISUAL_START)}")
        print(table.loc[best].to_string())
        print(mapped_pivots(w, best, table.loc[best, "offset"]).round(2).to_string())
        peak = w["close"].loc["2025-04-11":]
        print(f"\nhighest weekly close to the freeze: {peak.max():.2f} on {peak.idxmax().date()}")
        plot_overlay(w, best, table.loc[best, "offset"], "overlay_reconstruction.png", data.FREEZE)
    else:
        sys.exit("usage: python -m src.analog reconstruct")
