# market-cycle-pattern-research

Do historical S&P 500 analogues carry information about what comes next?

A weekly chart of 1997-2002, moved forward 1,384 weeks and dropped onto 2024-2026 on a logarithmic
scale, with nothing stretched in time or price, tracks the recent market closely: a 19 % fall in
1998 and in 2025, a 57-60 % rally from each closing low, and a peak in March 2000 that lands within
a week of October 2026's. This project asks three separate questions about that resemblance:

1. **Is it unusual?** Is the present closer to some past window than a search through a century of
   history would produce by chance?
2. **Do analogues predict anything?** Across every week since 1960, do the closest past windows
   forecast the next year's drawdown better than simple baselines?
3. **Does this analogue hold?** A forward test of the 1997-2002 path, with invalidation rules fixed
   before the data arrives.

**Status (10 November 2026):** questions 1 and 2 are answered, and the answer is no
([RESULTS.md](docs/RESULTS.md)). The present's closest twin is 2011-2014, not 1997-2000, and having
a twin that close is ordinary. Across 3,437 weekly origins since 1960, forecasts from the closest
past windows lose to an expanding mean and to a regression on volatility and the preceding move.
The salient feature, a ~20 % correction followed by a ~50 % rally near its high, has occurred five
times before with an outcome; one came before a bear market, and next-year drawdowns after it were
milder than average. Question 3 runs forward: the analogue is not invalidated so far.

**Added on 23 December 2026:** trailing volatility and the market phase were considered as conditions
that could turn the scenario frequencies into probabilities. Neither test was run, because the checks
showed that they would detect the planted effects only 9 % and 14 % of the time. The scenarios
therefore carry no conditional probabilities.

There is **no forecast and no recommendation** here. An analogue path is a scenario. A negative
result is a result, and will be documented as such.

![The overlay, reconstructed](docs/figures/overlay_reconstruction.png)

## Documents

- [docs/PROTOCOL.md](docs/PROTOCOL.md): research protocol
- [docs/HYPOTHESES.md](docs/HYPOTHESES.md): pre-registered hypotheses
- [docs/DATA.md](docs/DATA.md): sources, weekly bars, quality and limitations
- [docs/RESULTS.md](docs/RESULTS.md): the outcome of each pre-registered test
- [docs/SCENARIOS.md](docs/SCENARIOS.md): what followed in the past over 13, 52 and 104 weeks, and the
  levels that rule each scenario out (descriptive, not a forecast)
- [docs/PROPOSALS.md](docs/PROPOSALS.md): further tests considered, and what was decided on each

## Getting the data

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run python -m src.data download
uv run python -m src.quality
uv run python -m src.analog reconstruct
```

## Reproducing the tests

Every run is appended to `research/trials.jsonl`. Validations run first.

```bash
uv run python -m src.similarity validate     # H1b.b on synthetic cases
uv run python -m src.similarity H1           # H1a, H1b.b and the table of analogues
uv run python -m src.forecast validate       # the H2 pipeline on histories without predictability
uv run python -m src.forecast H2             # the four H2 tests and the descriptives
uv run python -m src.conditional validate H6 # H6 checks and power gate (H7 likewise); both failed it
uv run python -m src.analog status           # H3: the forward check, after a new download
uv run python -m src.scenarios               # descriptive scenarios with data to the freeze
```

## Weekly forward check

`src.weekly` is safe to run every hour: it does nothing until a Friday close has passed without a
report, then takes a snapshot, checks the data, evaluates H3, measures how
closely each H5 analogue has tracked the present (descriptive, not an interim result), logs both and
writes `reports/<week>.md` with its figure. A missed week is caught up on the next run.

```cron
17 * * * * cd /path/to/market-cycle-pattern-research && /usr/bin/flock -n data/weekly.lock uv run --quiet python -m src.weekly >> data/logs/weekly.log 2>&1
```

## License

MIT
