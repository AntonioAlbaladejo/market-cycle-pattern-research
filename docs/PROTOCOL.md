# Research protocol

**Date:** 10 November 2026.

These rules take precedence over every other decision in the project. Price charts invite pattern
matching: given a century of weekly data, some past window will always look like the present, and
the eye will find it. The question is never whether a resemblance exists, but whether it is closer
than a search through that much history would produce by chance, and whether it carries information
about what came next. Counting the trials and fixing the rules before looking is what makes those
questions answerable.

---

## 1. Pre-registration

No test runs without a prior entry in [HYPOTHESES.md](HYPOTHESES.md) that states the exact
definition, the null hypothesis, the statistic and the decision criterion. That entry is committed
**before** the test runs, in a commit that contains nothing else, so its timestamp unambiguously
precedes the result.

If anything in a definition has to change after the data has been seen, a **new variant** is
created (H2.b, and so on), and it counts as one more trial. The original entry is never edited
after its test ran.

## 2. Trial registry

Every run, including failed and discarded ones, is appended to `research/trials.jsonl` with the
hypothesis or variant id, the configuration and its hash, the code version, whether the working tree
was dirty, and the results. Sensitivity runs are trials too.

## 3. Data freeze and forward data

- The research dataset is frozen at the last complete week before pre-registration:
  **week ending Friday 6 November 2026** (`FREEZE` in `src/data.py`). Historical tests read weekly
  closes up to the freeze and nothing after it.
- Everything after the freeze is **forward data**. Only pre-registered forward tests (H3) read it.
- There is **no sealed historical hold-out**. The whole price history has been seen on charts, so
  sealing a historical segment would protect nothing. Protection comes instead from two rules: the
  methods have **no fitted parameters** (window, number of analogues and distance are fixed in
  HYPOTHESES.md), and predictive claims are evaluated **walk-forward**, each forecast using only
  data available at its origin.

## 4. Causality (no look-ahead)

- **Weekly bars** are indexed by the Friday that ends the week and carry the last daily close of
  that week. A week is used only once it is complete.
- A forecast made at the close of week *t* uses closes up to *t* only.
- An analogue candidate window ending at week *e* is eligible at origin *t* only if its outcome is
  fully known (*e + h ≤ t*) and it does not overlap the query window (*e ≤ t − W*).
- **Future-invariance test,** mandatory for every forecast: alter the data after *t*, recompute,
  and check that every forecast up to *t* is unchanged.

## 5. Null hypotheses

No result is read in isolation.

1. **The null goes through the same search.** A resemblance found by searching all of history is
   compared with the best resemblance found by the same search in synthetic histories that share
   the return distribution and short-range dependence of the real one but have no memory of shapes
   (stationary block bootstrap of weekly log returns).
2. **Baselines for forecasts:** an analogue forecast is compared with the expanding unconditional
   mean of the target and with a regression on simple, known predictors (trailing volatility and
   trailing return). An analogue that cannot beat them adds nothing.

## 6. Statistics

- **Overlapping outcomes.** Forward returns and drawdowns over *h* weeks, measured every week,
  overlap. Their uncertainty comes from a **circular block bootstrap** with blocks of at least
  2·*h* weeks, never from formulas that assume independence.
- **The bootstrap is itself validated.** On synthetic data without an effect its p-values must be
  close to uniform; on synthetic data with a planted effect it must recover it.
- **Multiple comparisons:** the false discovery rate is controlled within each family
  (Benjamini-Hochberg, q = 0.05).
- **Stability:** a predictive effect must have the same sign in at least 5 of the 7 decades with
  forecasts (1960s to 2020s).
- **Power:** every test reports what it could detect: the effect that would be found 80 % of the
  time at the 5 % level, from the bootstrap standard error.

## 7. What this project does not claim

- A historical analogue path is a **scenario**, never a price forecast.
- Statistical significance is not causality.
- No buy or sell recommendation is produced. Any strategy derived from this work needs its own
  pre-registered backtest with transaction costs, slippage, taxes and realistic execution.

## 8. Retraction and stopping rule

- A result that no longer holds when re-measured is **retracted in writing**, with the date and the
  reason. It is never silently deleted.
- A negative result is a result. If analogues carry no information beyond the baselines, that is
  documented as the project's answer.
