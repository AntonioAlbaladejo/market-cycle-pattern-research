# Pre-registered hypotheses

**Date:** 10 November 2026.

Rules in [PROTOCOL.md](PROTOCOL.md). An entry is never edited after its test runs; changes create a
new variant, which counts as one more trial. Possible statuses: `pre-registered` → `running` →
`confirmed` / `rejected` / `retracted`; H3, a forward test, ends as `invalidated` or `survived`.

**What had been seen before registration.** The weekly S&P 500 chart since 1927, on screen; the
visual overlay of 1997-2002 on 2024-2026; its reconstruction (`src.analog`), with the fit statistics
and turning points in §H3. No search of history for analogues of the present, no matrix profile and
no forecast of any kind had been computed on real data.

---

## Common definitions

- **Series:** weekly log closes of the S&P 500 (`^GSPC`), Friday weeks, 1927-12-30 to the freeze,
  week ending 2026-11-06 (5,158 weeks; [DATA.md](DATA.md)).
- **Window length:** W = 138 weeks, the length of the reconstructed overlay up to the freeze. A
  window is indexed by its last week.
- **Distance:** shift-only RMSE of log closes (`src.distance`): the RMSE of the difference between
  two windows after removing its mean. Nothing is stretched in time or price.
- **Non-overlapping analogues:** windows are chosen greedily by increasing distance; each new one
  must end at least W/2 = 69 weeks from every one already chosen.
- **Outcomes** at week *t* over *h* weeks, from weekly log closes ℓ:
  - forward drawdown DD_h(t) = min(0, min over s = 1…h of ℓ(t+s) − ℓ(t)): the deepest weekly close
    below the close of week *t*;
  - forward return R_h(t) = ℓ(t+h) − ℓ(t).

  Primary horizon h = 52. Secondary horizons, descriptive only: 13, 26 and 104.

---

## H1: the present resembles a past window more closely than chance

**Status:** rejected, H1a and H1b.b (10 November 2026; [RESULTS.md](RESULTS.md)).

**Query:** the W weeks ending at the freeze (2024-03-22 to 2026-11-06). **Observed statistic:** D*,
the smallest distance from the query to any window ending at least W weeks before the freeze, so
that it does not overlap the query.

### H1a: rarity among all windows

- **Profile:** for every window of the series, the distance to its nearest window at least W
  positions away, in either direction (a non-normalised matrix profile). For the query, that is D*.
- **Statistic:** π, the share of all windows whose profile value is ≤ D*.
- **Null:** the present window's nearest-neighbour distance is typical of the series.
- **Criterion:** rare if π ≤ 0.05 (π is the one-sided p-value for the FDR). Windows away from the ends
  can find neighbours on both sides, the query only in the past, so π is conservative.

### H1b: closer than a search through history would produce by chance

- **Synthetic histories:** B = 2,000 stationary bootstraps (Politis-Romano, expected block length 52
  weeks) of the weekly log returns of the candidate span, from the first week to W weeks before the
  freeze, cumulated into log-price paths of the same length. They keep the return distribution,
  volatility clustering and drift within a year, but have no memory of shapes over longer spans.
- **Statistic:** D*_b, the smallest distance from the real query to any window of synthetic history b.
- **p-value:** (1 + #{b: D*_b ≤ D*}) / (B + 1), one-sided.
- **Validation, before the run:** the procedure is applied to 500 synthetic cases in which the null
  holds by construction (query and history drawn independently from the real weekly returns, with
  replacement, and B = 200 each). The rejection rate at 5 % must lie between 2 % and 8 %. With a
  near-copy of the query planted in the history (its returns plus Gaussian noise of 0.2 % per week),
  it must reject in at least 95 % of 100 cases.
- **Criterion:** closer than chance if p < 0.05.

**Status of H1b:** failed its validation before the run (10 November 2026): the null rejected in
0.8 % of cases and the planted copy in 71 %. Geometric blocks sometimes exceed W weeks and copy the
best match of the history whole into a synthetic history, which puts a floor under the p-value.
H1b was never run on real data. It is replaced by H1b.b.

### H1b.b: as H1b, with fixed blocks

- **Synthetic histories:** circular block bootstraps with **fixed blocks of 52 weeks** of the same
  returns. A window of W = 138 weeks spans at least three blocks, so it can be copied whole only if
  consecutive blocks are drawn in their original order.
- Statistic, p-value, validation (500 null cases, 100 planted, B = 200, same pass criteria) and
  criterion as in H1b.
- **Calibration before registration,** on synthetic data only (registry, `H1b-calibration`): with
  fixed blocks of 13, 26 and 52 weeks, 300 null cases and 60 planted ones each, the null rejected in
  4.7 %, 5.0 % and 4.3 % of cases and the planted copy in 100 %.
- **Sensitivity (logged, descriptive):** fixed blocks of 13 and 26 weeks.

**Family:** {H1a, H1b.b}, Benjamini-Hochberg at q = 0.05. Each part is confirmed or rejected on its
own.

### H1c: the closest analogues and what followed (descriptive, no test)

The 10 closest non-overlapping analogues of the query, with their distance, Pearson correlation of
log levels and of weekly returns, and R_h and DD_h for h = 13, 26, 52 and 104 after the end of each
window; the rank of the 1997-2000 reference (the window ending 2000-04-28); and the unconditional
distribution of the same outcomes over every week of the series. No p-value: ten overlapping
episodes cannot support one.

**Sensitivity (logged, descriptive):** H1b with expected block lengths of 13 and 156 weeks.

---

## H2: analogues forecast next-year drawdowns better than simple baselines

**Status:** rejected, all four tests (10 November 2026; [RESULTS.md](RESULTS.md)).

A single analogue cannot be validated on the history it was found in. Whether resemblance carries
information at all can: by forecasting from analogues every week, with data available at the time,
and scoring the forecasts against what followed.

- **Origins:** every week *t* from 1960-01-01 to 2025-11-07, the last week whose 52-week outcome is
  known at the freeze (3,437 origins). Earlier weeks serve only as candidates.
- **Query:** the W weeks ending at *t*.
- **Eligible candidates:** windows ending at e ≤ t − W, which neither overlap the query nor have an
  outcome extending past *t* (W ≥ h for every horizon).
- **Analogue forecast:** the mean outcome after the k = 5 closest non-overlapping eligible windows.
- **Baselines,** fit at each origin on every week *e* with e + h ≤ t:
  - **B0:** the expanding mean of the outcome;
  - **B1:** an expanding least-squares regression of the outcome on a constant, the trailing 52-week
    volatility of weekly log returns and the trailing W-week log return, both measured at *e*, and
    applied to their values at *t*.
- **Statistic:** with squared-error losses, the mean loss differential d̄ = mean over origins of
  (y − baseline)² − (y − analogue)², and the out-of-sample R² = d̄ / mean of (y − baseline)².
- **Inference:** circular block bootstrap of the per-origin differentials, blocks of 104 weeks (2h),
  10,000 resamples; one-sided centred p-value for d̄ > 0, and a 95 % percentile interval for R²
  (numerator and denominator resampled together). Power is reported as the R² that would be detected
  80 % of the time at 5 %: 2.49 bootstrap standard errors of d̄, divided by the baseline's mean loss.
- **Tests (one family, Benjamini-Hochberg at q = 0.05):**
  - **H2.0-dd:** analogue vs B0, outcome DD_52;
  - **H2.1-dd:** analogue vs B1, outcome DD_52, **the primary claim**: analogues add information
    about next-year drawdowns beyond volatility and the size of the preceding move;
  - **H2.0-ret:** analogue vs B0, outcome R_52;
  - **H2.1-ret:** analogue vs B1, outcome R_52.
- **Stability:** out-of-sample R² positive in at least 5 of the 7 decades with origins (1960s to
  2020s).
- **Criterion:** a test is confirmed if it survives the FDR and is stable. Otherwise, rejected.
- **Validation, before the run:**
  - the full pipeline on 100 synthetic histories of the real length, drawn with replacement from the
    real weekly log returns (no predictability by construction): H2.0-dd must reject in at most 10 %
    of them;
  - a future-invariance test: changing data after week *t* leaves every forecast up to *t* unchanged;
  - the block-bootstrap test of a mean has near-uniform p-values on dependent synthetic series
    without an effect, and detects a planted one.
- **Descriptive, no test:** horizons 13, 26 and 104; Spearman correlation between forecasts and
  outcomes; and the analogue and baseline forecasts at the freeze, reported as a scenario with the
  historical error of each method.

**Sensitivity (logged, descriptive):** W ∈ {52, 104, 208}; k ∈ {3, 10}; z-normalised distance
(equivalent to Pearson correlation) in place of the shift-only distance.

---

## H3: the 1997-2002 analogue holds (forward test)

**Status:** running, not invalidated so far ([RESULTS.md](RESULTS.md)). Forward data starts with
the week ending 2026-11-13.

**Frozen reference** (`src.analog`, reconstruction of the visual overlay on data up to the freeze):

- Weekly closes of the S&P 500 from the week ending 1997-09-12, the first full week of E-mini
  trading, where the overlay started.
- **Lag:** 1,384 weeks, the best shift-only fit among lags within 26 weeks of the visual placement
  (1,383). The week ending 2000-04-28 maps onto the freeze.
- **Offset:** 1.667035 in log units, a factor of 5.2964.
- **Fit over 138 weeks:** distance 0.0455; Pearson correlation 0.953 on log levels and 0.157 on
  weekly returns.
- **Peak:** the highest weekly close since the 2025 low, up to the freeze: 7,811.54, week ending
  2026-10-09. The reference's March 2000 peak maps to the week ending 2026-10-02.

These parameters are never refit.

**Invalidation rules** (weekly closes of `^GSPC`):

- **I1, no new high:** the analogue is invalidated if any weekly close after the freeze exceeds
  1.03 × 7,811.54 = **8,045.89**, at any time up to the week ending **2029-04-13** (the reference's
  October 2002 low, mapped). In the reference, no weekly close exceeded the March 2000 peak until
  June 2007.
- **I2, the decline must come:** the analogue is invalidated if, by the week ending **2027-10-15**
  (the reference's April 2001 low, mapped), no weekly close has been at least 15 % below the running
  maximum weekly close since the week ending 2026-10-09. In the reference, the weekly close was
  26.1 % below the peak by then.

**Outcome:** `invalidated` (with the rule and the week) as soon as a rule triggers; `survived` if
neither has triggered by the week ending 2029-04-13. Survival is one observation and not evidence of
predictive power; that question belongs to H2.

**Descriptive, weekly:** the log deviation of each weekly close from the analogue path (frozen lag
and offset), and the distance of the latest W weeks to the reference.

**Amendment before registration:** the rule on new highs was first proposed only until the mapped
September 2000 retest (2027-03-12). It is extended to the whole horizon, because otherwise a fall that
met I2 followed by new highs in 2028 would invalidate nothing.

---

## H4: a 15-25 % correction followed by a rally of at least 45 % comes before deeper drawdowns

**Status:** rejected, both tests (10 November 2026; [RESULTS.md](RESULTS.md)).

H1 and H2 compared whole paths. The visual overlay, however, rests on a few salient features: a
correction of about 19 % (1998, 2025), a rally of 57-60 % from its low over 78-81 weeks, and a close
a few per cent below the high. By full-path distance 1997-2000 is only the third closest analogue,
but by these features it is the closest. H4 asks whether that state, wherever it has occurred,
came before deeper drawdowns.

**What had been seen before registration**, beyond §H1-§H3:

- The features of the present and of its ten closest analogues (maximum drawdown inside each
  window and the week of its low), on 2026-11-10 after H1 and H2 ran.
- Three illustrative episodes on daily closes, chosen from memory: 1998-2000 (−19.3 %, then +59.6 %
  in 81 weeks; −26.8 % within 12 months of the March 2000 high), 2011-2013 (−19.4 %, +51.8 % in 85
  weeks; −5.8 %) and 2022-2024 (−25.4 %, +58.4 % in 91 weeks; −12.1 %). The thresholds below were
  stated in conversation before that look ("a 15-25 % correction followed by a rally of at least
  45 % in 60-100 weeks"); the near-high condition is added here.
- A structural count with no outcome computed (registry, kind `structural`): 6 episodes from the
  first possible event week (1931-11-27) to the freeze, 5 of them with a 52-week outcome. The
  present is in the state; its episode starts in the week ending 2026-05-29. A first version of the
  detector found 2 episodes because it required the low to be the lowest close of the two years
  before it, which a correction inside a rising market is not; it was fixed before this entry
  (`73c4ae5`).

**State at week t** (weekly closes C, `src.episodes`):

- the low L is the lowest close between t − 100 and t − 60;
- the correction runs from P, the highest close of the 104 weeks up to the low, and no close from
  P up to t is below L; its depth 1 − L/P lies in [0.15, 0.25];
- the rally max(C from the low to t) / L − 1 is at least 0.45;
- the close at t is at least 0.90 times that maximum.

Every condition uses closes up to t only. State weeks are grouped into **episodes** by their low:
lows less than 52 weeks apart belong to the same episode. The **event week** is the first week of
an episode, the first moment the state could be known.

**Outcomes** from the event week: DD_52 and R_52, as in the common definitions.

**Hypothesis:** the mean DD_52 after event weeks is lower (a deeper drawdown) than after random
weeks; so is the mean R_52.

- **Null:** 100,000 random sets of n weeks, n being the number of episodes with an outcome, at least
  52 weeks apart, drawn uniformly from every week that could hold an event and has an outcome
  (1931-11-27 to 2025-11-07). p = (1 + #{random mean ≤ observed}) / 100,001, one-sided.
- **Effect:** the observed mean minus the mean over all those weeks, with a 95 % interval from
  10,000 resamples of the episodes.
- **Tests (one family, Benjamini-Hochberg at q = 0.05):** H4-dd and H4-ret.
- **Criterion:** a test is confirmed if it survives the FDR, the effect has the predicted sign, and
  it keeps that sign when any single episode is dropped. Otherwise, rejected.
- **Power,** computed before registration from the random sets alone: with 5 episodes, the test
  finds 80 % of the time a mean DD_52 lower by 0.137 (log units) and a mean R_52 lower by 0.187.
  Only an effect close to a repeat of 2000-2001 after most episodes would be found. The episode
  table is reported whatever the result.
- **Validation, before the run:** 500 histories drawn with replacement from the real weekly
  returns. Among those with at least three episodes with an outcome, H4-dd must reject in 2-8 % of
  them at the 5 % level; with a decline of 1 % per week planted for the 26 weeks after every event
  week (about −23 %, the size of 2000-2001), it must reject in at least 90 %. The detector has a
  future-invariance test.
- **Descriptive, no test:** every episode with its low, event week, depth, rally, weeks in the state,
  and R_h and DD_h for h = 13, 26, 52 and 104; the present episode, which has no outcome yet.

**Sensitivity (logged, descriptive):** depth 10-30 %; rally of at least 40 % and of at least 50 %;
low 52-104 weeks back; and no condition on the correction (depth 0-100 %), which asks whether the
correction adds anything to a large rally near its high.

---

## H5: forward, 1997-2000 tracks the present better than the two closer analogues

**Status:** pre-registered on 11 December 2026. Forward test.

**Motivation.** By full-path distance, 1997-2000 is only the third analogue of the present (H1c).
By eye it looks closer: its correction and rally match the present's in timing and size (−17.9 %
at week 51 of the window against −17.0 % at week 54), while 2011-2014 has a −9.8 % drawdown. H4
showed that this kind of feature match does not, across history, come before deeper drawdowns. H5
asks a narrower question: from the freeze on, which of the three continuations tracks the present
best. It does not test predictive value (H2) and cannot establish it: it is one comparison.

**What had been seen before registration.** The weekly closes of the five forward weeks up to
2026-12-11 (H3 reports), and with them the log deviation of the present from the 1997-2002 path
(−9.7 % in the last week) and the distance of the latest 138 weeks to it (0.0462, from 0.0455 at
the freeze). The continuations of 2011-2014 and 2015-2018 after their windows, and the present's
deviation from them, had not been computed.

**Analogues,** the three closest of H1c, each with its lag fixed at the freeze (the number of weeks
between the end of its window and the week ending 2026-11-06), never refit:

| Analogue | Window | Distance at the freeze |
|---|---|---|
| A1 | 2011-10-28 → 2014-06-13 | 0.0389 |
| A2 | 2015-09-04 → 2018-04-20 | 0.0428 |
| A3 | 1997-09-12 → 2000-04-28 | 0.0455 |

**Offset,** fixed at the freeze for each analogue: the mean of the present's log closes minus the
analogue's over the 138 weeks of the window (the shift that minimises the distance). For A3 it is
H3's offset. The **path** of an analogue is its weekly log closes, moved forward by its lag, plus
its offset.

**Measure.** For each analogue and each forward week s = 1…n, the log deviation e(s) of the
present's weekly close from the analogue's path. The **tracking error** is the RMSE of e over the
forward weeks, with no refitting of the offset: a continuation that drifts away is penalised.

**Primary window:** the 52 weeks after the week ending 2026-12-11, the last week seen, through the
week ending **2027-12-10**. The weeks already seen are excluded from the primary measure.

**Outcome,** read only once, after the week ending 2027-12-10:

- **H5 holds** if A3 has the lowest tracking error of the three.
- **H5 fails** otherwise; the ranking of the three is reported in either case.

With no information in any of them, A3 would be first one time in three. One forward comparison
cannot tell a real advantage from that, and the result says nothing about how often such a visual
match would recur.

**Descriptive, weekly** (in the weekly report, not a test and not read as interim results): e(s)
for each analogue, the tracking error so far, and the same from the freeze (all forward weeks,
including the five already seen). Also descriptive at the end: the rank of A3 among the ten H1c
analogues by the same measure (one in ten, with no information).

**Data:** weekly closes of `^GSPC` through `weekly(forward=True)`, the H3 snapshots. A week with
fewer than three trading days counts as in H3.

---

## H6 and H7: common design

**Registered** on 23 December 2026, before any of their code was written. The design is that of the
drafts reviewed in PROPOSALS.md (`afc8fef`), unchanged; what the drafts left open is fixed below.

**Motivation.** [SCENARIOS.md](SCENARIOS.md) counts how often each scenario occurred. To call a
frequency conditioned on the present state a *probability*, the condition must first be shown to
improve forecasts made at the time.

- **Outcome:** the scenario at horizon h, one of three ordered classes by DD_h in simple terms:
  shallow (above −10 %), correction (−10 % to above −20 %), deep (−20 % or lower).
- **Origins:** every week from 1960-01-01 to the last one whose outcome is known at the freeze:
  2026-08-07 for h = 13, 2025-11-07 for h = 52 and 2024-11-08 for h = 104.
- **Forecast at week t:** the share of each class among the eligible weeks e (e + h ≤ t) that meet
  the condition. **Baseline F0:** the same over every eligible week.
- **Score:** the ranked probability score (RPS), the sum of the squared errors of the two cumulative
  probabilities. **Statistic:** skill = 1 − mean RPS of the forecast / mean RPS of F0.
- **Inference:** circular block bootstrap of the per-origin differences, blocks of 2h weeks, 10,000
  resamples, one-sided centred p-value; 95 % interval for the skill.
- **Family:** the six tests of H6 and H7 together, Benjamini-Hochberg at q = 0.05.
- **Criterion:** a test is confirmed if it survives the correction within the family and its skill is
  positive in at least 5 of the 7 decades of origins (1960s to 2020s). Otherwise, rejected.
- **Consequence:** a confirmed condition may give probabilities in SCENARIOS.md, at that horizon only,
  always next to F0. A rejected one is shown as rejected.
- **Checks before the run:** a future-invariance test; at most 10 % rejections in 100 histories drawn
  independently from the real weekly returns; and the power gate below.
- **Power gate:** on 100 synthetic histories with the planted effect stated in each entry, the
  52-week test must reject in at least 80 %. If it does not, the test cannot answer the question and
  the hypothesis is not run, at any horizon. H2 could detect only an R² of about 0.13 (13 weeks) to
  0.30 (104 weeks), so this gate may well fail.

**Details the drafts left open,** fixed here before any run:

- **Rejection in the checks** means a one-sided p-value below 0.05, before the family correction and
  without the decades condition. The limit of 10 % applies to each of the six tests separately; a
  test that exceeds it is not run.
- **Family size:** always six. A test that is not run counts in the correction as p = 1.
- **Differences:** RPS of F0 minus RPS of the forecast, positive when the condition helps. For the
  interval of the skill, numerator and denominator are resampled together, as in H2.
- **Eligible weeks without a defined condition** (the first weeks of the series) count in F0 only.
- **Synthetic histories** have the real length and the same origins. Those with a planted effect are
  built from weekly log returns: a mean plus a shock drawn with replacement from the real weekly log
  returns up to the freeze, after removing their mean.

---

## H6: trailing volatility improves the scenario frequencies

**Status:** not run, at any horizon (23 December 2026): failed the power gate, 9 % against the
required 80 % ([RESULTS.md](RESULTS.md)).

- **Condition:** the trailing 52-week volatility of weekly log returns at e ranks within the 20 % of
  eligible weeks closest in rank to that of week t, ranks computed only on weeks up to t. Weeks tied
  at the edge of the 20 % are all included.
- **Tests:** h = 13, 52 and 104.
- **Planted effect:** weekly volatility switches between 1.2 % and 3.5 %, with a mean stay of 104
  weeks in each state and the same mean return. The shocks are rescaled to the volatility of the
  state, the mean is that of the real weekly log returns, the state changes each week with
  probability 1/104, and the first state is drawn with equal probability.
- **Already seen:** in the whole history, weeks with a volatility like the present's were followed by
  fewer deep declines (SCENARIOS.md), an in-sample look at one volatility level. H2's regression, which
  includes this volatility, had almost the same 52-week drawdown error as the mean (RMSE 0.122 against
  0.123).

---

## H7: the market phase improves the scenario frequencies

**Status:** not run, at any horizon (23 December 2026): failed the power gate, 14 % against the
required 80 % ([RESULTS.md](RESULTS.md)).

- **Condition:** same phase as week t. The phase is *up* if the weekly close is above the mean of
  the last 40 weekly closes, that of the week included, and *down* otherwise. One definition, with no
  variants.
- **Tests:** h = 13, 52 and 104.
- **Planted effect:** the mean weekly return is +0.3 % in the up phase and −0.1 % in the down phase.
  The phase at the close of each week, computed on the synthetic history itself, sets the mean of the
  next week's return; the first 40 weeks use the up mean. The shocks are not rescaled.
- **Already seen:** no table by phase has been computed here, but trend rules of this kind are widely
  published on this same series, so a positive result would not be independent evidence.
