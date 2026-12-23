"""Weekly check of the forward tests (H3, H5), safe to run every hour: it does nothing until a new
week has closed.

Once the Friday close of a week has passed (16:00 New York) and no report exists for it, it takes a
new snapshot, checks the data, evaluates H3 against the frozen rules, measures how closely each H5
analogue has tracked the present (descriptive: H5 is read once, after its primary window), logs
both, and writes a dated report with its figure under reports/. A missed run is caught up by the
next one.

    uv run python -m src.weekly
"""

import json
import logging
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from src import analog, data, quality, registry

log = logging.getLogger(__name__)

REPORTS = Path("reports")
RETRY = pd.Timedelta(hours=6)  # Yahoo can publish a Friday late; ask again after this long

# H5, frozen at pre-registration (HYPOTHESES.md §H5); never refit.
# Window start and end, lag in weeks to the freeze, offset in log units
H5_ANALOGUES = {
    "A1": ("2011-10-28", "2014-06-13", 647, 1.411178),
    "A2": ("2015-09-04", "2018-04-20", 446, 1.019348),
    "A3": ("1997-09-12", "2000-04-28", analog.LAG, analog.OFFSET),
}
H5_LAST_SEEN = pd.Timestamp("2026-12-11")  # weeks up to here are outside the primary measure
H5_END = pd.Timestamp("2027-12-10")


def expected_week(now: pd.Timestamp) -> pd.Timestamp:
    """The last Friday whose 16:00 New York close has passed, as a naive date."""
    ny = now.tz_convert(data.NY)
    friday = ny.normalize() - pd.Timedelta(days=(ny.weekday() - 4) % 7)
    if ny < friday + pd.Timedelta(hours=16):
        friday -= pd.Timedelta(weeks=1)
    return friday.tz_localize(None)


def needs_download(week: pd.Timestamp, now: pd.Timestamp, taken: pd.Timestamp | None) -> bool:
    """Whether a new snapshot could contain `week`: none yet, the latest predates its close, or
    the latest came after the close without it and is older than RETRY."""
    if taken is None:
        return True
    if taken < (week + pd.Timedelta(hours=16)).tz_localize(data.NY):
        return True
    return now - taken > RETRY


def _last_taken() -> pd.Timestamp | None:
    snaps = data.snapshots()
    if not snaps:
        return None
    meta = json.loads(snaps[-1].with_suffix(".json").read_text())
    return pd.Timestamp(meta["downloaded_at_utc"]).tz_convert(data.NY)


def _pct(x: float) -> str:
    return f"{x * 100:+.1f} %"


def h5_deviations(w: pd.DataFrame) -> pd.DataFrame:
    """Log deviation of each forward weekly close from the path of each H5 analogue: its weekly log
    closes moved forward by the frozen lag, plus the frozen offset."""
    lc = pd.Series(data.log_close(w), index=w.index)
    fwd = lc.loc[data.FREEZE + pd.Timedelta(days=1) :]
    dev = {}
    for name, (_, _, lag, offset) in H5_ANALOGUES.items():
        path = lc.reindex(fwd.index - pd.Timedelta(weeks=lag)).to_numpy() + offset
        if np.isnan(path).any():
            raise ValueError(f"{name} has no weekly close for some forward week")
        dev[name] = fwd - path
    return pd.DataFrame(dev, index=fwd.index)


def h5_status(w: pd.DataFrame) -> dict:
    """Descriptive H5 tracking so far. It states no ranking and no outcome, on purpose."""
    dev = h5_deviations(w)
    primary = dev.loc[H5_LAST_SEEN + pd.Timedelta(days=1) : H5_END]

    def rmse(e: pd.DataFrame) -> dict:
        return {k: float(np.sqrt((e[k] ** 2).mean())) if len(e) else None for k in e}

    return {
        "descriptive": True,
        "last_week": str(w.index[-1].date()),
        "primary_weeks": len(primary),
        "forward_weeks": len(dev),
        "deviation_latest": {k: float(dev[k].iloc[-1]) if len(dev) else None for k in dev},
        "tracking_error_primary": rmse(primary),
        "tracking_error_from_freeze": rmse(dev),
    }


def h5_section(h5: dict) -> list[str]:
    def num(x: float | None, spec: str) -> str:
        return "n/a" if x is None else format(x, spec)

    if pd.Timestamp(h5["last_week"]) < H5_END:
        reading = f"The outcome is read once, after the week ending {H5_END.date()}."
    else:
        reading = "The primary window is complete: the outcome is read once, outside this report."
    return [
        "## H5: how closely each analogue tracks the present (descriptive)",
        "",
        f"**Not a result.** {reading} These figures do not say whether H5 holds.",
        "",
        "| Analogue | Deviation this week | "
        f"Tracking error, primary window ({h5['primary_weeks']} of 52 weeks) | "
        f"Tracking error since the freeze ({h5['forward_weeks']} weeks) |",
        "|---|---|---|---|",
        *[
            f"| {name} ({start} → {end}) | {num(h5['deviation_latest'][name], '+.4f')} | "
            f"{num(h5['tracking_error_primary'][name], '.4f')} | "
            f"{num(h5['tracking_error_from_freeze'][name], '.4f')} |"
            for name, (start, end, _, _) in H5_ANALOGUES.items()
        ],
        "",
        "Log units: the present's weekly close minus the analogue's path, with the lag and offset "
        "fixed at the freeze; the tracking error is the RMSE over the weeks counted. The primary "
        f"window starts after the week ending {H5_LAST_SEEN.date()}.",
        "",
    ]


def report(w: pd.DataFrame, res: dict, h5: dict, checks: dict, figure: Path) -> str:
    c = w["close"]
    week = c.index[-1]
    path = analog.analogue_path(w, analog.LAG, analog.OFFSET)
    peak = c.loc[analog.PEAK_WEEK :].max()
    drawdown = c.iloc[-1] / peak - 1
    weeks_left = max(0, (analog.I2_DEADLINE - week).days // 7)
    ahead = analog.mapped_pivots(w, analog.LAG, analog.OFFSET)
    ahead = ahead[pd.to_datetime(ahead["maps_to_week"]) > week].head(3)
    lines = [
        f"# Weekly check: week ending {week.date()}",
        "",
        "## H3: does the 1997-2002 analogue hold? (forward test)",
        "",
        f"**Outcome: {res['outcome']}.** Forward weeks since the freeze: {res['forward_weeks']}.",
        "",
        "| | |",
        "|---|---|",
        f"| Weekly close | {c.iloc[-1]:,.2f} ({_pct(c.iloc[-1] / c.iloc[-2] - 1)} on the week) |",
        f"| Analogue path this week | {path.get(week, np.nan):,.2f} "
        f"(close {_pct(np.expm1(res['deviation_latest']))} from it) |",
        f"| I1: weekly close above {analog.I1_LEVEL:,.2f} invalidates | "
        f"{_pct(analog.I1_LEVEL / c.iloc[-1] - 1)} away |",
        f"| I2: a close 15 % below the running peak ({peak:,.2f}) by {analog.I2_DEADLINE.date()} | "
        f"now {_pct(drawdown)}; met: {'yes' if res['I2_met'] else 'no'}; {weeks_left} weeks left |",
        f"| Distance of the latest 138 weeks to the reference | "
        f"{res['distance_latest_window']:.4f} (0.0455 at the freeze) |",
        "",
        "Next turning points of the reference on today's calendar (a scenario, not a forecast):",
        "",
        "| Reference | Week | Level on today's scale |",
        "|---|---|---|",
        *[
            f"| {name} ({r.week}) | {r.maps_to_week} | {r.mapped_level:,.0f} |"
            for name, r in ahead.iterrows()
        ],
        "",
        f"![H3 status]({figure.name})",
        "",
        *h5_section(h5),
        "## Data checks",
        "",
        f"- Snapshot: {checks['snapshot']}",
        f"- Closes up to the freeze changed since the first snapshot: {checks['revisions']}",
        f"- FRED agreement: {checks['fred']}",
        f"- Weeks after the freeze with fewer than 3 trading days: {checks['short_weeks']}",
        "",
    ]
    return "\n".join(lines)


def notify(title: str, body: str, urgent: bool) -> None:
    if shutil.which("notify-send"):
        urgency = "critical" if urgent else "normal"
        subprocess.run(["notify-send", "-u", urgency, title, body], check=False)


def run(now: pd.Timestamp | None = None) -> Path | None:
    now = now or pd.Timestamp.now(tz=data.NY)
    week = expected_week(now)
    out = REPORTS / f"{week.date()}.md"
    if out.exists():
        return None
    if needs_download(week, now, _last_taken()):
        data.download_yahoo("^GSPC")
        data.download_fred()
    w = data.weekly(forward=True)
    if w.index[-1] < week:
        log.info("week ending %s not in the data yet", week.date())
        return None
    w = w.loc[:week]

    res = analog.status(w)
    h5 = h5_status(w)
    d = data.daily()
    revisions = quality.revisions()
    fred = quality.fred_check(d)
    fwd = w.loc[data.FREEZE + pd.Timedelta(days=1) :]
    checks = {
        "snapshot": d.attrs["snapshot"],
        "revisions": f"{revisions.get('changed_closes', 0)} "
        f"(largest {revisions.get('max_abs_rel_change', 0):.2e})",
        "fred": f"max relative difference {fred.get('max_abs_rel_diff', float('nan')):.2e} "
        f"over {fred.get('common_days', 0)} days",
        "short_weeks": int((fwd["days"] < 3).sum()),
    }
    config = {"snapshot": d.attrs["snapshot"], "week": str(week.date())}
    registry.log("forward", "H3", config, res)
    registry.log("forward", "H5", config, h5)
    figure = REPORTS / f"{week.date()}.png"
    analog.plot_status(w, res, figure)
    out.write_text(report(w, res, h5, checks, figure))
    log.info("wrote %s: %s", out, res["outcome"])
    notify(
        "S&P 500 analogue (H3)",
        f"Week ending {week.date()}: {res['outcome']}. Close {w['close'].iloc[-1]:,.0f}.",
        urgent=res["outcome"].startswith("invalidated"),
    )
    return out


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run()
