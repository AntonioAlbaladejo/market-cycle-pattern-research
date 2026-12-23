# Results

**Date:** 10 November 2026; H6 and H7 added on 23 December 2026. Weekly closes frozen at the week ending 2026-11-06. Every run is in
[`research/trials.jsonl`](../research/trials.jsonl). Returns and drawdowns are shown as simple
percentages; R² is computed on log outcomes.

## Summary

| Test | Statistic | Decision |
|---|---|---|
| H1a, rarity among all windows | π = 0.317 | **rejected** |
| H1b, synthetic null with geometric blocks | failed its validation, never run on real data | replaced by H1b.b |
| H1b.b, synthetic null with fixed blocks | p = 0.516 | **rejected** |
| H2.0-dd, analogue vs expanding mean, 52-week drawdown | R² = −0.092, p = 0.85 | **rejected** |
| H2.1-dd, analogue vs regression, 52-week drawdown (primary) | R² = −0.113, p = 0.90 | **rejected** |
| H2.0-ret, analogue vs expanding mean, 52-week return | R² = −0.303, p = 1.00 | **rejected** |
| H2.1-ret, analogue vs regression, 52-week return | R² = −0.250, p = 0.99 | **rejected** |
| H3, the 1997-2002 analogue, forward | 1 forward week (to 2026-11-13), 3.2 % below the peak | **not invalidated so far** |
| H4-dd, correction then rally, 52-week drawdown | mean −5.9 % vs −9.3 %, p = 0.73 | **rejected** (opposite sign) |
| H4-ret, correction then rally, 52-week return | mean +5.2 % vs +7.6 %, p = 0.37 | **rejected** |
| H6, volatility improves the scenario frequencies (3 tests) | power 9 % at 52 weeks, 80 % required | **not run**: failed the power gate |
| H7, market phase improves the scenario frequencies (3 tests) | power 14 % at 52 weeks, 80 % required | **not run**: failed the power gate |

The resemblance between the present and 1997-2000 is real but **not unusual**: the present has a
closer twin in 2011-2014, and windows that close to some other window are the norm in this series.
Across 3,437 weekly origins since 1960, **forecasts from the closest past windows lose to an
expanding mean and to a regression on volatility and the preceding move**, at every horizon, and
their rank correlation with what followed is zero. The state that makes 1997-2000 look like today,
a correction of 15-25 % followed by a rally of at least 45 % near its high, has occurred five times
before with a known outcome; **only one, 1999-2000, came before a bear market, and next-year
drawdowns after the state were milder than average**. The specific 1997-2002 path remains a
scenario under a forward test with rules fixed in advance.

---

## H1: the present resembles a past window more closely than chance

**Rejected** (both parts, FDR q = 0.05).

- **The present's nearest twin is not 1997-2000.** Among windows of 138 weeks ending before
  2024-03-22, the closest to the 138 weeks ending at the freeze is **2011-10-28 → 2014-06-13**
  (distance 0.0389). Then comes 2015-09-04 → 2018-04-20 (0.0428), and only then the 1997-2000
  reference (0.0455). Counting overlapping windows, 21 are closer than the reference, all of them
  shifts of the 2011-2014 and 2015-2018 episodes.
- **H1a:** 31.7 % of all 5,021 windows of the series have a nearest twin at least as close. Half of
  them are within 0.044. Having a twin this close is ordinary.
- **H1b.b:** synthetic histories that keep a year of dependence but no memory of longer shapes
  contain a twin at least as close in 51.6 % of 2,000 cases (median of their best twin: 0.0388).

![H1 distances](figures/h1_distances.png)

### H1c: the closest analogues and what followed (descriptive)

Ten non-overlapping windows closest to the present, with what the S&P 500 did in the 52 and 104
weeks after each window ended. R and DD are the forward return and the deepest weekly close below
the starting close.

| # | Window | Distance | r levels | r returns | R52 | DD52 | R104 | DD104 |
|---|---|---|---|---|---|---|---|---|
| 1 | 2011-10-28 → 2014-06-13 | 0.0389 | 0.96 | +0.13 | +8.2 % | -2.6 % | +8.3 % | -3.7 % |
| 2 | 2015-09-04 → 2018-04-20 | 0.0428 | 0.94 | +0.17 | +8.8 % | -9.5 % | +7.7 % | -13.7 % |
| 3 | 1997-09-12 → 2000-04-28 | 0.0455 | 0.95 | +0.16 | -13.7 % | -22.3 % | -25.9 % | -33.5 % |
| 4 | 1962-11-02 → 1965-06-18 | 0.0456 | 0.93 | -0.12 | +1.4 % | -2.7 % | +8.4 % | -14.2 % |
| 5 | 1949-07-15 → 1952-02-29 | 0.0462 | 0.95 | +0.12 | +11.3 % | +0.0 % | +12.4 % | -1.3 % |
| 6 | 1987-11-06 → 1990-06-22 | 0.0480 | 0.93 | +0.08 | +6.3 % | -15.6 % | +13.6 % | -15.6 % |
| 7 | 1942-11-13 → 1945-06-29 | 0.0497 | 0.92 | +0.12 | +23.9 % | -2.8 % | +1.7 % | -6.1 % |
| 8 | 1993-12-10 → 1996-07-26 | 0.0521 | 0.93 | +0.07 | +47.6 % | +0.0 % | +79.4 % | +0.0 % |
| 9 | 1978-10-20 → 1981-06-05 | 0.0540 | 0.90 | +0.08 | -16.7 % | -17.9 % | +24.4 % | -21.6 % |
| 10 | 1970-07-17 → 1973-03-02 | 0.0552 | 0.90 | +0.20 | -14.9 % | -17.8 % | -27.3 % | -44.5 % |
| | Mean of the 10 | | | | +4.7 % | -9.5 % | +7.0 % | -16.7 % |
| | Every week, mean | | | | +6.2 % | -10.5 % | +12.4 % | -15.1 % |
| | Every week, 10th-90th pct | | | | -16.1 % to +30.5 % | -24.5 % to +0.0 % | -19.6 % to +49.6 % | -33.6 % to +0.0 % |

The ten analogues span nearly the whole unconditional range, and their average is an ordinary year.
Correlations of weekly returns with the present are 0.07-0.20 for every one of them: the resemblance
lives in a few large swings, not in the week-to-week path. Pearson correlation of levels is 0.90-0.96
for all ten, which is why it cannot rank them.

### Validation and sensitivity

- **H1b failed its validation** and was never run on real data: geometric blocks sometimes exceed
  the window length and copy the best match whole into a synthetic history, so the null rejected in
  0.8 % of 500 cases and a planted near-copy in only 71 % of 100. With real data it could not have
  rejected. H1b.b, with fixed 52-week blocks, rejected in 4.2 % of null cases and 100 % of planted
  ones.
- Fixed blocks of 13 and 26 weeks: p = 0.270 and 0.403.

---

## H2: analogues forecast next-year drawdowns better than simple baselines

**Rejected** (all four tests: none survives the FDR, none is stable across decades).

Walk-forward over 3,437 weekly origins, 1960-01-01 to 2025-11-07: at each origin the five closest
non-overlapping past windows (outcomes complete, no overlap with the query) forecast the outcome as
the mean of what followed them. B0 is the expanding mean of the outcome; B1 an expanding
regression on trailing 52-week volatility and the trailing 138-week return. R² is out of sample
against the baseline; intervals and p-values from a circular block bootstrap with blocks of 2h.

| Horizon | Outcome | R² vs B0 [95 % CI] | p | R² vs B1 [95 % CI] | p | Detectable R² | Spearman, analogue | Spearman, B1 |
|---|---|---|---|---|---|---|---|---|
| 13 w | drawdown | -0.100 [-0.197, -0.015] | 0.98 | -0.117 [-0.226, -0.018] | 0.99 | 0.13 | +0.020 | +0.055 |
| 13 w | return | -0.186 [-0.292, -0.095] | 1.00 | -0.168 [-0.267, -0.082] | 1.00 | 0.11 | +0.010 | -0.106 |
| 26 w | drawdown | -0.053 [-0.191, +0.067] | 0.81 | -0.070 [-0.205, +0.040] | 0.89 | 0.16 | +0.022 | +0.042 |
| 26 w | return | -0.193 [-0.348, -0.061] | 1.00 | -0.171 [-0.313, -0.049] | 1.00 | 0.17 | +0.013 | -0.123 |
| **52 w** | **drawdown** | **-0.092 [-0.306, +0.076]** | **0.85** | **-0.113 [-0.354, +0.048]** | **0.90** | **0.23** | **-0.024** | **+0.046** |
| **52 w** | **return** | **-0.303 [-0.535, -0.113]** | **1.00** | **-0.250 [-0.470, -0.071]** | **0.99** | **0.25** | **-0.060** | **-0.123** |
| 104 w | drawdown | -0.086 [-0.266, +0.144] | 0.80 | -0.109 [-0.382, +0.062] | 0.88 | 0.26 | -0.029 | +0.018 |
| 104 w | return | -0.217 [-0.431, +0.008] | 0.96 | -0.147 [-0.296, +0.034] | 0.94 | 0.30 | -0.081 | -0.154 |

52-week rows are the pre-registered tests; the others are descriptive. "Detectable R²" is the
effect the test would have found 80 % of the time at 5 %: **only large effects were detectable**.

**Stability.** For the 52-week drawdown, R² against B0 is positive in 2 of the 7 decades (1960s,
1980s) and against B1 in 3 (1960s, 1980s, 2020s); against the pre-registered threshold of 5.

**Validation.** On 100 histories drawn independently, with replacement, from the real weekly returns
(no predictability), the test rejected in none, and the analogue forecast's mean R² against B0 was
−0.22. That is the noise of averaging only five outcomes, about −1/k, and is the bar any real
information has to clear.

**Sensitivity** (logged, descriptive; R² at 52 weeks):

| Variant | Drawdown vs B0 | Drawdown vs B1 | Return vs B0 | Return vs B1 |
|---|---|---|---|---|
| W = 52 | -0.073 | -0.077 | -0.227 | -0.178 |
| W = 104 | -0.050 | -0.051 | -0.180 | -0.129 |
| W = 208 | -0.180 | -0.244 | -0.311 | -0.219 |
| k = 3 | -0.111 | -0.132 | -0.344 | -0.288 |
| k = 10 | -0.033 | -0.053 | -0.172 | -0.124 |
| z-normalised distance | -0.154 | -0.176 | -0.301 | -0.247 |

No variant is positive. Larger k gets closer to zero, as averaging more outcomes moves the forecast
toward the mean.

**Exploratory, added after the run and outside every decision.** The same forecast from five
*random* eligible windows instead of the five closest scored R² = −0.32 against B0 (5-95 %: −0.36
to −0.28, 200 draws); the closest windows scored −0.09, better in all 200 draws. Their rank
correlation with outcomes (−0.024), however, sits inside the random draws' range (−0.026 to +0.025).
The most likely reading is that a shift-only distance pairs windows of similar volatility, which
narrows the spread of the forecast without ordering the years. Whether shape adds anything beyond
volatility would need its own pre-registered test against volatility-matched random windows.

### At the freeze: what the method would say now (a scenario, not a forecast)

| Method | 52-week drawdown | 52-week return | Historical RMSE (log), drawdown |
|---|---|---|---|
| Five closest analogues | -7.8 % | +2.8 % | 0.128 |
| B0, expanding mean | -10.5 % | +6.2 % | 0.123 |
| B1, regression | -8.0 % | +6.2 % | 0.122 |

The five analogues are 2011-2014 (−2.6 %), 2015-2018 (−9.5 %), 1997-2000 (−22.3 %), 1962-1965
(−2.7 %) and 1949-1952 (0.0 %). Among the closest analogues of the present, 1997-2000 is the
outlier, not the rule. Each method's historical error is larger than the differences between them.

---

## H3: the 1997-2002 analogue holds (forward test)

**Not invalidated so far** (last check: the week ending 2026-11-13, one forward week). At the freeze,
the weekly close was 4.2 % below the analogue path and 5.6 % below the peak weekly close of 7,811.54
(2026-10-09). After the first forward week (+2.5 %) it was 0.3 % below the path, 3.2 % below the
peak and 6.4 % short of I1. The registry holds every weekly check.

| Rule | Threshold | Deadline |
|---|---|---|
| I1, no new high | any weekly close above **8,045.89** invalidates | through the week ending 2029-04-13 |
| I2, the decline must come | a weekly close at least 15 % below the running peak (about **6,640** if the peak stands) | by the week ending 2027-10-15 |

![H3 status](figures/h3_status.png)

`uv run python -m src.data download && uv run python -m src.analog status` updates the check. The
weekly job `src.weekly` runs it and writes a dated report, which also carries the descriptive
tracking of H5; H5 itself is read once, after the week ending 2027-12-10.

---

## H4: a 15-25 % correction followed by a rally of at least 45 % comes before deeper drawdowns

**Rejected** (both tests; the effect on drawdowns has the opposite sign to the hypothesis).

The state: a correction of 15-25 % into a low 60-100 weeks back, a rally of at least 45 % since,
and a close within 10 % of the high. It has occurred six times since 1931; five have a 52-week
outcome. The event week is the first week each episode could be known. Weekly closes.

| Low | Event week | Correction | Rally at event | Weeks in state | R52 | DD52 | R104 | DD104 |
|---|---|---|---|---|---|---|---|---|
| 1949-06-10 | 1950-10-06 | −18.6 % | +45.7 % | 32 | +18.2 % | −3.9 % | +21.8 % | −3.9 % |
| 1957-12-20 | 1959-04-17 | −20.5 % | +46.7 % | 32 | −2.6 % | −6.4 % | +14.6 % | −7.8 % |
| 1998-09-04 | 1999-12-31 | −17.9 % | +50.9 % | 31 | −10.1 % | −11.1 % | −21.0 % | −34.3 % |
| 2011-08-19 | 2013-05-10 | −17.6 % | +45.4 % | 11 | +15.0 % | −2.5 % | +29.5 % | −2.5 % |
| 2022-10-14 | 2024-03-22 | −24.8 % | +46.1 % | 26 | +8.3 % | −5.1 % | +24.3 % | −5.1 % |
| 2025-04-04 | 2026-05-29 | −17.0 % | +49.4 % | 24 so far | | | | |

| Test | After event weeks | All eligible weeks | Effect (log) [95 % CI] | p | Detectable |
|---|---|---|---|---|---|
| H4-dd, 52-week drawdown | −5.9 % | −9.3 % | +0.038 [+0.006, +0.061] | 0.73 | −0.135 |
| H4-ret, 52-week return | +5.2 % | +7.6 % | −0.023 [−0.115, +0.065] | 0.37 | −0.186 |

- **Only 1999-2000 led into a bear market.** Even there, the first year from the event week was a
  −11 % drawdown; the damage came in the second (−34 % within 104 weeks). The other four saw
  next-year drawdowns of 2.5-6.4 %, below the −9.3 % of an ordinary week.
- **The return effect is not stable:** dropping 1999-2000 alone flips its sign.
- **Validation:** across 493 histories without memory, H4-dd rejected 4.1 % of the time at 5 %, and
  98.2 % with a 2000-2001-sized decline planted after every event week.
- **Power:** with five episodes, only a drawdown about 13 points deeper on average was detectable.
  A modest real effect cannot be excluded, but the data lean the other way.

**Sensitivity** (logged, descriptive; 52-week means after event weeks against all eligible weeks):

| Variant | Episodes with outcome | DD52 | p | R52 | p |
|---|---|---|---|---|---|
| Correction 10-30 % | 12 | −5.7 % vs −9.3 % | 0.89 | +6.8 % vs +7.6 % | 0.43 |
| Rally ≥ 40 % | 6 | −3.4 % vs −9.3 % | 0.93 | +8.1 % vs +7.6 % | 0.51 |
| Rally ≥ 50 % | 5 | −6.0 % vs −9.3 % | 0.72 | +5.0 % vs +7.6 % | 0.36 |
| Low 52-104 weeks back | 5 | −4.5 % vs −9.3 % | 0.84 | +7.4 % vs +7.7 % | 0.48 |
| No correction condition | 21 | −7.0 % vs −9.3 % | 0.86 | +6.7 % vs +7.6 % | 0.39 |

Every variant points the same way: after a large rally that is still near its high, the next
year's drawdown has been milder than average, which fits trend persistence rather than a top.

**Provenance:** the first H4 run stopped while building the episode table, before anything was
printed or logged; no result was seen. The table was fixed (`090be8b`) and the run repeated.

---

## H6 and H7: volatility or market phase improve the scenario frequencies

**Not run, at any horizon** (23 December 2026). Both failed the power gate registered before any code
was written: on histories with a planted effect, the 52-week test had to reject in at least 80 %. No
skill on the real series has been computed, and the six tests of the family count as p = 1.

Share of 100 synthetic histories in which each test rejected at 5 %:

| Condition | Weeks | No effect (at most 10 %) | Planted effect (52 weeks: at least 80 %) | Mean skill, planted |
|---|---|---|---|---|
| H6, volatility | 13 | 0 % | 59 % | +3.1 % |
| H6, volatility | 52 | 0 % | **9 %** | +1.6 % |
| H6, volatility | 104 | 0 % | 4 % | -0.8 % |
| H7, market phase | 13 | 0 % | 10 % | +0.6 % |
| H7, market phase | 52 | 0 % | **14 %** | +1.5 % |
| H7, market phase | 104 | 1 % | 7 % | +1.0 % |

- **What it means:** the design cannot tell whether these conditions help. That is not evidence that
  they do not: at 52 weeks, an effect as large as the planted one would be missed about nine times in
  ten.
- **The gate is not a close call.** With 100 histories, the standard error of a power of 9-14 % is
  about 3 points.
- **Why the power is low:** the planted effects improve the 52-week score by only about 1.5 % on
  average, which is small against the uncertainty left by overlapping outcomes. The tests are also
  conservative: without an effect they almost never reject, because splitting the history leaves
  fewer weeks behind each frequency and the conditional forecast starts at a disadvantage.
- **H6 at 13 weeks** detected its planted effect in 59 % of histories. It is not run either: the gate
  is the 52-week test and applies to every horizon.
- **Consequence:** no conditional probabilities in [SCENARIOS.md](SCENARIOS.md).
- **Data:** the checks and the scenario tables use the snapshot taken at the freeze. Later snapshots
  lack the first weeks of the series ([DATA.md](DATA.md) §2); this was found and fixed before the
  checks ran.

---

## The questions this project set out to answer

1. **How unusual is the similarity between 1997-2001 and the current market?** Not unusual. It is
   close (distance 0.0455 over 138 weeks), but 32 % of all windows have a twin at least as close as
   the present's best, and synthetic histories without long memory produce one as close half the
   time.
2. **How many comparable historical periods exist?** Ten distinct episodes lie within 0.056; two of
   them, 2011-2014 and 2015-2018, are closer to the present than 1997-2000.
3. **What happened after them?** Everything: from +47.6 % to −16.7 % over 52 weeks. Seven of ten
   saw a 52-week drawdown under 16 %; three (1997-2000, 1978-1981, 1970-1973) saw about 18-22 %.
   Their average matches an ordinary year.
4. **Does the pattern provide statistically significant information about subsequent drawdowns?**
   No. Analogue forecasts lose to both baselines; the test could have detected an R² of about 0.23.
5. **Does that information survive out-of-sample testing?** The evaluation was walk-forward, so
   out of sample by construction; there was nothing to survive.
6. **How closely is the current market following the reference trajectory?** Closely so far:
   4.2 % below the analogue path at the freeze and 0.3 % below it on 2026-11-13; H3 not
   invalidated.
7. **What would invalidate the hypothesis?** A weekly close above 8,045.89 before mid-April 2029, or
   no weekly close 15 % below the running peak by mid-October 2027.
8. **Does the feature the eye picks up, a ~20 % correction then a ~50 % rally, mean anything?** It
   has happened five times before with an outcome; one came before a bear market. Next-year
   drawdowns after it were milder than average, though five episodes cannot rule out a modest
   effect.

## Limitations

- **Power.** With overlapping annual outcomes, about 65 independent years of origins remain; only
  R² above roughly 0.2 was detectable. A small real effect cannot be excluded.
- **One series.** Price index without dividends; the S&P 90 before March 1957; nominal prices.
- **One window length,** taken from the overlay (138 weeks); other lengths were run only as
  sensitivity.
- **The block bootstrap over-rejects slightly** on strongly persistent series (7 % at the 5 % level
  on an AR(1) with φ = 0.8 in the tests). That bias favours false discoveries; since nothing was
  discovered, it does not change any conclusion here.
- **H3 is one observation.** Whatever happens, it says nothing on its own about whether analogues
  predict.
- **Provenance.** Every run listed above was stamped with the code version and dirty flag at the
  moment it ended, not when it started (fixed afterwards). Several runs are marked dirty because other
  modules were edited while they ran (figures, H3 labels, the exploratory diagnostic); the running
  processes had already loaded their code, so no result is affected. The three H3 checks marked
  dirty ran with uncommitted changes to figure labels only.
