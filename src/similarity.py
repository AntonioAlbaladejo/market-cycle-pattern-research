"""H1: is the present closer to a past window than chance? (HYPOTHESES.md §H1)

uv run python -m src.similarity validate      # H1b on synthetic cases, logged, first
uv run python -m src.similarity H1            # H1a, H1b and the H1c table, logged
uv run python -m src.similarity H1-blocks     # sensitivity: block lengths 13 and 156
"""

import logging
import sys

import numpy as np
import pandas as pd

from src import data, registry, stats
from src import distance as ds

log = logging.getLogger(__name__)

W = 138
EXCLUSION = W // 2
HORIZONS = (13, 26, 52, 104)
REFERENCE_END = pd.Timestamp("2000-04-28")  # the 1997-2000 window that maps onto the freeze


def outcomes(lc: np.ndarray, h: int) -> tuple[np.ndarray, np.ndarray]:
    """Forward return and forward drawdown over h weeks from each week (NaN where unknown)."""
    n = len(lc)
    ret, dd = np.full(n, np.nan), np.full(n, np.nan)
    if n > h:
        ahead = np.lib.stride_tricks.sliding_window_view(lc[1:], h)  # row t: weeks t+1..t+h
        m = len(ahead)
        ret[:m] = lc[h : h + m] - lc[:m]
        dd[:m] = np.minimum(0.0, ahead.min(axis=1) - lc[:m])
    return ret, dd


def best_in_synthetic(
    query: np.ndarray, returns: np.ndarray, reps: int, mean_block: float, seed: int
) -> np.ndarray:
    """Smallest distance from `query` to any window of each of `reps` synthetic histories."""
    rng = np.random.default_rng(seed)
    paths = (stats.synthetic_path(returns, mean_block, rng) for _ in range(reps))
    return np.array([ds.to_query(p, query).min() for p in paths])


def h1b_p(observed: float, synthetic: np.ndarray) -> float:
    return float((1 + (synthetic <= observed).sum()) / (len(synthetic) + 1))


def validate(cases: int = 500, planted: int = 100, reps: int = 200, seed: int = 0) -> dict:
    """H1b where the null holds by construction, and with a near-copy of the query planted."""
    lc = data.log_close(data.weekly())
    r = np.diff(lc)
    n_hist = len(lc) - W
    rng = np.random.default_rng(seed)

    def case(plant: bool) -> float:
        hist_r = rng.choice(r, n_hist - 1)
        q = np.r_[0.0, np.cumsum(rng.choice(r, W - 1))]
        if plant:
            at = rng.integers(0, n_hist - W)
            hist_r[at : at + W - 1] = np.diff(q) + rng.normal(0, 0.002, W - 1)
        hist = np.r_[0.0, np.cumsum(hist_r)]
        d = ds.to_query(hist, q).min()
        return h1b_p(d, best_in_synthetic(q, hist_r, reps, 52, int(rng.integers(1 << 31))))

    null = np.array([case(False) for _ in range(cases)])
    hit = np.array([case(True) for _ in range(planted)])
    res = {
        "null_rejection_rate": float((null < 0.05).mean()),
        "null_mean_p": float(null.mean()),
        "planted_rejection_rate": float((hit < 0.05).mean()),
        "passed": bool(0.02 <= (null < 0.05).mean() <= 0.08 and (hit < 0.05).mean() >= 0.95),
    }
    registry.log(
        "validation",
        "H1b",
        {"cases": cases, "planted": planted, "reps": reps, "seed": seed, "W": W, "block": 52},
        res,
    )
    return res


def analogue_table(w: pd.DataFrame, dist: np.ndarray, k: int = 10) -> pd.DataFrame:
    """The k closest non-overlapping windows to the query and what followed each one."""
    lc = data.log_close(w)
    q = lc[-W:]
    rows = []
    for rank, j in enumerate(ds.top_k(dist, k, EXCLUSION), start=1):
        end = j + W - 1
        x = lc[j : end + 1]
        row = {
            "rank": rank,
            "start": w.index[j].date(),
            "end": w.index[end].date(),
            "distance": float(dist[j]),
            "pearson_levels": ds.pearson_levels(q, x),
            "pearson_returns": ds.pearson_returns(q, x),
        }
        for h in HORIZONS:
            ret, dd = outcomes(lc, h)
            row[f"R{h}"], row[f"DD{h}"] = ret[end], dd[end]
        rows.append(row)
    return pd.DataFrame(rows).set_index("rank")


def unconditional(lc: np.ndarray) -> pd.DataFrame:
    rows = {}
    for h in HORIZONS:
        ret, dd = outcomes(lc, h)
        for name, v in ((f"R{h}", ret), (f"DD{h}", dd)):
            v = v[~np.isnan(v)]
            rows[name] = {
                "mean": v.mean(),
                "p10": np.quantile(v, 0.1),
                "median": np.median(v),
                "p90": np.quantile(v, 0.9),
            }
    return pd.DataFrame(rows).T


def run(reps: int = 2000, mean_block: float = 52, seed: int = 0, label: str = "H1") -> dict:
    w = data.weekly()
    lc = data.log_close(w)
    q = lc[-W:]
    pool = lc[: len(lc) - W]  # windows ending at least W weeks before the freeze
    dist = ds.to_query(pool, q)
    d_star = float(dist.min())
    j = int(dist.argmin())
    best = {"start": str(w.index[j].date()), "end": str(w.index[j + W - 1].date())}

    res: dict = {"D_star": d_star, "best": best}
    if label == "H1":
        profile, _ = ds.profile(ds.pairwise(lc, W), W)
        if not np.isclose(profile[-1], d_star):
            raise AssertionError("the profile of the query must equal D*")
        res["H1a_pi"] = float((profile <= d_star).mean())
        res["H1a_windows"] = len(profile)
        res["profile_quantiles"] = {
            str(qq): float(np.quantile(profile, qq)) for qq in (0.01, 0.05, 0.25, 0.5)
        }
        pos = w.index.get_loc(REFERENCE_END) - (W - 1)
        res["reference_distance"] = float(dist[pos])
        res["reference_rank_all_windows"] = int((dist < dist[pos]).sum() + 1)

    synthetic = best_in_synthetic(q, np.diff(pool), reps, mean_block, seed)
    res["H1b_p"] = h1b_p(d_star, synthetic)
    res["synthetic_quantiles"] = {
        str(qq): float(np.quantile(synthetic, qq)) for qq in (0.01, 0.05, 0.25, 0.5)
    }
    if label == "H1":
        p = [res["H1a_pi"], res["H1b_p"]]
        res["fdr_pass"] = dict(zip(["H1a", "H1b"], stats.fdr(p), strict=True))
    registry.log(
        "test",
        label,
        {"W": W, "reps": reps, "mean_block": mean_block, "seed": seed, "freeze": str(data.FREEZE)},
        res,
    )
    if label == "H1":
        table = analogue_table(w, dist)
        res["table"] = table
        res["unconditional"] = unconditional(lc)
        res["synthetic"] = synthetic
        res["profile"] = profile
    return res


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    pd.set_option("display.width", 220)
    cmd = sys.argv[1:]
    if cmd == ["validate"]:
        print(validate())
    elif cmd == ["H1"]:
        res = run()
        for key in ("table", "unconditional"):
            print(res.pop(key).round(4).to_string(), "\n")
        res.pop("synthetic"), res.pop("profile")
        print(res)
    elif cmd == ["H1-blocks"]:
        for b in (13, 156):
            print(b, run(mean_block=b, label=f"H1b-block{b}"))
    else:
        sys.exit("usage: python -m src.similarity validate | H1 | H1-blocks")
