# Proposed tests

**Date:** 23 December 2026. The drafts kept here, H8 and H9, are neither registered nor run. An
approved draft moves to [HYPOTHESES.md](HYPOTHESES.md) in a commit of its own before any test runs.

| Draft | Condition | Decision |
|---|---|---|
| H6 | trailing volatility | pre-registered; not run, failed the power gate ([RESULTS.md](RESULTS.md)) |
| H7 | market phase | pre-registered; not run, failed the power gate ([RESULTS.md](RESULTS.md)) |
| H8 | valuation (CAPE) | discarded without being run |
| H9 | similarity across time scales | discarded without being run |

The drafts below use the common design registered with H6 and H7, except where they say otherwise.

## H8: valuation (CAPE) improves the scenario frequencies

**Status:** discarded on 23 December 2026 without being run. It was waiting for H6 and H7, which failed
the power gate with 9 % and 14 %. H8 needs new data and has the least independent evidence of the three,
so the same gate would probably stop it too. This says nothing about whether valuation matters.

- **Condition:** as in H6, with the cyclically adjusted price-earnings ratio in place of volatility.
- **Tests:** h = 52 and 104, a family of their own.
- **Extra requirements:** a new monthly source with its own quality checks. Earnings must be lagged by
  at least six months, because they were not known at the time, and later revisions cannot be undone.
- **Weakness:** valuation moves over decades. Since 1960 there are only a few separate high and low
  spells, so very little independent evidence.

## H9: similarity across time scales

**Status:** discarded on 23 December 2026 without being run: the evidence in hand is against it.

- **Condition:** the five closest non-overlapping past windows of 69 and 276 weeks, resampled to 138
  points, with amplitude scaled by the square root of the ratio of durations.
- **Tests:** h = 52, on its own.
- **Weakness:** it is H2 with a larger search. All four H2 tests and all six variants had negative
  skill, including windows of 52 to 208 weeks. A larger search finds closer shapes by chance, and it
  would look like a rescue of a rejected hypothesis.
