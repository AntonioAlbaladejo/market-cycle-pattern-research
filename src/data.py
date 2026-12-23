"""Daily S&P 500 closes to dated raw snapshots, and the weekly series every test must load.

Raw snapshots are never overwritten: each download is stored under its download date, with a
metadata file, so that revisions by the provider can be detected (src.quality). Research code
reads weekly closes through `weekly()`, which refuses dates after `FREEZE` unless the caller is a
forward test (PROTOCOL §3).

    uv run python -m src.data download     # ^GSPC from Yahoo, and FRED's SP500 for cross-checks
"""

import hashlib
import json
import logging
import sys
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

log = logging.getLogger(__name__)

DATA = Path("data")
RAW = DATA / "raw"
FREEZE = pd.Timestamp("2026-11-06")  # last complete week before pre-registration (PROTOCOL §3)
NY = ZoneInfo("America/New_York")
FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=SP500"


def _store(df: pd.DataFrame, name: str, meta: dict) -> Path:
    """Write one dated raw snapshot and its metadata; never overwrite an existing snapshot."""
    now = datetime.now(UTC)
    folder = RAW / name
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{now.astimezone(NY):%Y-%m-%dT%H%M}.parquet"
    if path.exists():
        raise FileExistsError(path)
    df.to_parquet(path)
    meta = meta | {
        "downloaded_at_utc": now.isoformat(timespec="seconds"),
        "rows": len(df),
        "first": str(df.index.min().date()),
        "last": str(df.index.max().date()),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }
    path.with_suffix(".json").write_text(json.dumps(meta, indent=2) + "\n")
    log.info("%s: %d rows, %s -> %s, saved to %s", name, len(df), meta["first"], meta["last"], path)
    return path


def download_yahoo(ticker: str = "^GSPC") -> Path:
    """Full daily history from Yahoo Finance (unofficial API), index naive New York dates."""
    import yfinance as yf

    df = yf.Ticker(ticker).history(period="max", interval="1d", auto_adjust=False, actions=False)
    if df.empty:
        raise RuntimeError(f"Yahoo returned no data for {ticker}")
    df.index = df.index.tz_convert(NY).tz_localize(None).normalize()
    df.index.name = "date"
    df.columns = [c.lower().replace(" ", "_") for c in df.columns]
    meta = {"source": "Yahoo Finance via yfinance", "ticker": ticker, "yfinance": yf.__version__}
    return _store(df, ticker.strip("^").replace("=", "_").lower(), meta)


def download_fred() -> Path:
    """FRED's SP500 series: the last ten years of official closes, used only for cross-checks."""
    df = pd.read_csv(FRED_URL, parse_dates=["observation_date"], na_values=".")
    df = df.rename(columns={"observation_date": "date", "SP500": "close"}).set_index("date")
    return _store(df.dropna(), "fred_sp500", {"source": "FRED", "url": FRED_URL})


def snapshots(name: str = "gspc") -> list[Path]:
    return sorted((RAW / name).glob("*.parquet"))


def daily(name: str = "gspc", snapshot: Path | None = None) -> pd.DataFrame:
    """One raw snapshot (the latest by default), with its download time in `attrs`."""
    path = snapshot or snapshots(name)[-1]
    df = pd.read_parquet(path)
    df.attrs["downloaded_at"] = pd.Timestamp(
        json.loads(path.with_suffix(".json").read_text())["downloaded_at_utc"]
    ).tz_convert(NY)
    df.attrs["snapshot"] = path.name
    return df


def to_weekly(d: pd.DataFrame) -> pd.DataFrame:
    """Weekly bars indexed by the Friday ending each week, from daily closes.

    `close` is the last daily close of the week; `days` counts its trading days. The last week is
    kept only if the snapshot was taken after that Friday's session ended (16:00 New York), since a
    week still in progress, or a snapshot that includes a partial intraday bar, is not a bar.
    """
    c = d["close"]
    w = pd.DataFrame(
        {
            "close": c.resample("W-FRI").last(),
            "high": d["high"].resample("W-FRI").max(),
            "low": d["low"].resample("W-FRI").min(),
            "days": c.resample("W-FRI").count(),
        }
    )
    w = w[w["days"] > 0]
    taken = d.attrs.get("downloaded_at")
    if taken is not None and taken < (w.index[-1] + pd.Timedelta(hours=16)).tz_localize(NY):
        w = w.iloc[:-1]
    w.index.name = "week"
    return w


def weekly(forward: bool = False, snapshot: Path | None = None) -> pd.DataFrame:
    """Weekly closes up to FREEZE. Only pre-registered forward tests may pass forward=True.

    Historical tests read the first snapshot, the one taken at the freeze: later ones may lose
    weeks at the start, because the provider trims old history. Forward tests read the latest."""
    if not forward and snapshot is None and snapshots():
        snapshot = snapshots()[0]
    w = to_weekly(daily(snapshot=snapshot))
    if not forward:
        if w.index[-1] < FREEZE:
            raise ValueError(f"snapshot ends at {w.index[-1].date()}, before the freeze {FREEZE}")
        w = w.loc[:FREEZE]
    return w


def log_close(w: pd.DataFrame) -> np.ndarray:
    return np.log(w["close"].to_numpy(dtype=float))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if sys.argv[1:] == ["download"]:
        download_yahoo("^GSPC")
        download_fred()
    else:
        sys.exit("usage: python -m src.data download")
