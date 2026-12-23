# Scenarios over 3, 12 and 24 months

**Date:** 23 December 2026. Weekly closes to the freeze, week ending 2026-11-06 (7,376.86).

These tables describe what followed in the past. **They are not forecasts, their frequencies are not
probabilities of what comes next, and nothing here is a recommendation to buy or sell.** An analogue
path is a scenario ([PROTOCOL.md](PROTOCOL.md) §7).

```bash
uv run python -m src.scenarios validate   # coverage of the intervals, logged
uv run python -m src.scenarios            # these tables and the figure, logged
```

![Scenarios](figures/scenarios.png)

Recomputed the same day from the snapshot taken at the freeze: the first version had read a later one
that lacks the first two weeks of the series. No figure changed beyond rounding.

## In short

- **Over 12 months,** the middle 80 % of past weeks ended between −16 % and +30 %, with a median of
  +10 %. The deepest weekly close stayed within 10 % of the start 66 % of the time and fell 20 % or
  more 16 % of the time.
- **Over 24 months,** a fall of 20 % or more followed 23 % of weeks, with an interval of 15-34 %: even
  this basic frequency is poorly known, because only about 49 separate two-year periods exist.
- **After weeks with a volatility like the present's,** deep falls were less frequent (9 % against 16 %
  over 12 months, 12 % against 23 % over 24), but the intervals overlap and the available history is too
  short to test the difference (last section). It must not be read as a lower risk today.
- **The closest past windows add nothing that has been shown to inform.** After 12
  months they range from −17 % to +48 %, wider than the middle 80 % of the whole history, and the tests
  that asked whether they predict were rejected.

## Definitions

- **Horizons:** 13, 52 and 104 weeks, for 3, 12 and 24 months.
- **Return:** the weekly close h weeks later against the starting close. **Drawdown:** the deepest
  weekly close below the *starting* close, not below a later peak (DD_h in
  [HYPOTHESES.md](HYPOTHESES.md)). Price index, no dividends, nominal.
- **Scenarios,** which cover every case and never overlap: **shallow**, no weekly close 10 % or more
  below the start; **correction**, the deepest between 10 % and 20 %; **deep**, 20 % or more. The
  thresholds are the conventional ones.
- **Similar volatility:** the fifth of all weeks whose trailing 52-week volatility ranks closest to
  the present's (12.1 % a year, percentile 36). It uses the whole history, so it is a description and
  not something known at each past date.
- **What had been seen:** the definitions were fixed before computing any table, but after six forward
  weeks had been seen in the H3 reports. No scenario uses data after the freeze.

## Layer 1: the history

Percentiles of the outcome, with a 95 % interval in brackets.

| Weeks | After | Outcome | P10 | P25 | P50 | P75 | P90 |
|---|---|---|---|---|---|---|---|
| 13 | every week | return | -8.2 % [-10, -7] | -2.6 % [-4, -2] | +2.6 % [+2, +3] | +7.1 % [+6, +8] | +11.2 % [+10, +12] |
| 13 | every week | drawdown | -11.8 % [-14, -10] | -6.1 % [-7, -5] | -2.6 % [-3, -2] | -0.2 % [+0, +0] | +0.0 % [+0, +0] |
| 13 | similar volatility | return | -6.5 % [-8, -5] | -2.9 % [-4, -1] | +2.0 % [+0, +4] | +6.6 % [+5, +8] | +9.8 % [+9, +11] |
| 13 | similar volatility | drawdown | -8.9 % [-11, -7] | -5.7 % [-7, -5] | -2.5 % [-3, -2] | -0.2 % [-1, +0] | +0.0 % [+0, +0] |
| 52 | every week | return | -16.1 % [-23, -11] | -3.5 % [-9, +1] | +9.6 % [+6, +12] | +20.1 % [+17, +23] | +30.5 % [+27, +35] |
| 52 | every week | drawdown | -24.5 % [-33, -20] | -13.8 % [-18, -11] | -5.3 % [-7, -4] | -1.2 % [-2, -1] | +0.0 % [+0, +0] |
| 52 | similar volatility | return | -12.4 % [-16, -3] | +0.0 % [-8, +5] | +9.4 % [+6, +13] | +18.0 % [+14, +24] | +26.9 % [+22, +32] |
| 52 | similar volatility | drawdown | -18.5 % [-23, -13] | -11.3 % [-16, -8] | -5.3 % [-8, -3] | -1.3 % [-3, +0] | +0.0 % [+0, +0] |
| 104 | every week | return | -19.6 % [-32, -6] | +1.6 % [-10, +8] | +16.6 % [+12, +21] | +33.4 % [+27, +41] | +49.7 % [+42, +58] |
| 104 | every week | drawdown | -33.6 % [-48, -24] | -19.1 % [-26, -13] | -7.5 % [-11, -5] | -2.1 % [-3, -1] | +0.0 % [+0, +0] |
| 104 | similar volatility | return | -8.7 % [-19, +3] | +5.4 % [-4, +11] | +15.8 % [+11, +23] | +28.9 % [+21, +40] | +44.8 % [+33, +57] |
| 104 | similar volatility | drawdown | -21.5 % [-26, -15] | -13.2 % [-19, -9] | -6.5 % [-10, -4] | -1.9 % [-3, -1] | +0.0 % [-1, +0] |

How often each scenario occurred, with a 95 % interval in brackets.

| Weeks | After | Weeks counted (non-overlapping) | Shallow | Correction | Deep |
|---|---|---|---|---|---|
| 13 | every week | 5,145 (396) | 87 % [84, 90] | 9 % [7, 11] | 4 % [2, 5] |
| 13 | similar volatility | 1,008 (103) | 93 % [88, 97] | 6 % [3, 10] | 1 % [0, 2] |
| 52 | every week | 5,106 (99) | 66 % [58, 73] | 19 % [14, 23] | 16 % [10, 22] |
| 52 | similar volatility | 991 (45) | 70 % [58, 82] | 21 % [13, 30] | 9 % [2, 17] |
| 104 | every week | 5,054 (49) | 57 % [48, 67] | 19 % [15, 24] | 23 % [15, 34] |
| 104 | similar volatility | 973 (27) | 65 % [52, 78] | 23 % [14, 32] | 12 % [4, 21] |

Return at the end of the horizon inside each scenario, every week: P10 / median / P90

| Weeks | Shallow | Correction | Deep |
|---|---|---|---|
| 13 | -4 % / +4 % / +12 % | -16 % / -10 % / -1 % | -32 % / -22 % / -11 % |
| 52 | +0 % / +15 % / +34 % | -14 % / -2 % / +18 % | -40 % / -18 % / +5 % |
| 104 | +6 % / +25 % / +56 % | -10 % / +13 % / +36 % | -43 % / -16 % / +23 % |

**Uncertainty.** Outcomes measured every week overlap, so thousands of weeks hold few separate
periods; the number in parentheses is the most that fit without overlap, and an upper bound on
independent evidence. The intervals come from a circular block bootstrap with blocks of twice the
horizon. On 200 histories with a known answer they contained it 90-92 % of the time on average, not
95 %, and as little as 80 % for the worst drawdowns over 104 weeks after similar volatility: **they are
somewhat too narrow.** Those histories have no crises or calm spells, so on the real one the
shortfall may be larger.

## Levels that rule each scenario out

| Scenario | Ruled out by |
|---|---|
| Shallow | a close at or below 6,639.17 |
| Correction | a close at or below 5,901.49, or none at or below 6,639.17 by the end of the horizon |
| Deep | no close at or below 5,901.49 by the end of the horizon |
| The 1997-2002 path (H3, frozen) | a close above 8,045.89 up to 2029-04-13 (I1), or no close 15 % below the running peak by 2027-10-15 (I2) |

The levels of the first three count from the close of the freeze and expire with each horizon. They
say which description no longer fits; they are not trading signals. Those of H3 were fixed on 10
November 2026 and are not changed here. H3 is a path, not a class: it can coincide with a correction
or a deep fall, and no frequency is attached to it. This command does not check any level against
later closes; the weekly report does so for H3 only.

## Layer 2: what the analogues add

**Rejected as evidence.** H1: the resemblance is ordinary (pi = 0.32, p = 0.52). H2: forecasts from the closest windows lose to the historical mean (R2 below). H4: no sign that a correction and a rally come before deeper drawdowns (p = 0.73 and 0.37).

| Weeks | Outcome | Lowest | Median | Highest | Every week, P10 to P90 | H2: R2 vs mean | H2: R2 vs regression |
|---|---|---|---|---|---|---|---|
| 13 | return | -12.4 % | +2.6 % | +10.2 % | -8.2 % to +11.2 % | -0.19 | -0.17 |
| 13 | drawdown | -12.4 % | -2.7 % | +0.0 % | -11.8 % to +0.0 % | -0.10 | -0.12 |
| 52 | return | -16.7 % | +7.2 % | +47.6 % | -16.1 % to +30.5 % | -0.30 | -0.25 |
| 52 | drawdown | -22.3 % | -6.2 % | +0.0 % | -24.5 % to +0.0 % | -0.09 | -0.11 |
| 104 | return | -27.3 % | +8.3 % | +79.4 % | -19.6 % to +49.7 % | -0.22 | -0.15 |
| 104 | drawdown | -44.5 % | -14.0 % | +0.0 % | -33.6 % to +0.0 % | -0.09 | -0.11 |

Of the ten, how many fell in each scenario (shallow / correction / deep): 13 weeks 9 / 1 / 0; 52 weeks 6 / 3 / 1; 104 weeks 4 / 3 / 3.

The ten windows are those of [RESULTS.md](RESULTS.md), H1c. Ten cases chosen for their shape cannot
support a frequency, so none is given; H2 used the five closest, and its R² above is out of sample
(negative means worse than the baseline). These tests could detect only large effects: they do not
prove that analogues carry no information, only that none was found.

## Why there are no conditional probabilities

Turning the conditioned rows into probabilities requires showing first that the condition improves
forecasts made at the time. Two tests were pre-registered for this, and **neither could be run**: they
failed the power gate fixed beforehand ([RESULTS.md](RESULTS.md), H6 and H7).

| Condition | Power of the 52-week test | Required | Outcome |
|---|---|---|---|
| H6, trailing volatility | 9 % | 80 % | not run, at any horizon |
| H7, market phase | 14 % | 80 % | not run, at any horizon |

Even if volatility or the market phase mattered as much as in the planted effects, a century of weekly
prices would rarely show it with this design. So the conditions are neither confirmed nor rejected, and
no conditional probability is given. The similar-volatility rows stay as descriptions of the past.
