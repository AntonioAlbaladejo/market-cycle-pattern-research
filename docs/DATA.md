# Data

Measured on the snapshot of 10 November 2026 (`uv run python -m src.quality`).

## 1. Sources

| Series | Source | Coverage | Use |
|---|---|---|---|
| S&P 500 price index, daily | Yahoo Finance `^GSPC`, through the unofficial `yfinance` API (1.8.0) | 1927-12-30 → today | **The only research series** |
| S&P 500, daily close | FRED `SP500` | last ten years (2016-11-11 →) | Cross-check only |

Every download is stored as a dated, never-overwritten Parquet snapshot under `data/raw/<series>/`,
with a JSON file holding the source, library version, download time, row count and SHA-256. Yahoo
can revise history silently; `src.quality` compares the first and the latest snapshot up to the
freeze and reports any change.

### Considered and rejected

- **E-mini futures (ES).** Yahoo's continuous `ES=F` starts on 2000-09-18, after the start of the
  1997-2002 reference, has undocumented rolls, and on 2026-11-06 and 2026-11-09 reported the same
  daily volume to the unit. Futures differ from the index by the cost of carry: ES/SPX was +0.27 %
  on 2026-11-10, well under one weekly standard deviation. They add roll adjustments without adding
  information about the shape of the path, so the index is used throughout. The visual overlay that
  started the project was drawn on TradingView's ES1!; the difference does not change its shape.
- **Stooq.** Its CSV endpoint now answers with a JavaScript challenge.
- **QuantConnect or paid futures data.** Unnecessary once futures are out.
- **Total return (`^SP500TR`).** Starts in 1988-01-04, too short for a century-long search. The
  research series is the price index; dividends are a documented limitation (§4).

## 2. Weekly bars

- Built from daily closes, indexed by the **Friday** that ends each week (`W-FRI`), with the last
  daily close of the week, even when Friday is a holiday.
- A week is kept only if the snapshot was taken after that Friday's 16:00 New York close. Yahoo
  serves the current day as a partial intraday bar, so a week in progress is never a bar.
- Research tests use log closes. Highs and lows are kept for display only (§3).
- **Freeze:** week ending 2026-11-06, the last complete week before pre-registration. 5,158 weekly
  bars, 1927-12-30 → 2026-11-06. Historical tests read the snapshot taken at the freeze
  (2026-11-10). Since December 2026 the provider trims the start of the series: the snapshots of
  2026-12-11 and 2026-12-19 lack its first one and two weeks. Their remaining closes up to the
  freeze are identical.

## 3. Quality

| Check | Result |
|---|---|
| Duplicated dates, non-positive or missing closes | none |
| Calendar gaps over 5 days | 1933-03-15 (12 days, bank holiday), 2001-09-17 (7 days, 11 September) |
| Weeks with fewer than 3 trading days | 1927-12-30 (first day of the series), 2001-09-14 |
| Runs of 3+ identical closes | 9 short runs, 1940-1979; immaterial at weekly frequency |
| Daily log moves beyond ±10 % | 14, all known events (1929-1946, 1987, 2008, 2020) |
| Reference closes (1987-10-19, 2000-03-24, 2002-10-09, 2007-10-09, 2009-03-09, 2020-02-19, 2020-03-23) | exact |
| FRED agreement, 2,511 common days | identical except 2019-08-12 (0.04 %) and 2021-08-11 (0.12 %), neither a week's last day |

**OHLC coverage.** Before 1962-01-02, open, high and low equal the close: only closes exist. Even
after, the open equals the previous close on 78 % of days in the 1960s, 92 % in the 1970s and 64-77 %
from the 1980s to the 2000s: index opens were computed before most stocks had traded. Weekly opens
are therefore not informative before the 2010s, and the research uses closes only.

## 4. Known limitations

- **Before March 1957 the series is the S&P 90,** the index's predecessor, not the S&P 500.
- **Price index without dividends.** Dividend yields were 3-6 % for much of the century and about
  1.2 % now, so price-only drift differs across eras. The shift-only distance ignores the level of a
  window but not its slope, so analogues from high-yield eras are slightly disadvantaged.
- **Nominal prices.** Inflation (1940s, 1970s) is not removed.
- **Unofficial API.** `yfinance` scrapes Yahoo and can break or change; snapshots make each run
  reproducible from the data it used.
