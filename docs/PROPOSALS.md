# Proposed tests

**Date:** 23 December 2026. **Status: drafts awaiting review.** Nothing here is registered, and
nothing here has been run. An approved draft moves to [HYPOTHESES.md](HYPOTHESES.md) in a commit of
its own before any test runs; the identifiers are provisional.

## Why they are needed

[SCENARIOS.md](SCENARIOS.md) counts how often each scenario occurred. To call a frequency
conditioned on the present state a *probability*, the condition must first be shown to improve
forecasts made at the time. Until then only the frequencies of the whole history can serve as a
reference, and the conditioned ones are a description.

## Common design

- **Outcome:** the scenario at horizon h, one of three ordered classes by DD_h in simple terms:
  shallow (above −10 %), correction (−10 % to above −20 %), deep (−20 % or lower).
- **Origins:** every week from 1960-01-01 to the last one whose outcome is known at the freeze.
- **Forecast at week t:** the share of each class among the eligible weeks e (e + h ≤ t) that meet
  the condition. **Baseline F0:** the same over every eligible week.
- **Score:** the ranked probability score (RPS), the sum of the squared errors of the two cumulative
  probabilities. **Statistic:** skill = 1 − mean RPS of the forecast / mean RPS of F0.
- **Inference:** circular block bootstrap of the per-origin differences, blocks of 2h weeks, 10,000
  resamples, one-sided centred p-value; 95 % interval for the skill.
- **Criterion:** confirmed if it survives Benjamini-Hochberg at q = 0.05 within its family and its
  skill is positive in at least 5 of the 7 decades. Otherwise, rejected.
- **Consequence:** a confirmed condition may give probabilities in SCENARIOS.md, at that horizon only,
  always next to F0. A rejected one is shown as rejected.
- **Checks before the run:** a future-invariance test; at most 10 % rejections in 100 histories drawn
  independently from the real weekly returns; and the power gate below.
- **Power gate:** on 100 synthetic histories with the planted effect stated in each entry, the
  52-week test must reject in at least 80 %. If it does not, the test cannot answer the question and
  is not run. H2 could detect only an R² of about 0.13 (13 weeks) to 0.30 (104 weeks), so this gate
  may well fail at the longer horizons.

## H6: trailing volatility improves the scenario frequencies

- **Condition:** the trailing 52-week volatility of weekly log returns at e ranks within the 20 % of
  eligible weeks closest in rank to that of week t, ranks computed only on weeks up to t.
- **Tests:** h = 13, 52 and 104.
- **Planted effect:** weekly volatility switches between 1.2 % and 3.5 %, with a mean stay of 104
  weeks in each state and the same mean return.
- **Already seen:** in the whole history, weeks with a volatility like the present's were followed by
  fewer deep declines (SCENARIOS.md), an in-sample look at one volatility level. H2's regression, which
  includes this volatility, had almost the same 52-week drawdown error as the mean (RMSE 0.122 against
  0.123).

## H7: the market phase improves the scenario frequencies

- **Condition:** same phase as week t. The phase is *up* if the weekly close is above the mean of
  the last 40 weekly closes, *down* otherwise. One definition, with no variants.
- **Tests:** h = 13, 52 and 104.
- **Planted effect:** the mean weekly return is +0.3 % in the up phase and −0.1 % in the down phase.
- **Already seen:** no table by phase has been computed here, but trend rules of this kind are widely
  published on this same series, so a positive result would not be independent evidence.

**Family:** the six tests of H6 and H7 together.

## H8: valuation (CAPE) improves the scenario frequencies

- **Condition:** as in H6, with the cyclically adjusted price-earnings ratio in place of volatility.
- **Tests:** h = 52 and 104, a family of their own.
- **Extra requirements:** a new monthly source with its own quality checks. Earnings must be lagged by
  at least six months, because they were not known at the time, and later revisions cannot be undone.
- **Weakness:** valuation moves over decades. Since 1960 there are only a few separate high and low
  spells, so very little independent evidence.

## H9: similarity across time scales

- **Condition:** the five closest non-overlapping past windows of 69 and 276 weeks, resampled to 138
  points, with amplitude scaled by the square root of the ratio of durations.
- **Tests:** h = 52, on its own.
- **Weakness:** it is H2 with a larger search. All four H2 tests and all six variants had negative
  skill, including windows of 52 to 208 weeks. A larger search finds closer shapes by chance, and it
  would look like a rescue of a rejected hypothesis.

## Recommendation

1. **Approve H6 and H7 together:** no new data, no fitted parameters, and they answer directly
   whether the scenarios may be conditioned.
2. **Defer H8** until H6 and H7 are read: it needs new data and has the least independent evidence.
3. **Do not run H9:** the evidence in hand is against it.
