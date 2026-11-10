"""H4: does a 15-25 % correction followed by a rally of at least 45 % come before deeper drawdowns?

A feature-based analogue: instead of the whole path, the state that makes 1998-2000 look like
2025-2026. An event week is causal: every condition uses closes up to that week only.

    uv run python -m src.episodes count            # structural: episode counts and power, logged
    uv run python -m src.episodes validate         # the test on histories without memory, logged
    uv run python -m src.episodes H4               # the tests and the episode table, logged
    uv run python -m src.episodes H4-sensitivity   # other thresholds, logged, descriptive
"""

import json
import logging
import sys
from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

from src import data, registry, stats
from src.similarity import outcomes

log = logging.getLogger(__name__)

Z_80 = 2.49  # one-sided 5 % test with 80 % power


@dataclass(frozen=True)
class Rule:
    depth_min: float = 0.15  # correction depth, from the highest close of 104 weeks before the low
    depth_max: float = 0.25
    rally: float = 0.45  # from the low to the highest close since
    lag_min: int = 60  # weeks from the low to the event week
    lag_max: int = 100
    near_high: float = 0.10  # the close is at most this far below the highest close since the low
    peak_lookback: int = 104
    merge: int = 52  # lows closer than this belong to the same episode


RULE = Rule()


def detect(c: np.ndarray, rule: Rule = RULE) -> pd.DataFrame:
    """Every week in the state, with the position of its low, the correction depth and the rally.

    At week t, the low is the lowest close between t − lag_max and t − lag_min. The correction runs
    from the highest close of the peak_lookback weeks before the low, and no close from that peak
    up to t may be lower than the low. The rally runs from the low to the highest close since.
    """
    c = np.asarray(c, float)
    rows = []
    for t in range(rule.lag_max + rule.peak_lookback, len(c)):
        seg = c[t - rule.lag_max : t - rule.lag_min + 1]
        low_at = t - rule.lag_max + int(seg.argmin())
        low = c[low_at]
        before = c[low_at - rule.peak_lookback : low_at + 1]
        peak_at = low_at - rule.peak_lookback + int(before.argmax())
        # the trough of the correction: no lower close from its peak up to now, so that a window
        # sliding up the rally after a deeper fall cannot pass a later point off as the low
        if c[peak_at : t + 1].min() < low:
            continue
        depth = 1 - low / c[peak_at]
        if not rule.depth_min <= depth <= rule.depth_max:
            continue
        high = c[low_at : t + 1].max()
        if high / low - 1 < rule.rally or c[t] < (1 - rule.near_high) * high:
            continue
        rows.append({"t": t, "low_at": low_at, "depth": depth, "rally": high / low - 1})
    return pd.DataFrame(rows, columns=["t", "low_at", "depth", "rally"])


def episodes(events: pd.DataFrame, rule: Rule = RULE) -> pd.DataFrame:
    """One row per episode: weeks whose lows are within `merge` weeks of each other. The event
    week is the first week of the episode, the first moment the state could be known."""
    if events.empty:
        return pd.DataFrame(columns=["first", "last", "weeks", "low_at", "depth", "rally"])
    ev = events.sort_values("t")
    lows = np.sort(ev["low_at"].unique())
    group_of_low, g = {}, 0
    for i, lo in enumerate(lows):
        if i and lo - lows[i - 1] >= rule.merge:
            g += 1
        group_of_low[lo] = g
    ev = ev.assign(g=ev["low_at"].map(group_of_low))
    out = []
    for _, e in ev.groupby("g", sort=True):
        first = e.iloc[0]
        out.append(
            {
                "first": int(first["t"]),
                "last": int(e["t"].iloc[-1]),
                "weeks": len(e),
                "low_at": int(first["low_at"]),
                "depth": float(first["depth"]),
                "rally": float(first["rally"]),
            }
        )
    return pd.DataFrame(out)


def spaced_draws(lo: int, hi: int, n: int, spacing: int, draws: int, rng) -> np.ndarray:
    """`draws` sets of n positions in [lo, hi], uniform among sets whose members are at least
    `spacing` apart (draws × n, sorted within each row)."""
    span = hi - (n - 1) * (spacing - 1)
    if span - lo + 1 < n:
        raise ValueError("not enough room for that many spaced positions")
    out = np.empty((draws, n), dtype=int)
    todo = np.arange(draws)
    while len(todo):
        q = np.sort(rng.integers(lo, span + 1, size=(len(todo), n)), axis=1)
        ok = (np.diff(q, axis=1) > 0).all(axis=1) if n > 1 else np.ones(len(todo), bool)
        out[todo[ok]] = q[ok]
        todo = todo[~ok]
    return out + np.arange(n) * (spacing - 1)


def test(lc: np.ndarray, rule: Rule = RULE, draws: int = 100_000, seed: int = 0) -> dict:
    """Mean outcome after episode event weeks against random sets of as many weeks, spaced like
    independent episodes, drawn from every week that could hold an event and has an outcome."""
    c = np.exp(lc)
    ep = episodes(detect(c, rule), rule)
    ret, dd = outcomes(lc, 52)
    start = rule.lag_max + rule.peak_lookback
    last = len(lc) - 1 - 52  # the last week with a 52-week outcome
    done = ep[ep["first"] <= last]
    n = len(done)
    res: dict = {"episodes": len(ep), "with_outcome": n}
    if n < 2:
        return res | {"skipped": "fewer than two episodes with an outcome"}
    rng = np.random.default_rng(seed)
    pick = spaced_draws(start, last, n, rule.merge, draws, rng)
    first = done["first"].to_numpy()
    for name, y in (("dd", dd), ("ret", ret)):
        pool = y[start : last + 1]
        obs = float(y[first].mean())
        null = y[pick].mean(axis=1)
        boot = y[first][rng.integers(0, n, size=(10_000, n))].mean(axis=1) - pool.mean()
        loo = [float(np.delete(y[first], i).mean() - pool.mean()) for i in range(n)]
        res[name] = {
            "mean": obs,
            "unconditional": float(pool.mean()),
            "effect": obs - float(pool.mean()),
            "ci_low": float(np.quantile(boot, 0.025)),
            "ci_high": float(np.quantile(boot, 0.975)),
            "p": float((1 + (null <= obs).sum()) / (draws + 1)),  # one-sided: lower
            "mde": Z_80 * float(null.std(ddof=1)),
            "leave_one_out_same_sign": bool(
                all(np.sign(v) == np.sign(obs - pool.mean()) for v in loo)
            ),
        }
    return res


def table(w: pd.DataFrame, rule: Rule = RULE) -> pd.DataFrame:
    """Every episode, with dates and what followed its event week (NaN where not yet known)."""
    lc = data.log_close(w)
    ep = episodes(detect(np.exp(lc), rule), rule)
    rows = []
    for e in ep.itertuples(index=False):
        row = {
            "low": w.index[int(e.low_at)].date(),
            "event": w.index[int(e.first)].date(),
            "last_week_in_state": w.index[int(e.last)].date(),
            "weeks_in_state": int(e.weeks),
            "depth": -float(e.depth),
            "rally_at_event": float(e.rally),
        }
        for h in (13, 26, 52, 104):
            ret, dd = outcomes(lc, h)
            row[f"R{h}"], row[f"DD{h}"] = ret[int(e.first)], dd[int(e.first)]
        rows.append(row)
    return pd.DataFrame(rows)


def count(rule: Rule = RULE, draws: int = 20_000, seed: int = 0) -> dict:
    """Structural read before registration: how many episodes, whether the present is one, and
    what the test could detect. No outcome after any event is computed."""
    w = data.weekly()
    lc = data.log_close(w)
    ev = detect(np.exp(lc), rule)
    ep = episodes(ev, rule)
    last = len(lc) - 1 - 52
    n = int((ep["first"] <= last).sum())
    start = rule.lag_max + rule.peak_lookback
    ret, dd = outcomes(lc, 52)
    pick = spaced_draws(start, last, n, rule.merge, draws, np.random.default_rng(seed))
    res = {
        "episodes": len(ep),
        "with_outcome": n,
        "present_in_state": bool(len(ev) and ev["t"].iloc[-1] == len(lc) - 1),
        "present_episode_first_week": (
            str(w.index[ep["first"].iloc[-1]].date()) if len(ep) else None
        ),
        "first_possible_event": str(w.index[start].date()),
        "mde_dd": Z_80 * float(dd[pick].mean(axis=1).std(ddof=1)),
        "mde_ret": Z_80 * float(ret[pick].mean(axis=1).std(ddof=1)),
        "unconditional_dd_sd": float(np.nanstd(dd[start : last + 1])),
    }
    registry.log("structural", "H4", asdict(rule) | {"draws": draws}, res)
    return res


def validate(histories: int = 500, draws: int = 2000, seed: int = 0) -> dict:
    """The test on histories drawn with replacement from the real weekly returns, where outcomes
    cannot depend on the past, and again with a decline planted after every event week."""
    lc = data.log_close(data.weekly())
    r = np.diff(lc)
    rng = np.random.default_rng(seed)
    null_p, planted_p, ns = [], [], []
    for i in range(histories):
        steps = rng.choice(r, len(r))
        fake = lc[0] + np.r_[0.0, np.cumsum(steps)]
        res = test(fake, draws=draws, seed=i)
        if res["with_outcome"] < 3:
            continue
        ns.append(res["with_outcome"])
        null_p.append(res["dd"]["p"])
        ep = episodes(detect(np.exp(fake)))
        planted = steps.copy()
        for t in ep["first"]:
            planted[t : t + 26] -= 0.01  # about -23 % over half a year, the size of 2000-2001
        fake2 = lc[0] + np.r_[0.0, np.cumsum(planted)]
        res2 = test(fake2, draws=draws, seed=i)
        if res2.get("with_outcome", 0) >= 3:
            planted_p.append(res2["dd"]["p"])
    null_p, planted_p = np.array(null_p), np.array(planted_p)
    out = {
        "histories_with_3_or_more": len(null_p),
        "median_episodes": float(np.median(ns)),
        "null_rejection_rate": float((null_p < 0.05).mean()),
        "null_mean_p": float(null_p.mean()),
        "planted_rejection_rate": float((planted_p < 0.05).mean()),
        "passed": bool(0.02 <= (null_p < 0.05).mean() <= 0.08 and (planted_p < 0.05).mean() >= 0.9),
    }
    registry.log("validation", "H4", {"histories": histories, "draws": draws, "seed": seed}, out)
    return out


def run(rule: Rule = RULE, label: str = "H4", draws: int = 100_000) -> dict:
    w = data.weekly()
    res = test(data.log_close(w), rule, draws)
    if "dd" in res:
        passed = stats.fdr([res["dd"]["p"], res["ret"]["p"]])
        res["decision"] = {
            name: {
                "fdr": ok,
                "direction": res[name]["effect"] < 0,
                "leave_one_out": res[name]["leave_one_out_same_sign"],
                "confirmed": bool(
                    ok and res[name]["effect"] < 0 and res[name]["leave_one_out_same_sign"]
                ),
            }
            for name, ok in zip(("dd", "ret"), passed, strict=True)
        }
    res["table"] = json.loads(table(w, rule).to_json(orient="records", date_format="iso"))
    registry.log("test", label, asdict(rule) | {"draws": draws}, res)
    return res


SENSITIVITY = {
    "depth-10-30": Rule(depth_min=0.10, depth_max=0.30),
    "rally-40": Rule(rally=0.40),
    "rally-50": Rule(rally=0.50),
    "lag-52-104": Rule(lag_min=52, lag_max=104),
    "rally-only": Rule(depth_min=0.0, depth_max=1.0),
}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    cmd = sys.argv[1:]
    if cmd == ["count"]:
        print(json.dumps(count(), indent=1))
    elif cmd == ["validate"]:
        print(json.dumps(validate(), indent=1))
    elif cmd == ["H4"]:
        print(json.dumps(run(), indent=1, default=str))
    elif cmd == ["H4-sensitivity"]:
        for name, rule in SENSITIVITY.items():
            res = run(rule, label=f"H4-sens-{name}", draws=20_000)
            keep = {k: res.get(k) for k in ("episodes", "with_outcome", "dd", "ret")}
            print(name, json.dumps(keep, default=str))
    else:
        sys.exit("usage: python -m src.episodes count | validate | H4 | H4-sensitivity")
