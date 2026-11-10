"""Weekly H3 check, safe to run every hour from cron: it does nothing until a new week has closed.

Once the Friday close of a week has passed (16:00 New York) and no report exists for it, it takes a
new snapshot, checks the data, evaluates H3 against the frozen rules, logs the check, and writes a
dated report with its figure under reports/. A missed run is caught up by the next one.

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


def report(w: pd.DataFrame, res: dict, checks: dict, figure: Path) -> str:
    c = w["close"]
    week = c.index[-1]
    path = analog.analogue_path(w, analog.LAG, analog.OFFSET)
    peak = c.loc[analog.PEAK_WEEK :].max()
    drawdown = c.iloc[-1] / peak - 1
    weeks_left = max(0, (analog.I2_DEADLINE - week).days // 7)
    ahead = analog.mapped_pivots(w, analog.LAG, analog.OFFSET)
    ahead = ahead[pd.to_datetime(ahead["maps_to_week"]) > week].head(3)
    lines = [
        f"# H3 weekly check: week ending {week.date()}",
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
        "## Data checks",
        "",
        f"- Snapshot: {checks['snapshot']}",
        f"- Closes up to the freeze changed since the first snapshot: {checks['revisions']}",
        f"- FRED agreement: {checks['fred']}",
        f"- Weeks after the freeze with fewer than 3 trading days: {checks['short_weeks']}",
        "",
        f"![H3 status]({figure.name})",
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
    registry.log("forward", "H3", {"snapshot": d.attrs["snapshot"], "week": str(week.date())}, res)
    figure = REPORTS / f"{week.date()}.png"
    analog.plot_status(w, res, figure)
    out.write_text(report(w, res, checks, figure))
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
