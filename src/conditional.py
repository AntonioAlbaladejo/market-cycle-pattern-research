"""H6 and H7: does a condition known at the time improve the scenario frequencies?
(HYPOTHESES.md, "H6 and H7: common design")

Walk-forward: at every origin week, the share of each scenario among the past weeks that met the
same condition, against the share among all past weeks (F0), scored with the ranked probability
score. The checks come first; the registered run refuses whatever has not passed them.

    uv run python -m src.conditional validate H6   # false rejections and power gate, logged, first
    uv run python -m src.conditional validate H7
    uv run python -m src.conditional run           # the tests that passed, as one family, logged
"""

import json
import logging
import sys

import numpy as np
import pandas as pd

from src import data, registry, stats
from src.forecast import ORIGIN_START, Z_80, stable
from src.scenarios import DEEP, SHALLOW, classify
from src.similarity import outcomes

log = logging.getLogger(__name__)

HORIZONS = (13, 52, 104)
GATE_H = 52
WEEKS = 5158
HYPOTHESES = ("H6", "H7")
VOL_WEEKS = 52
ONE_IN = 5  # H6 keeps the closest fifth (20 %) of the eligible weeks
PHASE_WEEKS = 40
REPS = 10_000
MAX_FALSE, MIN_POWER = 0.10, 0.80
CONFIG = {
    "freeze": str(data.FREEZE),
    "weeks": WEEKS,
    "horizons": HORIZONS,
    "vol_weeks": VOL_WEEKS,
    "nearest": 1 / ONE_IN,
    "phase_weeks": PHASE_WEEKS,
    "thresholds": [SHALLOW, DEEP],
    "reps": REPS,
}


def series() -> tuple[np.ndarray, pd.DatetimeIndex]:
    """The registered series: 5,158 weekly closes to the freeze."""
    w = data.weekly()
    if len(w) != WEEKS:
        raise SystemExit(f"{len(w)} weeks, not the {WEEKS} registered: use the freeze's snapshot")
    return data.log_close(w), w.index


def cumulative(lc: np.ndarray, h: int) -> np.ndarray:
    """Per week, whether its scenario is at most shallow and at most correction; NaN if unknown."""
    _, dd = outcomes(lc, h)
    c = classify(dd)
    return np.where(np.isnan(dd)[:, None], np.nan, np.c_[c <= 0, c <= 1])


def unconditional(c: np.ndarray, origins: np.ndarray, h: int) -> np.ndarray:
    """F0: the mean over every week e with e + h ≤ t."""
    last = origins - h
    return np.cumsum(np.nan_to_num(c), axis=0)[last] / (last + 1)[:, None]


def volatility(lc: np.ndarray) -> np.ndarray:
    return pd.Series(np.r_[np.nan, np.diff(lc)]).rolling(VOL_WEEKS).std().to_numpy()


def phase(lc: np.ndarray) -> np.ndarray:
    """1 up, 0 down, NaN before there are PHASE_WEEKS closes."""
    close = np.exp(lc - lc[0])
    mean = pd.Series(close).rolling(PHASE_WEEKS).mean().to_numpy()
    return np.where(np.isnan(mean), np.nan, close > mean)


def by_volatility(lc: np.ndarray, cs: dict, origins: dict) -> dict:
    """H6: the mean over the fifth of eligible weeks whose volatility ranks closest to week t's,
    with ranks among the weeks up to t and ties at the edge included."""
    vol = volatility(lc)
    s = int(np.flatnonzero(~np.isnan(vol))[0])
    rank = np.zeros(len(lc))
    out = {h: np.empty((len(o), 2)) for h, o in origins.items()}
    row = {h: {int(t): i for i, t in enumerate(o)} for h, o in origins.items()}
    for t in range(s, max(int(o[-1]) for o in origins.values()) + 1):
        before = vol[s:t]
        above, equal = before > vol[t], before == vol[t]
        rank[s:t] += above + 0.5 * equal
        rank[t] = 1 + (t - s) - above.sum() - 0.5 * equal.sum()
        for h in origins:
            if t in row[h]:
                gap = np.abs(rank[s : t - h + 1] - rank[t])
                k = -(-len(gap) // ONE_IN)
                near = gap <= np.partition(gap, k - 1)[k - 1]
                out[h][row[h][t]] = cs[h][s : t - h + 1][near].mean(axis=0)
    return out


def by_phase(lc: np.ndarray, cs: dict, origins: dict) -> dict:
    """H7: the mean over the eligible weeks in the same phase as week t."""
    ph = phase(lc)
    out = {}
    for h, o in origins.items():
        f = np.empty((len(o), 2))
        for state in (0, 1):
            member = ph == state
            total = np.cumsum(np.nan_to_num(cs[h]) * member[:, None], axis=0)
            here = ph[o] == state
            at = o[here] - h
            f[here] = total[at] / np.cumsum(member)[at][:, None]
        out[h] = f
    return out


CONDITION = {"H6": by_volatility, "H7": by_phase}


def forecasts(name: str, lc: np.ndarray, origins: dict) -> tuple[dict, dict, dict]:
    """What happened, the conditional forecast and F0, as cumulative probabilities per horizon."""
    cs = {h: cumulative(lc, h) for h in origins}
    base = {h: unconditional(cs[h], o, h) for h, o in origins.items()}
    return {h: cs[h][o] for h, o in origins.items()}, CONDITION[name](lc, cs, origins), base


def score(y: np.ndarray, f: np.ndarray, f0: np.ndarray, block: int, reps: int, seed: int) -> dict:
    """Skill of `f` over `f0` in RPS, with a circular block bootstrap of the two together."""
    base = ((f0 - y) ** 2).sum(axis=1)
    d = base - ((f - y) ** 2).sum(axis=1)
    boot = stats.circular_block_means(np.c_[d, base], block, reps, seed)
    est, scale = float(d.mean()), float(base.mean())
    low, high = np.quantile(boot[:, 0] / boot[:, 1], [0.025, 0.975])
    return {
        "skill": est / scale,
        "ci_low": float(low),
        "ci_high": float(high),
        "p": float(((boot[:, 0] - est >= est).sum() + 1) / (reps + 1)),
        "mde_skill": Z_80 * float(boot[:, 0].std(ddof=1)) / scale,
        "rps": scale - est,
        "rps_F0": scale,
        "n": len(y),
    }


def by_decade(index: pd.DatetimeIndex, y: np.ndarray, f: np.ndarray, f0: np.ndarray) -> dict:
    loss = pd.DataFrame(
        {"f": ((f - y) ** 2).sum(axis=1), "f0": ((f0 - y) ** 2).sum(axis=1)}, index=index
    )
    g = loss.groupby(index.year // 10 * 10).sum()
    return {int(k): float(1 - v["f"] / v["f0"]) for k, v in g.iterrows()}


def origins_of(index: pd.DatetimeIndex) -> dict:
    first = int(np.searchsorted(index, ORIGIN_START))
    return {h: np.arange(first, len(index) - h) for h in HORIZONS}


def evaluate(name: str, lc: np.ndarray, index: pd.DatetimeIndex, reps: int, seed: int) -> dict:
    origins = origins_of(index)
    y, f, f0 = forecasts(name, lc, origins)
    return {
        h: score(y[h], f[h], f0[h], 2 * h, reps, seed)
        | {"decades": by_decade(index[o], y[h], f[h], f0[h])}
        for h, o in origins.items()
    }


def independent(r: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """A history without memory: independent draws of the real weekly returns."""
    return np.r_[0.0, np.cumsum(rng.choice(r, len(r)))]


def planted_volatility(r: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """H6's planted effect: weekly volatility of 1.2 % or 3.5 %, mean stay of 104 weeks."""
    shock = rng.choice((r - r.mean()) / r.std(), len(r))
    switch = rng.random(len(r)) < 1 / 104
    switch[0] = rng.random() < 0.5
    sigma = np.where(np.cumsum(switch) % 2, 0.035, 0.012)
    return np.r_[0.0, np.cumsum(r.mean() + sigma * shock)]


def planted_phase(r: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """H7's planted effect: mean weekly return of +0.3 % after an up week and -0.1 % after a down
    week, the phase being that of the synthetic history itself."""
    shock = rng.choice(r - r.mean(), len(r))
    lc = np.zeros(len(r) + 1)
    for t in range(len(r)):
        up = True
        if t >= PHASE_WEEKS - 1:
            recent = np.exp(lc[t - PHASE_WEEKS + 1 : t + 1] - lc[t])
            up = 1.0 > recent.mean()
        lc[t + 1] = lc[t] + (0.003 if up else -0.001) + shock[t]
    return lc


PLANTED = {"H6": planted_volatility, "H7": planted_phase}


def validate(name: str, histories: int = 100, seed: int = 0) -> dict:
    """The registered checks: false rejections of each test on histories without memory, and the
    power of the 52-week test on histories with the planted effect."""
    lc, index = series()
    r = np.diff(lc)
    res: dict = {}
    for j, (kind, make) in enumerate((("independent", independent), ("planted", PLANTED[name]))):
        rng = np.random.default_rng([seed, HYPOTHESES.index(name), j])
        runs = []
        for i in range(histories):
            runs.append(evaluate(name, make(r, rng), index, REPS, i))
            log.info("%s %s %d: p52=%.3f", name, kind, i, runs[-1][GATE_H]["p"])
        res[kind] = {
            h: {
                "rejection_rate": float(np.mean([x[h]["p"] < 0.05 for x in runs])),
                "mean_p": float(np.mean([x[h]["p"] for x in runs])),
                "mean_skill": float(np.mean([x[h]["skill"] for x in runs])),
            }
            for h in HORIZONS
        }
    res["gate_passed"] = res["planted"][GATE_H]["rejection_rate"] >= MIN_POWER
    res["runnable"] = [
        h
        for h in HORIZONS
        if res["gate_passed"] and res["independent"][h]["rejection_rate"] <= MAX_FALSE
    ]
    registry.log("validation", name, CONFIG | {"histories": histories, "seed": seed}, res)
    return res


def runnable() -> dict:
    """The horizons that the last logged checks allow for each hypothesis."""
    checks = {
        r["hypothesis"]: r["results"] for r in registry.records() if r["kind"] == "validation"
    }
    missing = [name for name in HYPOTHESES if name not in checks]
    if missing:
        raise SystemExit(f"checks not run: {', '.join(missing)}")
    return {name: checks[name]["runnable"] for name in HYPOTHESES}


def decide(tests: dict) -> dict:
    """The family of six: a test that was not run counts as p = 1."""
    keys = [(name, h) for name in HYPOTHESES for h in HORIZONS]
    passed = stats.fdr([tests[k]["p"] if k in tests else 1.0 for k in keys])
    return {
        f"{k[0]}-{k[1]}": {
            "run": k in tests,
            "fdr": ok,
            "stable": k in tests and stable(tests[k]["decades"]),
            "confirmed": k in tests and ok and stable(tests[k]["decades"]),
        }
        for k, ok in zip(keys, passed, strict=True)
    }


def run(seed: int = 0) -> dict:
    allowed = runnable()
    if not any(allowed.values()):
        raise SystemExit("no hypothesis passed its checks: nothing is run")
    lc, index = series()
    tests = {}
    for name, horizons in allowed.items():
        if horizons:
            done = evaluate(name, lc, index, REPS, seed)
            tests |= {(name, h): done[h] for h in horizons}
    res = {
        "tests": {f"{name}-{h}": t for (name, h), t in tests.items()},
        "decision": decide(tests),
    }
    registry.log("test", "H6-H7", CONFIG | {"seed": seed}, res)
    return res


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    cmd = sys.argv[1:]
    if len(cmd) == 2 and cmd[0] == "validate" and cmd[1] in HYPOTHESES:
        print(json.dumps(validate(cmd[1]), indent=1))
    elif cmd == ["run"]:
        print(json.dumps(run(), indent=1))
    else:
        sys.exit("usage: python -m src.conditional validate H6|H7 | run")
